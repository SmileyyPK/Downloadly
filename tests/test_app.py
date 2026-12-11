"""Okno aplikacji z prawdziwymi widżetami, ale bez sieci: fałszywy Downloader i fetch_info."""

import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from unittest import mock

from downloadly.downloader import SearchResult, VideoInfo
from downloadly.settings import Settings


class FakeDownloader:
    def __init__(self, notify, **_):
        self.notify = notify
        self.jobs = []
        self.stopped = False

    def add(self, job):
        self.jobs.append(job)
        return job

    def stop(self):
        self.stopped = True

    def join(self, timeout=None):
        pass


class AppTest(unittest.TestCase):
    """Jedno okno na całą klasę: na macOS kolejne tk.Tk() w tym samym procesie potrafi wywrócić Tk."""

    @classmethod
    def setUpClass(cls):
        from downloadly.gui import app as app_module
        from downloadly.gui import style
        from downloadly.gui.tk_fonts import load_fonts

        cls.tmp = tempfile.TemporaryDirectory()
        cls.module = app_module
        cls.patches = [
            mock.patch.object(app_module.Settings, "load", return_value=Settings(folder=cls.tmp.name)),
            mock.patch.object(Settings, "save"),
            mock.patch.object(app_module, "Downloader", FakeDownloader),
            mock.patch.object(app_module, "fetch_info",
                              return_value=VideoInfo(title="Me at the zoo", channel="jawed", duration=19)),
            mock.patch.object(app_module, "search", return_value=[
                SearchResult("jNQXAC9IVRw", "Me at the zoo", "jawed", 19, 300),
                SearchResult("9bZkp7q19f0", "Gangnam Style", "officialpsy", 253, 5_000_000_000)]),
            mock.patch.object(app_module, "fetch_thumbnails"),
        ]
        for patch in cls.patches:
            patch.start()
        load_fonts()
        style.apply_theme()
        try:
            cls.app = app_module.App()
        except tk.TclError as exc:  # brak ekranu
            for patch in cls.patches:
                patch.stop()
            raise unittest.SkipTest(f"brak ekranu: {exc}")
        cls.app.withdraw()

    @classmethod
    def tearDownClass(cls):
        cls.app.destroy()
        for patch in cls.patches:
            patch.stop()
        cls.tmp.cleanup()

    def setUp(self):
        for row in list(self.app.rows.values()):
            self.app._remove_row(row)
        self.app.url_var.set("")
        self.app.whole_var.set(False)
        self.app.subs_var.set(False)
        self.app.loud_var.set(False)
        self.app._options_changed()
        self.app.downloader.jobs.clear()
        self.app._pick_format("mp3")
        self.pump()

    def pump(self, rounds=20):
        for _ in range(rounds):
            self.app.update()
            self.app._poll()

    def wait_for(self, condition, rounds=200):
        import time
        for _ in range(rounds):
            self.pump(1)
            if condition():
                return
            time.sleep(0.01)
        self.fail("warunek nie został spełniony")

    def test_preview_and_download(self):
        self.app.url_var.set("https://youtu.be/jNQXAC9IVRw?si=x")
        self.app._fetch()
        self.wait_for(lambda: self.app.info is not None)
        self.assertEqual(self.app.preview_title.cget("text"), "Me at the zoo")
        self.assertIn("0:19", self.app.preview_meta.cget("text"))

        self.app._pick_format("ogg")
        self.app.quality_switch._select("128")
        self.app.download()
        job = self.app.downloader.jobs[-1]
        self.assertEqual((job.fmt, job.quality, job.url), ("ogg", "128", "https://www.youtube.com/watch?v=jNQXAC9IVRw"))
        self.assertEqual(job.folder, Path(self.tmp.name))
        self.assertEqual(self.app.url_var.get(), "")
        row = self.app.rows[job.id]
        self.assertEqual(row.title.cget("text"), "Me at the zoo")

        self.app.events.put(("job", job.id, {"state": "downloading", "progress": 0.42, "speed": 2_000_000, "eta": 7}))
        self.pump()
        self.assertIn("42%", row.status.cget("text"))
        self.assertIn("2.0 MB/s", row.status.cget("text"))

        done = Path(self.tmp.name) / "Me at the zoo.ogg"
        done.write_bytes(b"x" * 2500)
        self.app.events.put(("job", job.id, {"state": "done", "progress": 1.0, "files": [done]}))
        self.pump()
        self.assertIn("Done", row.status.cget("text"))
        self.assertEqual(row.button.cget("text"), "Show")
        self.app.clear_finished()
        self.assertEqual(self.app.rows, {})

    def test_thumbnail_then_empty(self):
        from PIL import Image
        import io
        buffer = io.BytesIO()
        Image.new("RGB", (32, 18), "red").save(buffer, "JPEG")
        self.app._show_info(VideoInfo(title="Film", duration=5, thumbnail=buffer.getvalue()))
        self.pump()
        self.app._preview_empty()  # wcześniej: TclError „image pyimage… does not exist”
        self.pump()
        self.assertEqual(self.app.thumb.cget("text"), "▶")

    def test_error_and_retry(self):
        self.app.url_var.set("https://www.youtube.com/watch?v=jNQXAC9IVRw")
        self.app.download()
        job = self.app.downloader.jobs[-1]
        self.app.events.put(("job", job.id, {"state": "error", "error": "Film jest niedostępny."}))
        self.pump()
        row = self.app.rows[job.id]
        self.assertEqual(row.button.cget("text"), "Retry")
        row._action()
        self.assertEqual(len(self.app.downloader.jobs), 2)
        self.assertNotIn(job.id, self.app.rows)

    def test_cancel_queued(self):
        self.app.url_var.set("https://www.youtube.com/watch?v=jNQXAC9IVRw")
        self.app.download()
        job = self.app.downloader.jobs[-1]
        row = self.app.rows[job.id]
        row._action()
        self.assertTrue(job.cancel.is_set())
        self.assertEqual(row.status.cget("text"), "Cancelled")

    def test_newest_on_top(self):
        for fmt in ("mp3", "wav", "ogg"):
            self.app._pick_format(fmt)
            self.app.url_var.set("https://www.youtube.com/watch?v=jNQXAC9IVRw")
            self.app.download()
        order = [w.job.fmt for w in self.app.list.pack_slaves() if hasattr(w, "job")]
        self.assertEqual(order, ["ogg", "wav", "mp3"])

    def test_bad_link(self):
        self.app.url_var.set("https://vimeo.com/123")
        self.pump()
        self.assertIn("doesn't look like", self.app.preview_title.cget("text"))
        self.app.download()
        self.assertEqual(self.app.downloader.jobs, [])

    def test_playlist_switch(self):
        self.app.url_var.set("https://www.youtube.com/watch?v=jNQXAC9IVRw&list=PLx0sYbCqOb8TBPRdmBHs5Iftvv9TPboYG")
        self.pump()
        self.assertTrue(self.app.whole_switch.winfo_manager())
        self.app.whole_var.set(True)
        self.app.download()
        job = self.app.downloader.jobs[-1]
        self.assertTrue(job.playlist)
        self.assertIn("playlist?list=", job.url)

    def test_format_options(self):
        self.app._pick_format("wav")
        self.assertIsNone(self.app.quality_switch)
        self.assertFalse(self.app.tags_switch.winfo_manager())
        self.app._pick_format("mp4")
        self.assertEqual(self.app.quality_switch.get(), "1080")
        self.assertTrue(self.app.compat_switch.winfo_manager())

    def test_close_cancels_active(self):
        self.app.url_var.set("https://www.youtube.com/watch?v=jNQXAC9IVRw")
        self.app.download()
        job = self.app.downloader.jobs[-1]
        downloader = self.app.downloader
        with mock.patch.object(self.module.ConfirmDialog, "ask", return_value=True), \
                mock.patch.object(self.app, "destroy") as destroy:
            self.app.close()
        destroy.assert_called_once()
        self.assertTrue(job.cancel.is_set())
        self.assertTrue(downloader.stopped)

    def test_search_and_pick(self):
        self.app.url_var.set("lofi   hip hop")
        self.pump()
        self.assertIn("Search YouTube", self.app.preview_title.cget("text"))
        self.app.download()  # zamiast pobierać: szuka
        self.wait_for(lambda: self.app.search_dialog is not None and self.app.search_dialog.winfo_exists())
        self.assertEqual(self.app.downloader.jobs, [])
        self.module.search.assert_called_with("lofi hip hop")
        dialog = self.app.search_dialog
        self.assertEqual(len(dialog.rows), 2)
        dialog._move(1)
        self.assertEqual(dialog.selected, 1)
        dialog.pick(dialog.selected)
        self.assertFalse(dialog.winfo_exists())
        self.assertEqual(self.app.url_var.get(), "https://www.youtube.com/watch?v=9bZkp7q19f0")
        self.assertIsNotNone(self.app.link)

    def test_stale_search_ignored(self):
        self.app.url_var.set("coś")
        self.app.search()
        self.app.url_var.set("https://www.youtube.com/watch?v=jNQXAC9IVRw")  # użytkownik zmienił zdanie
        self.pump(40)
        self.assertTrue(self.app.search_dialog is None or not self.app.search_dialog.winfo_exists())

    def test_clip(self):
        self.app.url_var.set("https://www.youtube.com/watch?v=jNQXAC9IVRw")
        self.app._fetch()
        self.wait_for(lambda: self.app.info is not None)
        self.assertTrue(self.app.clip_row.winfo_manager())
        self.app.clip_var.set(True)
        self.app._clip_toggled()
        self.assertEqual((self.app.clip_start.get(), self.app.clip_end.get()), ("0:00", "0:19"))

        self.app.clip_start.set("0:30")  # dalej niż koniec filmu
        self.app.clip_end.set("")
        self.app.download()
        self.assertEqual(self.app.downloader.jobs, [])
        self.assertIn("too far", self.app.clip_error.cget("text"))

        self.app.clip_start.set("0:05")
        self.app.clip_end.set("0:10")
        self.app.download()
        job = self.app.downloader.jobs[-1]
        self.assertEqual(job.clip, (5, 10))
        self.assertIn("clip 0:05–0:10", self.app.rows[job.id].quality_text)
        self.assertFalse(self.app.clip_var.get())  # nowy link = bez fragmentu

    def test_no_clip_for_playlist(self):
        self.app.url_var.set("https://www.youtube.com/playlist?list=PLx0sYbCqOb8TBPRdmBHs5Iftvv9TPboYG")
        self.pump()
        self.assertFalse(self.app.clip_row.winfo_manager())

    def test_subtitles_and_loudnorm(self):
        self.app._pick_format("mp4")
        self.assertTrue(self.app.subs_switch.winfo_manager())
        self.assertFalse(self.app.loud_switch.winfo_manager())
        self.app.subs_var.set(True)
        self.app.loud_var.set(True)
        self.app._options_changed()
        self.app.url_var.set("https://www.youtube.com/watch?v=jNQXAC9IVRw")
        self.app.download()
        job = self.app.downloader.jobs[-1]
        self.assertTrue(job.subtitles)
        self.assertFalse(job.loudnorm)  # wideo: głośność bez zmian

        self.app._pick_format("mp3")
        self.assertFalse(self.app.subs_switch.winfo_manager())
        self.assertTrue(self.app.loud_switch.winfo_manager())
        self.app.url_var.set("https://www.youtube.com/watch?v=jNQXAC9IVRw")
        self.app.download()
        job = self.app.downloader.jobs[-1]
        self.assertTrue(job.loudnorm)
        self.assertFalse(job.subtitles)

        row = self.app.rows[job.id]
        done = Path(self.tmp.name) / "Film.mp4"
        done.write_bytes(b"x")
        self.app.events.put(("job", job.id, {"state": "done", "files": [done],
                                             "subtitles": [Path(self.tmp.name) / "Film.en.srt"],
                                             "notes": []}))
        self.pump()
        self.assertIn("subtitles EN", row.status.cget("text"))


    def test_english_by_default(self):
        from downloadly.texts import get_language
        self.assertEqual(get_language(), "en")
        self.assertEqual(self.app.language_switch.get(), "en")
        self.assertEqual(self.app.download_button.cget("text"), "Download")

    def test_language_switch_is_saved_and_asks_for_restart(self):
        from downloadly.texts import get_language
        with mock.patch.object(Settings, "save") as save:
            self.app.language_switch._select("pl")
        save.assert_called()
        self.assertEqual(self.app.settings.language, "pl")
        self.assertEqual(self.app.tagline.cget("text"), "Uruchom ponownie, aby zastosować")
        self.assertEqual(get_language(), "en")  # okno zmieni się po ponownym uruchomieniu
        self.app.language_switch._select("en")
        self.assertEqual(self.app.settings.language, "en")
        self.assertEqual(self.app.tagline.cget("text"), "MP3 · MP4 · OGG · WAV from YouTube")


    def test_show_settings_highlights_format_and_folder(self):
        from downloadly.gui import style

        self.assertEqual(len(self.app.settings_titles), 2)
        with mock.patch.object(self.app, "focus_force"), mock.patch.object(self.app, "deiconify"):
            self.app.show_settings()
        self.assertTrue(all(title.cget("fg") == style.RED for title in self.app.settings_titles))
        self.app._blink_settings(0)
        self.assertTrue(all(title.cget("fg") == style.DIM for title in self.app.settings_titles))


class MainTest(unittest.TestCase):
    """__main__: --language zapisuje język, --settings trafia do okna."""

    def test_hub_arguments(self):
        from downloadly import __main__ as entry

        saved = []
        with mock.patch("sys.argv", ["downloadly", "--language", "pl", "--settings"]), \
                mock.patch.object(Settings, "load", return_value=Settings()), \
                mock.patch.object(Settings, "save", lambda self: saved.append(self.language)), \
                mock.patch("downloadly.gui.run") as run:
            entry.main()
        self.assertEqual(saved, ["pl"])
        run.assert_called_once_with(open_settings=True)

    def test_plain_start(self):
        from downloadly import __main__ as entry

        with mock.patch("sys.argv", ["downloadly"]), mock.patch.object(Settings, "save") as save, \
                mock.patch("downloadly.gui.run") as run:
            entry.main()
        save.assert_not_called()
        run.assert_called_once_with(open_settings=False)


if __name__ == "__main__":
    unittest.main()
