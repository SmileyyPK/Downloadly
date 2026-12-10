import unittest

from downloadly.links import parse


class LinksTest(unittest.TestCase):
    def test_video_links(self):
        for text in (
            "https://www.youtube.com/watch?v=jNQXAC9IVRw",
            "youtube.com/watch?v=jNQXAC9IVRw&t=5s",
            "https://m.youtube.com/watch?feature=share&v=jNQXAC9IVRw",
            "https://youtu.be/jNQXAC9IVRw?si=abcdef",
            "https://www.youtube.com/shorts/jNQXAC9IVRw",
            "https://music.youtube.com/watch?v=jNQXAC9IVRw",
            "https://www.youtube.com/live/jNQXAC9IVRw?feature=share",
            "Zobacz to: https://youtu.be/jNQXAC9IVRw, super!",
        ):
            with self.subTest(text=text):
                link = parse(text)
                self.assertIsNotNone(link)
                self.assertEqual(link.video_id, "jNQXAC9IVRw")
                self.assertEqual(link.url, "https://www.youtube.com/watch?v=jNQXAC9IVRw")
                self.assertIn("jNQXAC9IVRw", link.thumbnail)

    def test_playlist(self):
        link = parse("https://www.youtube.com/playlist?list=PLx0sYbCqOb8TBPRdmBHs5Iftvv9TPboYG")
        self.assertTrue(link.is_playlist_only)
        self.assertEqual(link.url, "https://www.youtube.com/playlist?list=PLx0sYbCqOb8TBPRdmBHs5Iftvv9TPboYG")
        self.assertIsNone(link.thumbnail)

    def test_video_in_playlist(self):
        link = parse("https://www.youtube.com/watch?v=jNQXAC9IVRw&list=PLx0sYbCqOb8TBPRdmBHs5Iftvv9TPboYG&index=3")
        self.assertFalse(link.is_playlist_only)
        self.assertEqual(link.url, "https://www.youtube.com/watch?v=jNQXAC9IVRw")
        self.assertEqual(link.with_playlist(True),
                         "https://www.youtube.com/playlist?list=PLx0sYbCqOb8TBPRdmBHs5Iftvv9TPboYG")

    def test_mix_is_not_a_playlist(self):
        link = parse("https://www.youtube.com/watch?v=jNQXAC9IVRw&list=RDjNQXAC9IVRw")
        self.assertIsNone(link.playlist_id)

    def test_rejects(self):
        for text in ("", "kot", "https://vimeo.com/123", "https://www.youtube.com/",
                     "https://www.youtube.com/watch?v=za-krotkie", "https://evil-youtube.com/watch?v=jNQXAC9IVRw",
                     "https://youtube.com.evil.pl/watch?v=jNQXAC9IVRw"):
            with self.subTest(text=text):
                self.assertIsNone(parse(text))


if __name__ == "__main__":
    unittest.main()
