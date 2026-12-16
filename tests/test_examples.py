"""Tests for the examples gallery (examples/): it runs from its own folder with no request to another host,
the kit copy in examples/vendor/scenes is the kit of forge-design, and every level of the example app is
there with what that level asks for."""

import filecmp
import os
import re
import subprocess
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # so `-m unittest tests.x` works too
from _load import REPO, ROOT  # noqa: E402

EXAMPLES = os.path.join(REPO, "examples")
KIT = os.path.join(ROOT, "forge-design", "scenes")
KIT_NAME = os.path.relpath(KIT, REPO).replace(os.sep, "/")  # plugin/forge-design/scenes, for messages
COPY = os.path.join(EXAMPLES, "vendor", "scenes")
TEXT = (".html", ".css", ".js", ".mjs", ".json", ".md")
URL = re.compile(r"""(?:src|href)\s*=\s*["'](https?:)?//|url\(\s*["']?(https?:)?//|@import\s+["']?(https?:)?//|from\s+["']https?://""")


def pages():
    for folder, subfolders, names in os.walk(EXAMPLES):
        subfolders[:] = [name for name in subfolders if name != "vendor"]
        for name in names:
            if name.endswith(TEXT):
                yield os.path.join(folder, name)


def read(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


class GalleryTests(unittest.TestCase):
    def test_the_kit_copy_is_the_kit(self):
        kit = sorted(name for name in os.listdir(KIT) if name.endswith((".js", ".css")))
        copy = sorted(name for name in os.listdir(COPY) if name.endswith((".js", ".css")))
        self.assertEqual(copy, kit, "copy %s/* to examples/vendor/scenes/" % KIT_NAME)
        for name in kit:
            with self.subTest(file=name):
                self.assertTrue(filecmp.cmp(os.path.join(KIT, name), os.path.join(COPY, name), shallow=False),
                                "examples/vendor/scenes/%s differs from %s/%s: copy it again" % (name, KIT_NAME, name))

    def test_nothing_is_loaded_from_another_host(self):
        for path in pages():
            with self.subTest(file=os.path.relpath(path, REPO)):
                self.assertIsNone(URL.search(read(path)))

    def test_three_is_the_local_copy_with_its_licence(self):
        folder = os.path.join(EXAMPLES, "vendor", "three")
        for name in ("three.module.js", "three.core.js", "LICENSE"):
            self.assertTrue(os.path.isfile(os.path.join(folder, name)), name)
        self.assertIn("MIT License", read(os.path.join(folder, "LICENSE")))
        for path in pages():
            text = read(path)
            for target in re.findall(r'"three"\s*:\s*"([^"]+)"', text):
                with self.subTest(file=os.path.relpath(path, REPO)):
                    self.assertTrue(os.path.isfile(os.path.normpath(os.path.join(os.path.dirname(path), target))), target)

    def test_every_relative_file_a_page_names_is_there(self):
        for path in pages():
            if not path.endswith(".html"):
                continue
            for target in re.findall(r"""(?:src|href)\s*=\s*["']([^"'#?:]+)["']""", read(path)):
                if "{%" in target or "{{" in target:
                    continue  # a Django template tag in the recorded run's app, not a file
                with self.subTest(file=os.path.relpath(path, REPO), target=target):
                    self.assertTrue(os.path.exists(os.path.normpath(os.path.join(os.path.dirname(path), target))))

    def test_the_levels_are_there(self):
        levels = os.path.join(EXAMPLES, "levels")
        found = sorted(name for name in os.listdir(levels) if name.isdigit())
        self.assertEqual(found, ["1", "2", "3"], "one folder per look level of ../plugin/forge/levels.json")
        for name in found:
            with self.subTest(level=name):
                self.assertTrue(os.path.isfile(os.path.join(levels, name, "index.html")))
        page = "".join(read(os.path.join(levels, "3", file)) for file in os.listdir(os.path.join(levels, "3"))
                       if file.endswith((".html", ".js")))
        self.assertIn("vendor/scenes/", page, "level 3 mounts a scene of the kit")
        self.assertIn("data-scene-poster", page, "level 3 has a poster for no WebGL")

    def test_each_level_moves_as_much_as_its_level_asks(self):
        """motioncount.py on the level's own folder, the levels below it and shared/: what forge-design asks of an app."""
        script = os.path.join(ROOT, "forge-design", "motioncount.py")
        levels = os.path.join(EXAMPLES, "levels")
        for level in (1, 2, 3):
            with self.subTest(level=level):
                paths = [os.path.join(levels, str(n)) for n in range(1, level + 1)] + [os.path.join(levels, "shared")]
                done = subprocess.run([sys.executable, script, *paths, "--level", str(level)], capture_output=True,
                                      text=True, timeout=120)
                self.assertEqual(done.returncode, 0, done.stdout + done.stderr)

    def test_one_typeface_and_its_licence(self):
        fonts = os.path.join(EXAMPLES, "levels", "shared", "fonts")
        self.assertEqual(os.listdir(fonts), ["instrument-sans"], "the calm style uses one family")
        self.assertIn("SIL Open Font License", read(os.path.join(fonts, "instrument-sans", "LICENSE")))

    def test_the_start_page_shows_every_level_with_a_preview_and_a_still(self):
        start = read(os.path.join(EXAMPLES, "index.html"))
        for name in ("1", "2", "3"):
            with self.subTest(level=name):
                self.assertIn('href="levels/%s/index.html"' % name, start)
                self.assertIn('src="previews/level-%s.webp"' % name, start)
                self.assertIn('srcset="previews/level-%s-still.webp"' % name, start, "a still for less motion")
                for preview in ("level-%s.webp" % name, "level-%s-still.webp" % name):
                    self.assertTrue(os.path.isfile(os.path.join(EXAMPLES, "previews", preview)), preview)
        self.assertEqual(start.count("btn--primary"), 1, "one main button")

    def test_each_dashboard_passes_the_checks_of_its_level(self):
        tools = os.path.join(ROOT, "forge-design")
        show = read(os.path.join(EXAMPLES, "dashboards", "index.html"))
        for level in ("1", "2", "3"):
            report = os.path.join(EXAMPLES, "dashboards", level, "dashboard.md")
            with self.subTest(dashboard=level):
                self.assertTrue(read(report).startswith("Level: %s " % level), "the report starts with its level")
                for tool in ("dashcheck.py", "dashbuilt.py"):
                    run = subprocess.run([sys.executable, os.path.join(tools, tool), report, "--level", level],
                                         cwd=REPO, capture_output=True, text=True)
                    self.assertEqual(run.returncode, 0, "%s: %s" % (tool, run.stdout[-600:]))
                self.assertIn('href="%s/index.html"' % level, show, "the dashboards page links it")
                self.assertTrue(os.path.isfile(os.path.join(EXAMPLES, "previews", "dashboard-%s.webp" % level)))


    def test_the_recorded_run_passes_the_dashboard_checks(self):
        app = os.path.join(EXAMPLES, "runs", "korenaar", "app")
        report = os.path.join(app, "forge-work", "dashboard.md")
        self.assertIn("Ook voor de verkoop", read(report), "the reader the user gave in the run")
        for tool in ("dashcheck.py", "dashbuilt.py"):
            run = subprocess.run([sys.executable, os.path.join(ROOT, "forge-design", tool), "forge-work/dashboard.md",
                                  "--level", "auto"], cwd=app, capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, "%s: %s" % (tool, run.stdout[-600:]))
        level = subprocess.run([sys.executable, os.path.join(ROOT, "forge", "level.py"), "check", "dashboard",
                                "--report", "forge-work/dashboard.md"], cwd=app, capture_output=True, text=True)
        self.assertEqual(level.returncode, 0, level.stdout[-600:])


if __name__ == "__main__":
    unittest.main()
