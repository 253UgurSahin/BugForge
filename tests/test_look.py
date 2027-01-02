"""Tests for forge-research/look.py: a page's words and product pictures, an app's screenshots and reviews.
No network: the one function that loads is replaced."""

import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # so `-m unittest tests.x` works too
from _load import load  # noqa: E402

look = load("forge-research", "look")
BIG = b"x" * (look.SMALL + 1)
PAGE = """<!doctype html><html><head><title>t</title><meta property="og:image" content="/share.png">
<style>p { color: red }</style></head><body><script>var secret = 1;</script>
<h1>Agenda</h1><p>Plan an   appointment<br>in one tap.</p>
<img src="icon.png"><img data-src="https://cdn.example.com/screen.png" src="data:image/gif;base64,AA">
<picture><source srcset="/s-400.webp 400w, /s-1600.webp 1600w"></picture><noscript>Turn it on</noscript>
</body></html>"""


class Look(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.page = os.path.join(self.tmp, "page.html")
        with open(self.page, "w", encoding="utf-8") as handle:
            handle.write(PAGE)
        self.shots = os.path.join(self.tmp, "shots")

    def run_main(self, *args, answers=None):
        """main(ARGS) with load() answering from ANSWERS: {address part: (type, body)}; else it fails."""
        def fake(url):
            look.public(url)
            for part, answer in (answers or {}).items():
                if part in url:
                    return answer
            raise OSError("not there")

        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(look, "load", fake), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = look.main(list(args))
        return code, out.getvalue(), err.getvalue()

    def test_text_is_what_a_visitor_reads(self):
        code, out, _ = self.run_main("text", self.page)
        self.assertEqual((code, out), (0, "Agenda\nPlan an appointment\nin one tap.\n"))

    def test_a_page_drawn_by_javascript_says_so(self):
        with open(self.page, "w", encoding="utf-8") as handle:
            handle.write("<html><body><div id=app></div><script>draw()</script></body></html>")
        code, out, err = self.run_main("text", self.page)
        self.assertEqual((code, out), (2, ""))
        self.assertIn("JavaScript", err)

    def test_pictures_saves_the_large_ones_only(self):
        answers = {"share.png": ("image/png", BIG), "icon.png": ("image/png", b"tiny"),
                   "screen.png": ("image/png", BIG), "s-1600.webp": ("image/webp", BIG),
                   "s-400.webp": ("text/html", BIG)}
        code, out, _ = self.run_main("pictures", self.page, "https://example.com/help/a", self.shots, answers=answers)
        self.assertEqual(code, 0)
        self.assertEqual(sorted(os.listdir(self.shots)), ["01.png", "02.png", "03.webp"])
        self.assertIn("from https://example.com/share.png", out)
        self.assertIn("from https://example.com/s-1600.webp", out)
        self.run_main("pictures", self.page, "https://example.com/help/a", self.shots, answers=answers)
        self.assertEqual(len(os.listdir(self.shots)), 6)  # a second page: new numbers, nothing replaced

    def test_no_picture_exits_2(self):
        code, _, err = self.run_main("pictures", self.page, "https://example.com/", self.shots)
        self.assertEqual(code, 2)
        self.assertIn("no large picture", err)

    def test_never_inside_a_git_project(self):
        os.makedirs(os.path.join(self.tmp, "app", ".git"))
        code, _, err = self.run_main("pictures", self.page, "https://example.com/",
                                     os.path.join(self.tmp, "app", "forge-work", "shots"),
                                     answers={"": ("image/png", BIG)})
        self.assertEqual(code, 2)
        self.assertIn("inside a git project", err)
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "app", "forge-work")))

    def test_only_public_https_addresses_are_loaded(self):
        for url in ("http://example.com/a.png", "https://localhost/a.png", "https://127.0.0.1/a.png",
                    "https://[::1]/a.png", "https://10.0.0.5/a.png", "https://nas/a.png", "https://db.internal/a.png",
                    "https://user:pass@example.com/a.png", "file:///etc/passwd"):
            with self.subTest(url=url), self.assertRaises(look.Failed):
                look.public(url)
        self.assertEqual(look.public("https://cdn.example.com/a.png"), "https://cdn.example.com/a.png")
        with self.assertRaises(look.Failed):  # a redirect into the network is refused too
            look.Checked().redirect_request(None, None, 302, "", {}, "https://127.0.0.1/")

    def test_app_gives_screenshots_star_spread_and_reviews_lowest_first(self):
        entry = lambda stars, words: {"im:rating": {"label": stars}, "updated": {"label": "2026-12-01T10:00:00"},
                                      "title": {"label": "T"}, "content": {"label": words}}
        found = {"results": [{"trackName": "Salon", "trackViewUrl": "https://apps.apple.com/nl/app/s/id12?uo=4",
                              "userRatingCount": 7, "averageUserRating": 3.5,
                              "screenshotUrls": ["https://is1-ssl.mzstatic.com/a/392x696bb.png"]}]}
        feed = {"feed": {"entry": [entry("5", "great"), entry("1", "no\nshows lost me money"), {"bad": 1}]}}
        answers = {"lookup": ("application/json", json.dumps(found).encode()),
                   "customerreviews": ("application/json", json.dumps(feed).encode()),
                   "600x1300bb.png": ("image/png", BIG)}
        code, out, _ = self.run_main("app", "https://apps.apple.com/nl/app/s/id12", self.shots, answers=answers)
        self.assertEqual(code, 0)
        self.assertIn("Salon: https://apps.apple.com/nl/app/s/id12 (7 ratings, average 3.5)", out)
        self.assertEqual(os.listdir(self.shots), ["01.png"])
        self.assertIn("newest 2 reviews: 1 x 5 stars, 0 x 4 stars, 0 x 3 stars, 0 x 2 stars, 1 x 1 stars", out)
        self.assertLess(out.index("- 1 stars, 2026-12-01: T. no shows lost me money"), out.index("- 5 stars"))

    def test_app_refuses_what_it_cannot_use(self):
        for args, words in ((("app", "salon", self.shots), "the app's number"),
                            (("app", "12", self.shots, "--country", "n/l"), "two letters"),
                            (("app", "12", self.shots), "did not answer")):
            with self.subTest(args=args):
                code, _, err = self.run_main(*args)
                self.assertEqual(code, 2)
                self.assertIn(words, err)


if __name__ == "__main__":
    unittest.main()
