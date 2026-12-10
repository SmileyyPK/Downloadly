import unittest
from pathlib import Path

import yt_dlp

import re

from downloadly.formats import (FORMATS, LOUDNORM_ARGS, ClipRange, build_options, output_template,
                                 quality_or_default, subtitle_patterns)


def cli(*args):
    return yt_dlp.parse_options(list(args)).ydl_opts


def keys(postprocessors):
    return [pp["key"] for pp in postprocessors if pp.get("when") != "playlist"]


class FormatsTest(unittest.TestCase):
    def test_audio_same_as_ytdlp_cli(self):
        for fmt, codec in (("mp3", "mp3"), ("ogg", "vorbis")):
            with self.subTest(fmt=fmt):
                ours = build_options(fmt, "192", Path("."))
                theirs = cli("-x", "--audio-format", codec, "--audio-quality", "192K", "--embed-metadata",
                             "--embed-thumbnail", "--convert-thumbnails", "jpg")
                self.assertEqual(keys(ours["postprocessors"]), keys(theirs["postprocessors"]))
                extract = next(p for p in ours["postprocessors"] if p["key"] == "FFmpegExtractAudio")
                self.assertEqual(extract["preferredcodec"], codec)
                self.assertEqual(extract["preferredquality"], "192")
                self.assertEqual(ours["format"], theirs["format"])
                self.assertEqual(ours["final_ext"], fmt)
                self.assertTrue(ours["writethumbnail"])

    def test_wav_has_no_tags_or_quality(self):
        options = build_options("wav", "320", Path("."))
        self.assertEqual(keys(options["postprocessors"]), ["FFmpegExtractAudio"])
        self.assertNotIn("preferredquality", options["postprocessors"][0])
        self.assertNotIn("writethumbnail", options)

    def test_mp4_compatible(self):
        ours = build_options("mp4", "720", Path("."))
        theirs = cli("-f", "bv*+ba/b", "-S", "vcodec:h264,res:720,acodec:aac", "--merge-output-format", "mp4",
                     "--remux-video", "mp4", "--embed-metadata", "--embed-thumbnail", "--convert-thumbnails", "jpg")
        for key in ("format", "format_sort", "merge_output_format"):
            self.assertEqual(ours[key], theirs[key], key)
        self.assertEqual(keys(ours["postprocessors"]), keys(theirs["postprocessors"]))

    def test_mp4_best_without_compat(self):
        options = build_options("mp4", "best", Path("."), compatible=False, tags=False)
        self.assertEqual(options["format_sort"], [])
        self.assertEqual(keys(options["postprocessors"]), ["FFmpegVideoRemuxer"])

    def test_playlist_options(self):
        single = build_options("mp3", None, Path("/tmp/x"))
        many = build_options("mp3", None, Path("/tmp/x"), playlist=True)
        self.assertTrue(single["noplaylist"])
        self.assertFalse(many["noplaylist"])
        self.assertEqual(many["outtmpl"]["default"], output_template(True))
        self.assertEqual(many["outtmpl"]["pl_thumbnail"], "")
        self.assertEqual(single["paths"]["home"], str(Path("/tmp/x")))

    def test_options_accepted_by_ytdlp(self):
        for fmt in FORMATS:
            with self.subTest(fmt=fmt):
                with yt_dlp.YoutubeDL(build_options(fmt, None, Path("."))):
                    pass

    def test_quality_fallback(self):
        self.assertEqual(quality_or_default("mp3", "999"), "192")
        self.assertEqual(quality_or_default("mp4", "720"), "720")
        self.assertEqual(quality_or_default("wav", "720"), "")

    def test_clip(self):
        ours = build_options("mp4", "720", Path("."), clip=(30, 75))
        theirs = cli("--download-sections", "*0:30-1:15", "--force-keyframes-at-cuts")
        section = list(ours["download_ranges"]({}, None))
        self.assertEqual(section, list(theirs["download_ranges"]({}, None)))
        self.assertEqual(section, [{"start_time": 30, "end_time": 75}])
        self.assertTrue(ours["force_keyframes_at_cuts"])
        self.assertEqual(ours["outtmpl"]["default"], "%(title)s (0.30-1.15).%(ext)s")
        audio = build_options("mp3", "192", Path("."), clip=(90, None))
        self.assertEqual(list(audio["download_ranges"]({}, None)), [{"start_time": 90}])
        self.assertTrue(audio["force_keyframes_at_cuts"])  # WebM z samym dźwiękiem bez tego zaczyna od 0:00
        self.assertEqual(audio["external_downloader_args"], {"ffmpeg_o": ["-b:a", "320k"]})
        self.assertNotIn("external_downloader_args", ours)
        self.assertEqual(audio["download_ranges"], ClipRange(90, None))
        # playlista: fragment nie ma sensu, pobieramy całe filmy
        playlist = build_options("mp3", "192", Path("."), playlist=True, clip=(30, 75))
        self.assertNotIn("download_ranges", playlist)

    def test_subtitles(self):
        ours = build_options("mp4", "720", Path("."), subtitles=True, sub_langs=("pl", "en"))
        theirs = cli("--write-subs", "--write-auto-subs", "--convert-subs", "srt", "--sub-langs", "pl,en")
        for key in ("writesubtitles", "writeautomaticsub"):
            self.assertEqual(ours[key], theirs[key])
        convert = [p for p in ours["postprocessors"] if p["key"] == "FFmpegSubtitlesConvertor"]
        self.assertEqual(convert, [p for p in theirs["postprocessors"] if p["key"] == "FFmpegSubtitlesConvertor"])
        self.assertEqual(convert[0]["format"], "srt")
        for name in ("pl", "en", "en-US", "en-GB", "pl-PL", "en-419"):
            self.assertTrue(any(re.fullmatch(p, name, re.I) for p in ours["subtitleslangs"]), name)
        for name in ("en-orig", "de", "plx", "live_chat", "pl-en", "en-de"):
            self.assertFalse(any(re.fullmatch(p, name, re.I) for p in ours["subtitleslangs"]), name)
        self.assertEqual(subtitle_patterns(["de"]), [r"de(-(?-i:[A-Z]{2})|-[0-9]{3})?"])
        # tak samo jak wybiera yt-dlp (bez rozróżniania wielkości liter)
        from yt_dlp.utils import orderedSet_from_options
        available = ("pl-en", "pl-de", "en", "en-en", "en-de", "en-US", "en-orig", "pl")
        self.assertEqual(list(orderedSet_from_options(ours["subtitleslangs"], {"all": available}, use_regex=True)),
                         ["pl", "en", "en-US"])
        # bez przełącznika i dla dźwięku: żadnych napisów
        for options in (build_options("mp4", "720", Path(".")), build_options("mp3", "192", Path("."), subtitles=True)):
            self.assertNotIn("writesubtitles", options)

    def test_loudnorm(self):
        for fmt in ("mp3", "ogg", "wav"):
            with self.subTest(fmt=fmt):
                ours = build_options(fmt, None, Path("."), loudnorm=True)
                theirs = cli("-x", "--postprocessor-args", "ExtractAudio+ffmpeg_o:" + " ".join(LOUDNORM_ARGS))
                self.assertEqual(ours["postprocessor_args"], theirs["postprocessor_args"])
        self.assertNotIn("postprocessor_args", build_options("mp3", "192", Path(".")))
        self.assertNotIn("postprocessor_args", build_options("mp4", "720", Path("."), loudnorm=True))


if __name__ == "__main__":
    unittest.main()
