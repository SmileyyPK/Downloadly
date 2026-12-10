import unittest
from pathlib import Path

import yt_dlp

from downloadly.formats import FORMATS, build_options, output_template, quality_or_default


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


if __name__ == "__main__":
    unittest.main()
