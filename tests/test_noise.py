"""Tests for forge-check's quiet and honest reports: one block per problem, no alarm for safe code that an
untouched project holds, and a word about the languages a script does not read."""

import os
import shutil
import tempfile
import unittest

from _load import load

codecheck = load("forge-check", "codecheck")
craftcheck = load("forge-check", "craftcheck")
report = load("forge-check", "_report")


def findings(text, language="js"):
    return codecheck.scan_text(text, language, "src/a.js")


class NoiseTests(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root)

    def write(self, name, text):
        path = os.path.join(self.root, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)

    def test_text_written_in_the_code_is_no_raw_html_but_a_variable_is(self):
        for safe in ['el.innerHTML = "<p>Nothing yet</p>";', "el.innerHTML = `<b>hi</b>`;",
                     "<script dangerouslySetInnerHTML={{ __html: JSON.stringify(data).replace(/</g, '\\\\u003c') }} />"]:
            with self.subTest(safe=safe):
                self.assertEqual(findings(safe), [])
        for unsafe in ["el.innerHTML = name;", "el.innerHTML = `<b>${name}</b>`;", "el.innerHTML = '<b>' + name;",
                       "<script dangerouslySetInnerHTML={{ __html: JSON.stringify(data) }} />"]:
            with self.subTest(unsafe=unsafe):
                self.assertEqual([f["rule"] for f in findings(unsafe)], ["js-raw-html"])

    def test_one_problem_in_three_places_is_one_block(self):
        found = findings("a.innerHTML = x;\nb.innerHTML = y;\nc.innerHTML = z;\n")
        out = codecheck.format_human(found, {"critical": 0, "high": 0, "medium": 3, "low": 0, "total": 3,
                                             "files_checked": 1, "files_skipped": [], "unreadable": []})
        self.assertEqual(out.count("Raw HTML put into the page"), 1)
        self.assertIn("(3 places)", out)
        self.assertIn("src/a.js:1, 2, 3", out)
        self.assertEqual(report.places(["a.js:3", "b.js:1", "a.js:9", "package.json"]),
                         "a.js:3, 9; b.js:1; package.json")

    def test_risky_code_in_a_test_is_low_and_unread_languages_are_named(self):
        self.write("tests/run.js", "eval(input);\n")
        self.write("app/api/test/route.js", "eval(input);\n")
        self.write("cmd/main.go", "package main\n")
        found, stats = codecheck.scan_path(self.root)
        self.assertEqual(sorted((f["file"], f["severity"]) for f in found),
                         [("app/api/test/route.js", "high"), ("tests/run.js", "low")])
        self.assertEqual(stats["other_languages"], {"Go": 1})
        self.assertIn("NOT READ", report.not_read_line(stats["other_languages"]))

    def test_markup_framework_config_and_anonymous_functions_are_no_code_smell(self):
        markup = "".join("      <li>row %d</li>\n" % number for number in range(50))
        self.write("app/page.tsx", "export default function Home() {\n  return (\n    <ul>\n" + markup +
                   "    </ul>\n  );\n}\n")
        block = "".join("    'key%d' => env('KEY_%d'),\n" % (number, number) for number in range(8))
        self.write("config/database.php", "<?php\nreturn [\n" + block + "];\n$again = [\n" + block + "];\n")
        self.write("app.js", "list.forEach(function (a, b, c, d) {\n  go(a);\n});\n")
        found, _ = craftcheck.check(self.root, craftcheck.load_rules())
        self.assertEqual(found, [])

    def test_a_query_made_of_fixed_text_is_no_injection_but_one_outside_value_is(self):
        safe = ('def day(c, q):\n    sql = "select * from a"\n    if q:\n        sql += " where n = ?"\n'
                '    c.execute(sql + " order by n", [q])\n',
                'ORDER = " order by n"\ndef f(c):\n    c.execute("select * from a" + ORDER)\n',
                'def f(c, ids):\n    marks = ",".join("?" * len(ids))\n'
                '    c.execute("select * from a where id in (%s)" % marks, ids)\n',
                'def f(c, a):\n    parts = []\n    parts.append("a = ?")\n'
                '    c.execute("select * from a where " + " and ".join(parts), [a])\n')
        for code in safe:
            with self.subTest(safe=code):
                self.assertEqual(findings(code, "python"), [])
        unsafe = ('def f(c, q):\n    sql = "select * from a"\n    sql += " where n = " + q\n'
                  '    c.execute(sql + " order by n")\n',
                  'def f(c, q):\n    parts = []\n    parts.append(q)\n'
                  '    c.execute("select * from a where " + " and ".join(parts))\n',
                  'T = "a"\ndef g(x):\n    global T\n    T = x\ndef f(c):\n    c.execute("select * from " + T)\n',
                  'def f(c):\n    for name in tables():\n        c.execute("select * from " + name)\n',
                  'from x import TABLE\ndef f(c):\n    c.execute("select * from " + TABLE)\n')
        for code in unsafe:
            with self.subTest(unsafe=code):
                self.assertEqual([f["rule"] for f in findings(code, "python")], ["py-sql"])

    def test_a_plain_page_is_not_counted_and_the_forge_work_folder_is_not_scanned(self):
        self.write("page.html", "<p>hi</p>\n")
        self.write("templates/day.html", "<td>{{ note|safe }}</td>\n")
        self.write("forge-work/design/x.py", "eval(x)\n")
        found, stats = codecheck.scan_path(self.root)
        self.assertEqual([f["where"] for f in found], ["templates/day.html:1"])
        self.assertEqual(stats["files_checked"], 1)


if __name__ == "__main__":
    unittest.main()
