import unittest
from pathlib import Path

from downloadly.texts import (check_clip, clip_label, display_path, films, friendly_error, human_size, human_speed,
                              human_time, human_views, parse_time, shorten, subtitle_langs)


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

    def test_parse_time(self):
        self.assertEqual(parse_time("45"), 45)
        self.assertEqual(parse_time("1:30"), 90)
        self.assertEqual(parse_time(" 1:02:03 "), 3723)
        self.assertEqual(parse_time("0:07,5"), 7.5)
        self.assertEqual(parse_time("90:00"), 5400)  # pierwsza liczba może być duża
        for bad in ("", "abc", "1:75", "1:60:00", "1::2", "-5"):
            self.assertIsNone(parse_time(bad), bad)

    def test_clip_label(self):
        self.assertEqual(clip_label(30, 75), "0.30-1.15")
        self.assertEqual(clip_label(3723, None), "1.02.03-koniec")

    def test_check_clip(self):
        self.assertEqual(check_clip("0:30", "1:15", 200), ((30, 75), ""))
        self.assertEqual(check_clip("", "1:00", None), ((0, 60), ""))
        self.assertEqual(check_clip("2:00", "", 300), ((120, None), ""))
        self.assertIn("później", check_clip("1:00", "0:30", None)[1])
        self.assertIn("m:ss", check_clip("x", "", None)[1])
        self.assertIn("m:ss", check_clip("", "1:99", None)[1])
        self.assertIn("za daleko", check_clip("5:00", "", 200)[1])
        self.assertIn("za daleko", check_clip("0:10", "9:00", 200)[1])
        self.assertIsNone(check_clip("", "", 200)[0])

    def test_views(self):
        self.assertEqual(human_views(1), "1 wyświetlenie")
        self.assertEqual(human_views(3), "3 wyświetlenia")
        self.assertEqual(human_views(300), "300 wyświetleń")
        self.assertEqual(human_views(12_400), "12 tys. wyświetleń")
        self.assertEqual(human_views(1_234_567), "1,2 mln wyświetleń")
        self.assertEqual(human_views(2_000_000), "2 mln wyświetleń")
        self.assertEqual(human_views(15_000_000_000), "15 mld wyświetleń")
        self.assertEqual(human_views(None), "")

    def test_subtitle_langs(self):
        self.assertEqual(subtitle_langs([Path("Film.en.srt"), Path("a/Film 2.pl-PL.srt"), Path("x.srt")]),
                         ["EN", "PL-PL"])


if __name__ == "__main__":
    unittest.main()
