#!/usr/bin/env python3
"""Tell what this computer can run: OS, tool versions, database servers, Docker or Podman, and per stack
profile whether it can run here and what is missing.

forge proposes a stack from this, and forge-build takes its container tool from it. It asks each tool only
for its version, from the home folder, and connects to 127.0.0.1 on the two database ports. It changes
nothing and installs nothing.

Usage:
    python3 envcheck.py          readable
    python3 envcheck.py --json   os, tools, databases, containers, profiles

Exit codes:
    0  done, also when tools are missing
    2  bad usage
"""

import argparse
import glob
import importlib.util
import json
import os
import platform
import re
import shutil
import socket
import subprocess
import sys

TOOLS = ("node", "npm", "php", "composer", "git", "mariadb", "mysql", "psql", "sqlite3")
SERVERS = {"mariadb": (3306, ("mariadbd", "mysqld"), ("/usr/sbin/mariadbd", "/usr/sbin/mysqld",
                                                      "/usr/local/mysql/bin/mysqld")),
           "postgresql": (5432, ("pg_ctl", "postgres"), ("/usr/lib/postgresql/*/bin/pg_ctl",))}
PHP_EXTENSIONS = ("ctype", "curl", "dom", "fileinfo", "mbstring", "pdo_mysql", "tokenizer")  # Laravel on MariaDB
NAMES = {"node": "Node.js", "npm": "npm", "php": "PHP", "composer": "Composer", "git": "git"}


def which(name):
    """The tool on PATH. Not one in the current folder: Windows would look there first, and a project
    could bring its own composer.bat."""
    path = shutil.which(name)
    if path and os.path.dirname(os.path.abspath(path)) == os.getcwd():
        return None
    return path


def run(args, timeout=15):
    """(exit code, output) of a tool, (None, "") when it cannot be started or hangs."""
    try:
        done = subprocess.run(args, capture_output=True, text=True, errors="replace", timeout=timeout,
                              cwd=os.path.expanduser("~"), stdin=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError):
        return None, ""
    return done.returncode, done.stdout + done.stderr


def version_in(tool, text):
    """The version in a --version line. MariaDB's client prints its own protocol number first."""
    if tool in ("mariadb", "mysql"):
        found = re.search(r"\d+\.\d+\.\d+", text) or re.search(r"\d+(?:\.\d+)+", text)
    else:
        found = re.search(r"\d+(?:\.\d+)+", text)
    return found.group(0) if found else None


def version(tool):
    path = which(tool)
    if not path:
        return None
    code, out = run([path, "--version"])
    return version_in(tool, out) if code == 0 else None


def listening(port):
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.5):
            return True
    except OSError:
        return False


def server(port, names, paths):
    installed = any(which(name) for name in names) or any(glob.glob(path) for path in paths)
    return {"installed": installed, "listening": listening(port), "port": port}


def container_tool(name):
    """docker or podman on this machine, or None. A `docker` that is Podman's stand-in counts as podman."""
    path = which(name)
    if not path:
        return None
    code, out = run([path, "--version"])
    if code != 0 or (name == "docker" and "podman" in out.lower()):
        return None
    compose = run([path, "compose", "version"])[0] == 0 or (name == "podman" and bool(which("podman-compose")))
    return {"tool": name, "version": version_in(name, out), "compose": compose,
            "running": run([path, "info"])[0] == 0}


def containers():
    """The one to use: running first, with compose first, Docker before Podman. Others under "also"."""
    found = [tool for tool in map(container_tool, ("docker", "podman")) if tool]
    found.sort(key=lambda tool: (not tool["running"], not tool["compose"]))
    if not found:
        return {"tool": None, "version": None, "compose": False, "running": False, "also": []}
    return dict(found[0], also=[tool["tool"] for tool in found[1:]])


def operating_system():
    name = " ".join(part for part in (platform.system(), platform.release()) if part)
    if platform.system() == "Darwin":
        name = "macOS " + platform.mac_ver()[0]
    try:
        with open("/etc/os-release", encoding="utf-8") as handle:
            pretty = re.search(r'(?m)^PRETTY_NAME="?([^"\n]*)', handle.read())
        name = pretty.group(1) if pretty else name
    except OSError:
        pass  # only Linux has this file
    return {"system": platform.system(), "name": name, "machine": platform.machine()}


