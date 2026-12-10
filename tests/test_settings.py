import tempfile
import unittest
from pathlib import Path

from downloadly.settings import Settings


class SettingsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "a" / "settings.json"

    def tearDown(self):
        self.tmp.cleanup()

    def test_defaults_when_missing(self):
        settings = Settings.load(self.path)
        self.assertEqual(settings.format, "mp3")
        self.assertEqual(settings.quality("mp4"), "1080")
        self.assertTrue(settings.compatible)

    def test_roundtrip(self):
        settings = Settings(folder=self.tmp.name, format="wav", compatible=False, tags=False)
        settings.qualities["mp3"] = "320"
        settings.save(self.path)
        loaded = Settings.load(self.path)
        self.assertEqual(loaded.format, "wav")
        self.assertEqual(loaded.quality("mp3"), "320")
        self.assertFalse(loaded.compatible)
        self.assertEqual(loaded.folder_path(), Path(self.tmp.name))

    def test_broken_file(self):
        self.path.parent.mkdir(parents=True)
        for content in ("{nie json", "[1, 2]", '{"format": "flac", "tags": "tak", "qualities": {"mp3": "7"}}'):
            with self.subTest(content=content):
                self.path.write_text(content, "utf-8")
                settings = Settings.load(self.path)
                self.assertEqual(settings.format, "mp3")
                self.assertTrue(settings.tags)
                self.assertEqual(settings.quality("mp3"), "192")

    def test_missing_folder_falls_back(self):
        settings = Settings(folder=str(Path(self.tmp.name) / "nie-ma"))
        self.assertTrue(settings.folder_path().is_dir())


if __name__ == "__main__":
    unittest.main()
