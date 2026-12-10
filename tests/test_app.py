"""Okno aplikacji z prawdziwymi widżetami, ale bez sieci: fałszywy Downloader i fetch_info."""

import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from unittest import mock

from downloadly.downloader import VideoInfo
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
        self.assertIn("2,0 MB/s", row.status.cget("text"))

        done = Path(self.tmp.name) / "Me at the zoo.ogg"
        done.write_bytes(b"x" * 2500)
        self.app.events.put(("job", job.id, {"state": "done", "progress": 1.0, "files": [done]}))
        self.pump()
        self.assertIn("Gotowe", row.status.cget("text"))
        self.assertEqual(row.button.cget("text"), "Pokaż")
        self.app.clear_finished()
        self.assertEqual(self.app.rows, {})

    def test_error_and_retry(self):
        self.app.url_var.set("https://www.youtube.com/watch?v=jNQXAC9IVRw")
        self.app.download()
        job = self.app.downloader.jobs[-1]
        self.app.events.put(("job", job.id, {"state": "error", "error": "Film jest niedostępny."}))
        self.pump()
        row = self.app.rows[job.id]
        self.assertEqual(row.button.cget("text"), "Ponów")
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
        self.assertEqual(row.status.cget("text"), "Anulowano")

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
        self.assertIn("nie wygląda", self.app.preview_title.cget("text"))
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


if __name__ == "__main__":
    unittest.main()