def look():
    tools = {"python": platform.python_version()}
    tools.update((tool, version(tool)) for tool in TOOLS)
    extensions = []
    if tools["php"]:
        extensions = run([which("php"), "-m"])[1].lower().split()
    return {"os": operating_system(), "tools": tools, "php_extensions": extensions,
            "python_venv": importlib.util.find_spec("ensurepip") is not None,
            "databases": {name: server(*spec) for name, spec in SERVERS.items()},
            "containers": containers()}


def number(text):
    return tuple(int(part) for part in (text or "0").split("."))


def judge(facts):
    """Per profile: can it run here, what is missing (each a sentence a person can act on), and notes."""
    tools, databases = facts["tools"], facts["databases"]

    def need(tool, minimum=None, why=""):
        if not tools[tool]:
            return ["%s is not installed%s." % (NAMES[tool], why)]
        if minimum and number(tools[tool]) < number(minimum):
            return ["%s %s is too old: %s or newer is needed." % (NAMES[tool], tools[tool], minimum)]
        return []

    def node():
        found = number(tools["node"])
        if tools["node"] and ((20, 19) <= found < (21,) or found >= (22, 12)):
            return need("npm")
        return (need("node", "22.12") or []) + need("npm")  # Vite 8: 20.19+ or 22.12+

    def database(*kinds):
        names = {"mariadb": "MariaDB/MySQL", "postgresql": "PostgreSQL"}
        if any(databases[kind]["listening"] for kind in kinds):
            return [], []
        stopped = [names[kind] for kind in kinds if databases[kind]["installed"]]
        if stopped:
            return [], ["The %s server is installed but not answering on 127.0.0.1: start it." % " and ".join(stopped)]
        label = " or ".join(names[kind] for kind in kinds)
        return ["No %s server: install one, or give the address of one you already run." % label], []

    profiles = {}
    missing, notes = database("mariadb")
    missing = need("git") + need("php", "8.3") + need("composer") + node() + missing
    if tools["php"]:
        absent = [name for name in PHP_EXTENSIONS if name not in facts["php_extensions"]]
        missing += ["PHP lacks the extension(s) %s." % ", ".join(absent)] if absent else []
    profiles["laravel"] = (missing, notes)

    missing, notes = database("postgresql", "mariadb")
    python = number(tools["python"])
    if python < (3, 10):
        missing.append("Python %s is too old: 3.10 or newer is needed." % tools["python"])
    elif python < (3, 12):
        notes.append("Python %s: use Django 5.2 LTS, Django 6 needs 3.12." % tools["python"])
    if not facts["python_venv"]:
        missing.append("Python cannot make a virtual environment (Debian and Ubuntu: install python3-venv).")
    profiles["django"] = (need("git") + missing, notes)

    missing, notes = database("postgresql")
    profiles["next"] = (need("git") + node() + missing, notes)
    profiles["static"] = (need("git") + node(), [])
    return {name: {"can_run": not missing, "missing": missing, "notes": notes}
            for name, (missing, notes) in profiles.items()}


def render(report):
    tools = report["tools"]
    lines = ["OS: %s (%s)" % (report["os"]["name"], report["os"]["machine"]),
             "Tools: " + ", ".join("%s %s" % (name, found) for name, found in tools.items() if found),
             "Not installed: " + (", ".join(name for name, found in tools.items() if not found) or "nothing")]
    for name, state in report["databases"].items():
        lines.append("%s server: %s" % (name, "answers on %d" % state["port"] if state["listening"] else
                                        "installed, not running" if state["installed"] else "none"))
    box = report["containers"]
    lines.append("Containers: none (only needed for the docker/ folder)" if not box["tool"] else
                 "Containers: %s %s, compose %s, %s" % (box["tool"], box["version"], "yes" if box["compose"] else "no",
                                                        "running" if box["running"] else "not running"))
    lines.append("Stack profiles:")
    for name, profile in report["profiles"].items():
        lines.append("  %s: %s" % (name, "can run here" if profile["can_run"] else "cannot run here yet"))
        lines += ["    - " + text for text in profile["missing"] + profile["notes"]]
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    report = look()
    report["profiles"] = judge(report)
    print(json.dumps(report, indent=2) if args.json else render(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
