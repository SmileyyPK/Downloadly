import unittest
from pathlib import Path

from downloadly.texts import display_path, films, friendly_error, human_size, human_speed, human_time, shorten


class TextsTest(unittest.TestCase):
    def test_sizes(self):
        self.assertEqual(human_size(512), "512 B")
        self.assertEqual(human_size(1500), "1,5 KB")
        self.assertEqual(human_size(2_345_678), "2,3 MB")
        self.assertEqual(human_size(None), "?")
        self.assertEqual(human_speed(1_200_000), "1,2 MB/s")
        self.assertEqual(human_speed(None), "")

    def test_times(self):
        self.assertEqual(human_time(19), "0:19")
        self.assertEqual(human_time(187), "3:07")
        self.assertEqual(human_time(3723), "1:02:03")
        self.assertEqual(human_time(None), "")

    def test_films(self):
        self.assertEqual([films(n) for n in (1, 2, 5, 12, 22, 25)],
                         ["1 film", "2 filmy", "5 filmów", "12 filmów", "22 filmy", "25 filmów"])

    def test_shorten(self):
        self.assertEqual(shorten("abc", 10), "abc")
        self.assertEqual(shorten("abcdefghij", 5), "abcd…")
        self.assertEqual(shorten("a\n  b", 10), "a b")

    def test_display_path(self):
        self.assertEqual(display_path(Path.home() / "Downloads"), "~/Downloads")

    def test_friendly_errors(self):
        self.assertIn("prywatny", friendly_error("ERROR: [youtube] abcdefghijk: Private video. Sign in"))
        self.assertIn("wiek", friendly_error("Sign in to confirm your age"))
        self.assertIn("blokuje", friendly_error("Sign in to confirm you’re not a bot"))
        self.assertIn("internet", friendly_error("<urlopen error [Errno 8] nodename nor servname provided>"))
        self.assertEqual(friendly_error("ERROR: [youtube] abcdefghijk: Coś dziwnego"), "Coś dziwnego")
        self.assertEqual(friendly_error(""), "Nieznany błąd.")


if __name__ == "__main__":
    unittest.main()
