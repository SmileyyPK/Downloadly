import tempfile
import threading
import time
import unittest
from pathlib import Path

from downloadly import selftest
from downloadly.downloader import (CANCELLED, DONE, ERROR, Downloader, Job, fetch_info, fetch_thumbnails,
                                  find_subtitles, search)
from downloadly.tools import ffmpeg_path


class FakeYDL:
    """Udaje yt_dlp.YoutubeDL: wywołuje haki postępu tak jak prawdziwy."""

    script = "ok"

    def __init__(self, options):
        self.options = options

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    calls = []

    def download(self, urls):
        FakeYDL.calls.append(self.options)
        folder = Path(self.options["paths"]["home"])
        if self.script == "error":
            raise RuntimeError("ERROR: [youtube] abcdefghijk: Private video")
        if self.options.get("writesubtitles"):
            if self.script == "subs429":
                raise RuntimeError("ERROR: Unable to download video subtitles for 'pl': HTTP Error 429")
            sub = folder / "Film.en.vtt"
            sub.write_text("WEBVTT")
            for hook in self.options["progress_hooks"]:  # napisy też przechodzą przez haki postępu
                hook({"status": "downloading", "downloaded_bytes": 6, "total_bytes": 6,
                      "info_dict": {"ext": "vtt"}, "filename": str(sub)})
            if self.script != "nosubs":
                sub.rename(folder / "Film.en.srt")
            else:
                sub.unlink()
        info = {"title": "Film", "format_id": "137",
                "requested_formats": [{"format_id": "137"}, {"format_id": "140"}]}
        part = folder / "Film.f137.mp4.part"
        for done in (0, 50, 100):
            part.write_bytes(b"x")
            for hook in self.options["progress_hooks"]:
                hook({"status": "downloading", "downloaded_bytes": done, "total_bytes": 100,
                      "speed": 1000, "eta": 1, "info_dict": info, "tmpfilename": str(part),
                      "filename": str(folder / "Film.f137.mp4")})
            if self.script == "slow":
                time.sleep(0.05)
        for hook in self.options["postprocessor_hooks"]:
            hook({"status": "started", "postprocessor": "Merger"})
        part.unlink()
        final = folder / "Film.mp4"
        final.write_bytes(b"x")
        for hook in self.options["post_hooks"]:
            hook(str(final))
        return 0

    def extract_info(self, url, download=False, process=True):
        if self.script == "error":
            raise RuntimeError("ERROR: [youtube] abcdefghijk: Video unavailable")
        if url.startswith("ytsearch"):
            return {"_type": "playlist", "entries": [
                {"id": "jNQXAC9IVRw", "title": "Me at the zoo", "channel": "jawed", "duration": 19,
                 "view_count": 300},
                {"id": "UCxxxxxxxxxxxxxxxxxxxxxx", "title": "Kanał"},  # nie film
                {"id": "dQw4w9WgXcQ", "title": "Na żywo", "live_status": "is_live"},
                None,
                {"id": "9bZkp7q19f0", "uploader": "officialpsy"},
            ], "query": url}
        return {"title": "Film", "channel": "Kanał", "duration": 61}

    def urlopen(self, url):
        class Response:
            def read(self):
                return b"jpg"
        return Response()


class DownloaderTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.folder = Path(self.tmp.name)
        self.events = []
        FakeYDL.script = "ok"
        FakeYDL.calls = []
        self.downloader = Downloader(lambda job_id, change: self.events.append(change),
                                     ydl_class=FakeYDL, tool_options={})

    def tearDown(self):
        self.downloader.stop()
        self.downloader.join(5)
        self.tmp.cleanup()

    def job(self, **kwargs):
        return Job(url="https://www.youtube.com/watch?v=jNQXAC9IVRw", fmt="mp4", quality="720",
                   folder=self.folder, **kwargs)

    def test_progress_and_result(self):
        job = self.job()
        self.downloader.run(job)
        self.assertEqual(job.state, DONE)
        self.assertEqual(job.files, [self.folder / "Film.mp4"])
        progress = [e["progress"] for e in self.events if "progress" in e and e.get("state") != DONE]
        self.assertEqual(progress, sorted(progress))
        self.assertAlmostEqual(max(progress), 0.5)  # pierwsza z dwóch części (obraz) skończona
        self.assertIn({"state": "converting", "step": "Merger"}, self.events)
        self.assertEqual(job.title, "Film")

    def test_error_is_friendly(self):
        FakeYDL.script = "error"
        job = self.job()
        self.downloader.run(job)
        self.assertEqual(job.state, ERROR)
        self.assertIn("private video", job.error)

    def test_cancel_removes_partial_files(self):
        FakeYDL.script = "slow"
        job = self.job()
        (self.folder / "Film.jpg").write_bytes(b"miniatura")
        threading.Timer(0.06, job.cancel.set).start()
        self.downloader.run(job)
        self.assertEqual(job.state, CANCELLED)
        self.assertEqual(list(self.folder.iterdir()), [])

    def test_cancel_before_start(self):
        job = self.job()
        job.cancel.set()
        self.downloader.add(job)
        self.downloader.stop()
        self.downloader.join(5)
        self.assertEqual(job.state, CANCELLED)

    def test_queue_runs_in_order(self):
        jobs = [self.downloader.add(self.job()) for _ in range(2)]
        self.downloader.stop()
        self.downloader.join(5)
        self.assertEqual([j.state for j in jobs], [DONE, DONE])

    def test_fetch_info(self):
        info = fetch_info("u", False, "https://i.ytimg.com/x.jpg", ydl_class=FakeYDL, tool_options={})
        self.assertEqual((info.title, info.channel, info.duration, info.thumbnail), ("Film", "Kanał", 61, b"jpg"))
        FakeYDL.script = "error"
        with self.assertRaisesRegex(RuntimeError, "unavailable"):
            fetch_info("u", False, ydl_class=FakeYDL, tool_options={})

    def test_subtitles_next_to_video(self):
        job = self.job(subtitles=True)
        self.downloader.run(job)
        self.assertEqual(job.state, DONE)
        self.assertEqual(job.subtitle_files, [self.folder / "Film.en.srt"])
        done = self.events[-1]
        self.assertEqual(done["subtitles"], [self.folder / "Film.en.srt"])
        progress = [e["progress"] for e in self.events if "progress" in e and e.get("state") != DONE]
        self.assertEqual(progress, sorted(progress))  # napisy nie skaczą na 100%

    def test_subtitles_refused_falls_back(self):
        FakeYDL.script = "subs429"
        job = self.job(subtitles=True)
        self.downloader.run(job)
        self.assertEqual(job.state, DONE)
        self.assertEqual(job.notes, ["subtitles unavailable"])
        self.assertEqual([bool(c.get("writesubtitles")) for c in FakeYDL.calls], [True, False])

    def test_no_subtitles_in_language(self):
        FakeYDL.script = "nosubs"
        job = self.job(subtitles=True)
        self.downloader.run(job)
        self.assertEqual(job.state, DONE)
        self.assertEqual(job.notes, ["no PL/EN subtitles"])

    def test_options_reach_ytdlp(self):
        self.downloader.run(self.job(clip=(30, 75)))
        self.assertIn("download_ranges", FakeYDL.calls[-1])
        self.assertIn("(0.30-1.15)", FakeYDL.calls[-1]["outtmpl"]["default"])
        self.downloader.run(Job(url="u", fmt="mp3", quality="192", folder=self.folder, loudnorm=True))
        self.assertIn("loudnorm", " ".join(FakeYDL.calls[-1]["postprocessor_args"]["extractaudio+ffmpeg_o"]))

    def test_cancel_removes_subtitles(self):
        FakeYDL.script = "slow"
        job = self.job(subtitles=True)
        threading.Timer(0.06, job.cancel.set).start()
        self.downloader.run(job)
        self.assertEqual(job.state, CANCELLED)
        self.assertEqual(list(self.folder.iterdir()), [])

    def test_find_subtitles(self):
        video = self.folder / "Film.mp4"
        for name in ("Film.mp4", "Film.en.srt", "Film.pl.srt", "Film 2.en.srt", "Inny.en.srt"):
            (self.folder / name).write_text("x")
        self.assertEqual(find_subtitles([video]), [self.folder / "Film.en.srt", self.folder / "Film.pl.srt"])

    def test_search(self):
        results = search("  lofi   hip hop ", ydl_class=FakeYDL, tool_options={})
        self.assertEqual([r.video_id for r in results], ["jNQXAC9IVRw", "9bZkp7q19f0"])
        first = results[0]
        self.assertEqual((first.title, first.channel, first.duration, first.views), ("Me at the zoo", "jawed", 19, 300))
        self.assertEqual(first.url, "https://www.youtube.com/watch?v=jNQXAC9IVRw")
        self.assertIn("jNQXAC9IVRw/mqdefault.jpg", first.thumbnail)
        self.assertEqual(results[1].channel, "officialpsy")
        self.assertEqual(search("   ", ydl_class=FakeYDL), [])
        FakeYDL.script = "error"
        with self.assertRaisesRegex(RuntimeError, "unavailable"):
            search("x", ydl_class=FakeYDL, tool_options={})

    def test_fetch_thumbnails(self):
        got = []
        fetch_thumbnails(["a", "b"], lambda index, data: got.append((index, data)), ydl_class=FakeYDL)
        self.assertEqual(got, [(0, b"jpg"), (1, b"jpg")])
        stop = threading.Event()
        stop.set()
        fetch_thumbnails(["a"], lambda *a: got.append(a), stop, ydl_class=FakeYDL)
        self.assertEqual(len(got), 2)


@unittest.skipUnless(ffmpeg_path(), "brak ffmpeg")
class RealConversionTest(unittest.TestCase):
    """Prawdziwy yt-dlp i ffmpeg, klip z lokalnego serwera: bez internetu."""

    def test_all_formats(self):
        with tempfile.TemporaryDirectory() as tmp:
            for fmt in ("mp3", "mp4", "ogg", "wav"):
                with self.subTest(fmt=fmt):
                    result = selftest.run(Path(tmp) / fmt, fmt)
                    self.assertEqual(result.suffix, f".{fmt}")

    def test_clip_and_loudnorm(self):
        with tempfile.TemporaryDirectory() as tmp:
            for fmt in ("mp3", "mp4"):
                with self.subTest(fmt=fmt):
                    result = selftest.run(Path(tmp) / fmt, fmt, clip=(1, 3), loudnorm=fmt == "mp3")
                    self.assertIn("(0.01-0.03)", result.name)
                    self.assertAlmostEqual(selftest.duration(result), 2, delta=0.5)


if __name__ == "__main__":
    unittest.main()
