"""Tests for forge-ux/uxcheck.py: the limits of ux.json, the exit codes, --allow, --fail-on and --json."""

import contextlib
import io
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # so `-m unittest tests.x` works too
from _load import ROOT, load  # noqa: E402

uxcheck = load("forge-ux", "uxcheck")

CALM = {"path": "/", "width": 1440, "primary": ["Book a table"], "nav": 5, "clickable": 12,
        "families": ["Inter"], "sizes": [14, 16, 20, 28, 40], "weights": [400, 600], "body": 17,
        "accents": [210], "radii": ["6px", "12px"], "shadows": 2, "looping": 0, "fields": 0, "longest": 68}


def run(pages, *args):
    """Write PAGES as a measure file, run main() on it, and return (exit code, stdout, stderr)."""
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "measure.json")
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(pages if isinstance(pages, dict) else {"pages": pages}, handle)
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = uxcheck.main([path] + list(args))
    return code, out.getvalue(), err.getvalue()


def busy(**changes):
    return dict(CALM, **changes)


class Limits(unittest.TestCase):
    def test_a_calm_screen_passes_even_on_low(self):
        code, out, _ = run([CALM], "--fail-on", "low")
        self.assertEqual(code, 0, out)
        self.assertIn("PASS", out)

    def test_ux_json_loads_and_every_rule_reads_a_known_measure(self):
        rules = uxcheck.load_rules()
        self.assertTrue(rules)
        for rule in rules:
            self.assertIn(rule["measure"], CALM, rule["id"])

    def test_three_filled_buttons_are_high(self):
        code, out, _ = run([busy(primary=["Buy", "Book", "Call"])])
        self.assertEqual(code, 1)
        self.assertIn("one-primary", out)
        self.assertIn("Von Restorff", out)

    def test_two_filled_buttons_are_medium_only(self):
        code, out, _ = run([busy(primary=["Buy", "Book"])])
        self.assertEqual(code, 0, out)
        self.assertIn("MEDIUM", out)
        self.assertEqual(run([busy(primary=["Buy", "Book"])], "--fail-on", "medium")[0], 1)

    def test_a_long_menu_and_many_sizes(self):
        code, out, _ = run([busy(nav=11, sizes=list(range(10, 30, 2)))], "--json")
        found = {item["rule"]: item["severity"] for item in json.loads(out)["findings"]}
        self.assertEqual(found, {"short-menu": "high", "type-scale": "high"})
        self.assertEqual(code, 1)

    def test_small_body_text_is_high(self):
        code, out, _ = run([busy(body=13)])
        self.assertEqual(code, 1)
        self.assertIn("body-size", out)

    def test_endless_motion(self):
        self.assertEqual(run([busy(looping=1)])[0], 0)
        self.assertEqual(run([busy(looping=3)])[0], 1)

    def test_a_measure_the_page_lacks_is_skipped(self):
        page = dict(CALM)
        del page["shadows"]
        self.assertEqual(run([page], "--fail-on", "low")[0], 0)


class Options(unittest.TestCase):
    def test_allow_lets_an_agreed_rule_pass_and_says_so(self):
        code, out, _ = run([busy(families=["A", "B", "C", "D"])], "--allow", "one-type-family")
        self.assertEqual(code, 0, out)
        self.assertIn("allowed by the user", out)

    def test_allow_of_an_unknown_rule_is_an_error(self):
        code, _, err = run([CALM], "--allow", "no-such-rule")
        self.assertEqual(code, 2)
        self.assertIn("no-such-rule", err)

    def test_json_shape(self):
        code, out, _ = run([busy(nav=8)], "--json")
        data = json.loads(out)
        self.assertEqual(set(data), {"ok", "fail_on", "pages", "findings"})
        self.assertTrue(data["ok"])
        self.assertEqual(data["findings"][0]["where"], "/ at 1440px")
        self.assertEqual(code, 0)


class Broken(unittest.TestCase):
    def test_no_pages_is_exit_2(self):
        self.assertEqual(run({"pages": []})[0], 2)
        self.assertEqual(run({"nothing": 1})[0], 2)

    def test_a_missing_file_is_exit_2(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
            code = uxcheck.main([os.path.join(ROOT, "no-such-measure.json")])
        self.assertEqual(code, 2)
        self.assertIn("cannot be read", err.getvalue())


if __name__ == "__main__":
    unittest.main()
