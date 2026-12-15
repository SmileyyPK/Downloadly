import re
import string
import tempfile
import unittest
from pathlib import Path

from downloadly import texts
from downloadly.formats import FORMATS, output_template
from downloadly.settings import Settings
from downloadly.texts import (STRINGS, check_clip, clip_label, display_path, films, friendly_error, get_language,
                              human_size, human_speed, human_time, human_views, parse_time, set_language, shorten,
                              subtitle_langs, t, translate)


class PolishTextsTest(unittest.TestCase):
    """Teksty po polsku (język do wyboru w oknie)."""

    def setUp(self):
        set_language("pl")

    def tearDown(self):
        set_language("en")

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



class EnglishTextsTest(unittest.TestCase):
    """Angielski jest językiem domyślnym."""

    def setUp(self):
        set_language("en")

    def test_default_is_english(self):
        self.assertEqual(texts.DEFAULT_LANGUAGE, "en")
        self.assertEqual(get_language(), "en")
        self.assertEqual(set_language("de"), "en")  # nieznany kod: angielski
        self.assertEqual(set_language(None), "en")

    def test_sizes_and_counts(self):
        self.assertEqual(human_size(1500), "1.5 KB")
        self.assertEqual(human_speed(1_200_000), "1.2 MB/s")
        self.assertEqual([films(n) for n in (1, 2, 5)], ["1 video", "2 videos", "5 videos"])
        self.assertEqual([human_views(n) for n in (1, 300, 12_400, 1_234_567, 2_000_000, 15_000_000_000)],
                         ["1 view", "300 views", "12K views", "1.2M views", "2M views", "15B views"])

    def test_errors_and_clips(self):
        self.assertIn("private", friendly_error("ERROR: [youtube] abcdefghijk: Private video. Sign in"))
        self.assertIn("internet", friendly_error("getaddrinfo failed"))
        self.assertEqual(friendly_error(""), "Unknown error.")
        self.assertEqual(clip_label(3723, None), "1.02.03-end")
        self.assertIn("later", check_clip("1:00", "0:30", None)[1])
        self.assertIn("too far", check_clip("5:00", "", 200)[1])
        self.assertIn("|Playlist)s/", output_template(True))

    def test_switching_to_polish_changes_texts(self):
        self.assertEqual(t("download"), "Download")
        self.assertEqual(t(FORMATS["wav"].hint), "Uncompressed audio for editing and DAWs. About 10 MB per minute.")
        set_language("pl")
        try:
            self.assertEqual(t("download"), "Pobierz")
            self.assertEqual(t("update_new", version="1.3.0"), "Nowa wersja 1.3.0")
            self.assertIn("|Playlista)s/", output_template(True))
        finally:
            set_language("en")
        self.assertEqual(translate("pl", "restart_to_apply"), "Uruchom ponownie, aby zastosować")


class TranslationsTest(unittest.TestCase):
    def test_every_key_in_both_languages(self):
        self.assertEqual(set(STRINGS["en"]), set(STRINGS["pl"]))
        for language, table in STRINGS.items():
            for key, text in table.items():
                self.assertTrue(text.strip(), f"{language}.{key}")

    def test_placeholders_match(self):
        def fields(text):
            return sorted(name for _, name, _, _ in string.Formatter().parse(text) if name)

        for key, text in STRINGS["en"].items():
            self.assertEqual(fields(text), fields(STRINGS["pl"][key]), key)

    def test_used_keys_exist(self):
        """Każdy t("…") w kodzie ma tłumaczenie (kroki konwersji i opisy formatów też)."""
        package = Path(texts.__file__).parent
        used = set()
        for path in package.rglob("*.py"):
            if path.name == "selfupdate.py":  # ma własne teksty EN/PL (selfupdate.t)
                continue
            used |= set(re.findall(r'(?<!selfupdate\.)\bt\("([a-z_0-9A-Z]+)"', path.read_text("utf-8")))
        used |= {spec.hint for spec in FORMATS.values()}
        from downloadly.gui.app import STEPS
        used |= {f"step_{step}" for step in STEPS}
        self.assertTrue(used)
        self.assertEqual(used - set(STRINGS["en"]), set())


class LanguageSettingTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "settings.json"

    def tearDown(self):
        self.tmp.cleanup()

    def test_default_and_old_files_are_english(self):
        self.assertEqual(Settings.load(self.path).language, "en")
        self.path.write_text('{"format": "wav"}', "utf-8")  # plik sprzed wersji z wyborem języka
        self.assertEqual(Settings.load(self.path).language, "en")
        self.path.write_text('{"language": "xx"}', "utf-8")
        self.assertEqual(Settings.load(self.path).language, "en")

    def test_language_persists(self):
        Settings(language="pl").save(self.path)
        self.assertEqual(Settings.load(self.path).language, "pl")


if __name__ == "__main__":
    unittest.main()
