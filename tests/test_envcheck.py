import contextlib
import io
import json
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _load import load  # noqa: E402

envcheck = load("forge", "envcheck")


def facts(**tools):
    """A machine with every tool and both database servers; TOOLS overrides a version (None: absent)."""
    found = dict({"python": "3.13.1", "node": "24.2.0", "npm": "11.0.0", "php": "8.4.5", "composer": "2.8.6",
                  "git": "2.43.0", "mariadb": "11.8.2", "mysql": None, "psql": "18.1", "sqlite3": None}, **tools)
    up = {"installed": True, "listening": True, "port": 0}
    return {"os": {"system": "Linux", "name": "Ubuntu", "machine": "x86_64"}, "tools": found,
            "php_extensions": list(envcheck.PHP_EXTENSIONS), "python_venv": True,
            "databases": {"mariadb": dict(up, port=3306), "postgresql": dict(up, port=5432)},
            "containers": {"tool": None, "version": None, "compose": False, "running": False, "also": []}}


class JudgeTests(unittest.TestCase):
    def test_a_full_machine_can_run_every_profile(self):
        for name, profile in envcheck.judge(facts()).items():
            with self.subTest(profile=name):
                self.assertEqual(profile, {"can_run": True, "missing": [], "notes": []})

    def test_each_missing_thing_is_a_sentence(self):
        machine = facts(php="8.1.2", composer=None, node="18.19.0", git=None)
        machine["php_extensions"].remove("pdo_mysql")
        machine["databases"]["mariadb"] = {"installed": False, "listening": False, "port": 3306}
        self.assertEqual(envcheck.judge(machine)["laravel"]["missing"], [
            "git is not installed.", "PHP 8.1.2 is too old: 8.3 or newer is needed.", "Composer is not installed.",
            "Node.js 18.19.0 is too old: 22.12 or newer is needed.",
            "No MariaDB/MySQL server: install one, or give the address of one you already run.",
            "PHP lacks the extension(s) pdo_mysql."])

    def test_node_20_19_is_enough_and_22_11_is_not(self):
        for version, fine in (("20.19.0", True), ("20.18.0", False), ("21.7.0", False), ("22.11.0", False),
                              ("22.12.0", True), (None, False)):
            with self.subTest(version=version):
                self.assertEqual(envcheck.judge(facts(node=version))["static"]["can_run"], fine)

    def test_an_older_python_gets_the_lts(self):
        django = envcheck.judge(facts(python="3.11.2"))["django"]
        self.assertTrue(django["can_run"])
        self.assertEqual(django["notes"], ["Python 3.11.2: use Django 5.2 LTS, Django 6 needs 3.12."])
        self.assertFalse(envcheck.judge(facts(python="3.9.6"))["django"]["can_run"])

    def test_a_stopped_server_is_a_note_not_a_gap(self):
        machine = facts()
        machine["databases"]["postgresql"]["listening"] = False
        result = envcheck.judge(machine)
        self.assertEqual(result["next"]["notes"], ["The PostgreSQL server is installed but not answering on "
                                                   "127.0.0.1: start it."])
        self.assertTrue(result["next"]["can_run"])
        self.assertEqual(result["django"]["notes"], [])  # MariaDB answers, and Django can use that one


class VersionTests(unittest.TestCase):
    def test_the_version_in_each_tools_line(self):
        for tool, line, version in (
                ("node", "v22.22.0\n", "22.22.0"), ("php", "PHP 8.4.5 (cli) (built: Mar 2025)", "8.4.5"),
                ("mariadb", "mariadb  Ver 15.1 Distrib 10.11.8-MariaDB, for debian-linux-gnu", "10.11.8"),
                ("psql", "psql (PostgreSQL) 16.9 (Ubuntu 16.9-0ubuntu0.24.04.1)", "16.9"),
                ("composer", "Composer version 2.8.6 2025-02-25 13:03:50", "2.8.6")):
            with self.subTest(tool=tool):
                self.assertEqual(envcheck.version_in(tool, line), version)

    def test_a_tool_in_the_current_folder_is_not_run(self):
        with mock.patch.object(envcheck.shutil, "which", return_value=os.path.join(os.getcwd(), "composer.bat")):
            self.assertIsNone(envcheck.which("composer"))


class ContainerTests(unittest.TestCase):
    def machine(self, installed, answers):
        """INSTALLED tools on PATH; ANSWERS maps (tool, first argument) to (exit code, output)."""
        def run(args, timeout=15):
            return answers.get((args[0], args[1]), (1, ""))
        with mock.patch.object(envcheck, "which", lambda name: name if name in installed else None), \
                mock.patch.object(envcheck, "run", run):
            return envcheck.containers()

    def test_none(self):
        self.assertEqual(self.machine((), {})["tool"], None)

    def test_podman_alone_with_podman_compose(self):
        box = self.machine(("podman", "podman-compose"),
                           {("podman", "--version"): (0, "podman version 4.9.3"), ("podman", "info"): (0, "")})
        self.assertEqual((box["tool"], box["version"], box["compose"], box["running"]), ("podman", "4.9.3", True, True))

    def test_a_docker_that_is_podman_counts_as_podman(self):
        box = self.machine(("docker", "podman"), {("docker", "--version"): (0, "podman version 5.0.0"),
                                                  ("podman", "--version"): (0, "podman version 5.0.0")})
        self.assertEqual((box["tool"], box["also"]), ("podman", []))

    def test_the_one_that_runs_goes_first(self):
        box = self.machine(("docker", "podman"), {("docker", "--version"): (0, "Docker version 29.1.0, build x"),
                                                  ("podman", "--version"): (0, "podman version 5.0.0"),
                                                  ("podman", "info"): (0, "")})
        self.assertEqual((box["tool"], box["also"]), ("podman", ["docker"]))


class MainTests(unittest.TestCase):
    def test_both_outputs_on_this_machine(self):
        for argv in ([], ["--json"]):
            with self.subTest(argv=argv), contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(envcheck.main(argv), 0)
            text = out.getvalue()
            if argv:
                report = json.loads(text)
                self.assertEqual(sorted(report["profiles"]), ["django", "laravel", "next", "static"])
                self.assertIn(report["containers"]["tool"], ("docker", "podman", None))
            else:
                self.assertIn("Stack profiles:", text)


if __name__ == "__main__":
    unittest.main()
