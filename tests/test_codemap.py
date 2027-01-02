"""Tests for forge-map's codemap.py: what goes on the map, what is kept on a rebuild and when it is stale."""

import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _load import load, symlink  # noqa: E402

codemap = load("forge-map", "codemap")
reads = sys.modules["_mapread"]


class Project(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root, True)
        self.write("src/booking.py", '"""Books a slot and refuses a double booking."""\n\ndef book(slot):\n    pass\n')
        self.write("src/plain.js", "export function total() {}\n")

    def write(self, path, text):
        full = os.path.join(self.root, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8") as handle:
            handle.write(text)

    def read(self, path):
        with open(os.path.join(self.root, path), encoding="utf-8") as handle:
            return handle.read()

    def edit(self, path, old, new):
        text = self.read(path)
        self.assertIn(old, text)
        self.write(path, text.replace(old, new, 1))

    def run_map(self, command, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = codemap.main([command, self.root, *args])
        return code, out.getvalue() + err.getvalue()

    def fill(self):
        """Every ? of the map answered, as Claude does in Step 3."""
        folder = os.path.join(self.root, "forge-work", "map")
        for name in os.listdir(folder):
            if name.endswith(".md"):
                path = "forge-work/map/" + name
                self.write(path, self.read(path).replace("| ? |", "| filled in |").replace("| ? | ? |", "| a | b |")
                           .replace("| filled in | ? |", "| filled in | b |").replace("\n?\n", "\nA booking app.\n")
                           .replace("- ?", "- money is cents").replace("| ? |", "| filled in |"))


class BuildTests(Project):
    def test_a_build_writes_the_index_the_areas_and_the_state(self):
        code, out = self.run_map("build")
        self.assertEqual(code, 0, out)
        area = self.read("forge-work/map/src.md")
        self.assertIn("| `src/booking.py` | Books a slot and refuses a double booking. | book:3 |", area)
        self.assertIn("| `src/plain.js` | ? | total:1 |", area)
        self.assertIn("[src](src.md)", self.read("forge-work/map/MAP.md"))
        self.assertIn("src/plain.js", json.loads(self.read("forge-work/map/map.json"))["files"])

    def test_check_needs_a_map_and_every_line_filled_in(self):
        self.assertEqual(self.run_map("check")[0], 1)
        self.assertFalse(os.path.exists(os.path.join(self.root, "forge-work")), "check writes nothing")
        self.run_map("build")
        code, out = self.run_map("check")
        self.assertEqual(code, 1)
        self.assertIn("still say ?", out)
        self.fill()
        code, out = self.run_map("check")
        self.assertEqual(code, 0, out)

    def test_written_sentences_are_kept_and_marked_when_the_file_changes(self):
        self.run_map("build")
        self.edit("forge-work/map/src.md", "| `src/plain.js` | ? |", "| `src/plain.js` | Adds up the order. |")
        self.edit("forge-work/map/MAP.md", "## What this is\n\n?", "## What this is\n\nMy own words.")
        self.run_map("build")
        self.assertIn("| Adds up the order. |", self.read("forge-work/map/src.md"))
        self.assertIn("My own words.", self.read("forge-work/map/MAP.md"))
        self.write("src/plain.js", "export function total(vat) {}\n")
        code, out = self.run_map("check")
        self.assertEqual(code, 1)
        self.assertIn("changed (1): src/plain.js", out)
        self.run_map("build")
        self.assertIn("| (check) Adds up the order. |", self.read("forge-work/map/src.md"))
        self.assertIn("marked (check)", self.run_map("check")[1])

    def test_a_sentence_from_the_file_follows_the_file(self):
        self.run_map("build")
        self.write("src/booking.py", '"""Books and cancels."""\n')
        self.run_map("build")
        self.assertIn("| Books and cancels. |", self.read("forge-work/map/src.md"))

    def test_added_and_removed_files_and_an_area_that_is_gone(self):
        self.write("web/page.ts", "// The start page.\n")
        self.run_map("build")
        shutil.rmtree(os.path.join(self.root, "web"))
        self.write("src/new.py", "def f():\n    pass\n")
        out = self.run_map("check")[1]
        self.assertIn("new (1): src/new.py", out)
        self.assertIn("gone (1): web/page.ts", out)
        self.run_map("build")
        self.assertFalse(os.path.exists(os.path.join(self.root, "forge-work", "map", "web.md")))

    def test_infrastructure_and_commands_without_values_of_secrets(self):
        self.write("docker-compose.yml", "services:\n  app:\n    build: .\n    ports:\n      - \"8080:80\"\n"
                                         "  db:\n    image: postgres:17\n")
        self.write("Dockerfile", "FROM node:24-alpine\nEXPOSE 3000\n")
        self.write(".env.example", "DATABASE_URL=\nSTRIPE_KEY=change-me\n")
        self.write(".env", "STRIPE_KEY=not-a-real-value-98765\n")
        self.write("package.json", '{"scripts": {"dev": "vite", "test": "vitest"}}')
        self.run_map("build")
        infra = self.read("forge-work/map/infra.md")
        self.assertIn("| app | built here | 8080:80 |", infra)
        self.assertIn("| db | postgres:17 |  |", infra)
        self.assertIn("From: node:24-alpine. Exposes: 3000.", infra)
        self.assertIn("DATABASE_URL, STRIPE_KEY", infra)
        self.assertIn("- `npm run dev`", self.read("forge-work/map/MAP.md"))
        everything = "".join(self.read("forge-work/map/" + name) for name in os.listdir(os.path.join(self.root, "forge-work/map")))
        self.assertNotIn("98765", everything)
        self.assertNotIn("`.env`", everything)

    def test_a_big_area_is_split_and_routes_are_named(self):
        for number in range(70):
            self.write("app/Models/M%d.php" % number, "<?php\nclass M%d {}\n" % number)
        self.write("app/Http/routes.php", "<?php\nRoute::get('/bookings', 'x');\n")
        self.run_map("build")
        self.assertIn("[app/Models](app--Models.md)", self.read("forge-work/map/MAP.md"))
        self.assertIn("GET /bookings", self.read("forge-work/map/app--Http.md"))

    def test_json_and_bad_input(self):
        code, out = self.run_map("check", "--json")
        self.assertEqual((code, json.loads(out)["ok"]), (1, False))
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(codemap.main(["build", os.path.join(self.root, "nowhere")]), 2)
        self.write("forge-work/map/map.json", "{")
        self.assertEqual(self.run_map("build")[0], 2)

    def test_the_map_ignores_itself_and_adds_nothing_else(self):
        self.write("src/a.py", "x = 1\n")
        before = sorted(os.listdir(self.root))
        self.run_map("build")
        self.assertEqual(sorted(set(os.listdir(self.root)) - set(before)), ["forge-work"])
        self.assertEqual(self.read("forge-work/.gitignore"), "*\n")

    def test_a_linked_map_folder_is_never_written(self):
        other = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, other, True)
        os.makedirs(os.path.join(self.root, "forge-work"))
        symlink(self, other, os.path.join(self.root, "forge-work", "map"))
        self.assertEqual(self.run_map("build")[0], 2)
        self.assertEqual(os.listdir(other), [])


class KeptAndCheckedTests(Project):
    def test_a_sentence_with_a_pipe_survives_rebuilds(self):
        self.run_map("build")
        self.fill()
        self.edit("forge-work/map/src.md", "| `src/plain.js` | filled in |", "| `src/plain.js` | Adds net | gross totals |")
        self.edit("forge-work/map/MAP.md", "| 5 | filled in |", "| 5 | booking | billing |")
        self.run_map("build")
        self.run_map("build")
        self.assertIn("Adds net \\| gross totals |", self.read("forge-work/map/src.md"))
        self.assertIn("booking \\| billing |", self.read("forge-work/map/MAP.md"))
        self.assertEqual(self.run_map("check")[0], 0)

    def test_a_file_the_index_names_that_was_renamed_is_reported(self):
        self.run_map("build")
        self.fill()
        self.edit("forge-work/map/MAP.md", "| filled in | b |", "| a booking rule | src/booking.py:3, then `plain.js` |")
        self.edit("forge-work/map/MAP.md", "- money is cents", "- money is cents; see `src/` and `.env`, not User.save")
        self.assertEqual(self.run_map("check")[0], 0)
        os.rename(os.path.join(self.root, "src/booking.py"), os.path.join(self.root, "src/slots.py"))
        self.run_map("build")
        self.fill()
        code, out = self.run_map("check")
        self.assertEqual(code, 1)
        self.assertIn("named in MAP.md but not there (1): src/booking.py.", out)
        self.assertEqual(json.loads(self.run_map("check", "--json")[1])["missing"], ["src/booking.py"])

    def test_a_function_the_index_names_that_no_file_holds_is_reported(self):
        self.run_map("build")
        self.fill()
        self.edit("forge-work/map/MAP.md", "| filled in | b |", "| a booking rule | `src/booking.py` `book_slot` |")
        self.write("src/booking.py", "def book_slot():\n    pass\n")
        self.run_map("build")
        self.fill()
        self.assertEqual(json.loads(self.run_map("check", "--json")[1])["missing"], [])
        self.write("src/booking.py", "def reserve():\n    pass\n")
        self.run_map("build")
        self.fill()
        self.assertEqual(json.loads(self.run_map("check", "--json")[1])["missing"], ["book_slot"])

    def test_a_python_tests_folder_gives_its_command(self):
        self.write("tests/test_booking.py", "import unittest\n")
        self.run_map("build")
        self.assertIn("- `python3 -m unittest discover -s tests`", self.read("forge-work/map/MAP.md"))


class ReadTests(unittest.TestCase):
    def test_a_long_sentence_ends_at_a_clause_and_a_comment_runs_on(self):
        long = "Books a slot for a customer and refuses a double booking, " + "then writes the audit row " * 8
        self.assertEqual(reads.clean(long), "Books a slot for a customer and refuses a double booking")
        self.assertEqual(reads.says("a.js", "// Adds up the totals of an order and\n// rounds once. Not twice.\nlet a;\n"),
                         "Adds up the totals of an order and rounds once.")

    def test_what_a_file_says_about_itself(self):
        for path, text, said in [
            ("a.ts", "// eslint-disable\n// Sends the reminders.\n", "Sends the reminders."),
            ("a.php", "<?php\n\nnamespace App;\n\n/**\n * One booking | slot.\n */\n", "One booking / slot."),
            ("SKILL.md", "---\nname: x\ndescription: >-\n  Maps the\n  code. Use when.\n---\n# x\n", "Maps the code."),
            ("a.md", "# Title here\n", "Title here"),
            ("a.css", "body { color: red; }\n", ""),
        ]:
            with self.subTest(path=path):
                self.assertEqual(reads.says(path, text), said)

    def test_a_licence_notice_is_not_what_a_file_says(self):
        notice = "#\n# This file is part of shop.\n#\n# Copyright (C) 2020 Someone\n# Under the terms of the GNU license.\n#\n\n"
        apache = "# Based on code released under the Apache License 2.0.\n\n"
        self.assertEqual(reads.says("a.py", notice + apache + '"""Books a slot."""\n'), "Books a slot.")
        self.assertEqual(reads.says("a.py", notice + "import os\n"), "")
        self.assertEqual(reads.says("a.js", "/*\n * Copyright (c) 2020 Someone\n */\n// Adds up the order.\n"),
                         "Adds up the order.")
        self.assertEqual(reads.says("a.php", "<?php\n/*\n * (c) Fabien\n * For the full copyright and license\n */\n"
                                             "// Sends the mail.\n"), "Sends the mail.")
        self.assertEqual(reads.says("licence.py", "# Checks the licence keys.\n"), "Checks the licence keys.")
        self.assertEqual(reads.says("shop/__init__.py", notice), "Marks its folder as a Python package.")

    def test_next_routes_and_secret_files(self):
        self.assertEqual(reads.defines("src/app/(shop)/cart/page.tsx", ""), "page /cart")
        for path in (".env", "a/.env.production", "key.pem", "auth.json"):
            self.assertTrue(reads.SECRET.search(path), path)
        self.assertFalse(reads.SECRET.search(".env.example"))


if __name__ == "__main__":
    unittest.main()
