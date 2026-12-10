import tempfile
import threading
import time
import unittest
from pathlib import Path

from downloadly import selftest
from downloadly.downloader import CANCELLED, DONE, ERROR, Downloader, Job, fetch_info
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

    def download(self, urls):
        folder = Path(self.options["paths"]["home"])
        if self.script == "error":
            raise RuntimeError("ERROR: [youtube] abcdefghijk: Private video")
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
        self.assertIn("prywatny", job.error)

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
        with self.assertRaisesRegex(RuntimeError, "niedostępny"):
            fetch_info("u", False, ydl_class=FakeYDL, tool_options={})


@unittest.skipUnless(ffmpeg_path(), "brak ffmpeg")
class RealConversionTest(unittest.TestCase):
    """Prawdziwy yt-dlp i ffmpeg, klip z lokalnego serwera: bez internetu."""

    def test_all_formats(self):
        with tempfile.TemporaryDirectory() as tmp:
            for fmt in ("mp3", "mp4", "ogg", "wav"):
                with self.subTest(fmt=fmt):
                    result = selftest.run(Path(tmp) / fmt, fmt)
                    self.assertEqual(result.suffix, f".{fmt}")


if __name__ == "__main__":
    unittest.main()
