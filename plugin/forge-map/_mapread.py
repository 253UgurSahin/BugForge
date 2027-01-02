"""What codemap.py reads from a project: which files there are, what each one says about itself, the names it
defines, and the facts about running it (commands, compose services, images, environment variable names).

Not a script: no command line. It reads text and never runs anything from the project. A file of secrets
(.env and its kin, keys) is never opened, and a symlink is never followed.
"""

import json
import os
import re
import subprocess

MAX_BYTES = 512 * 1024
SKIP = {".git", "node_modules", "vendor", "venv", ".venv", "__pycache__", "dist", "build", ".next", ".nuxt",
        "out", "coverage", ".cache", ".idea", ".vscode", "forge-work", "staticfiles", "target"}
ASSET = re.compile(r"\.(png|jpe?g|gif|webp|avif|ico|svg|woff2?|ttf|otf|eot|mp4|webm|mp3|pdf|zip|gz|mo)$", re.I)
NOISE = re.compile(r"(^|/)(package-lock\.json|composer\.lock|yarn\.lock|pnpm-lock\.yaml|poetry\.lock|uv\.lock"
                   r"|bun\.lockb?|Cargo\.lock|go\.sum|\.DS_Store)$|\.min\.(js|css)$|\.map$|\.pyc$")
SECRET = re.compile(r"(^|/)(\.env(\.(?!example$|sample$|dist$|template$)[\w.-]+)?|auth\.json|\.npmrc|id_rsa"
                    r"|[^/]+\.(pem|key|p12|pfx))$", re.I)
NOT_SAID = re.compile(r"^(!|eslint|prettier|@ts-|ts-|use strict|copyright|\(c\)|spdx|license|-\*-|coding[:=]"
                      r"|noqa|phpcs|syntax=|<\?|\?>|\{\{|[-=*#~_ ]*$)", re.I)
LICENCE = re.compile(r"copyright\s*(\(c\)|©|\d{4})|\(c\)\s*\d{4}|spdx-license-identifier|licensed (under|to)"
                     r"|under the [\w .,-]{0,40}licen[cs]e|all rights reserved|free software foundation"
                     r"|@(license|copyright)\b|full copyright and licen[cs]e", re.I)
COMMENT_BLOCK = re.compile(r"\s*(?:(?:[ \t]*(?:#(?![!\[])|//|--(?=\s))[^\n]*(?:\n|$))+|/\*.*?\*/|<!--.*?-->|\{\{--.*?--\}\})", re.S)
DEFINES = {
    ".py": r"^(?:async\s+)?(?:def|class)\s+([A-Za-z]\w*)",
    ".js": r"^(?:export\s+(?:default\s+)?)?(?:async\s+)?(?:function\*?|class)\s+([A-Za-z_$][\w$]*)"
           r"|^export\s+(?:const|let|interface|type|enum)\s+([A-Za-z_$][\w$]*)",
    ".php": r"^\s*(?:abstract\s+|final\s+)?(?:class|interface|trait|enum)\s+(\w+)"
            r"|^\s*public\s+(?:static\s+)?function\s+([a-zA-Z]\w*)",
    ".go": r"^(?:func\s+(?:\([^)]*\)\s*)?|type\s+)([A-Z]\w*)",
    ".rb": r"^\s*(?:class|module|def)\s+([A-Za-z][\w:.?!]*)",
    ".rs": r"^\s*pub\s+(?:async\s+)?(?:fn|struct|enum|trait|mod)\s+(\w+)",
    ".java": r"^\s*(?:public\s+)?(?:abstract\s+|final\s+)?(?:class|interface|enum|record)\s+(\w+)",
    ".sql": r"(?i)^\s*create\s+(?:or\s+replace\s+)?(?:table|view)\s+(?:if\s+not\s+exists\s+)?[`\"]?(\w+)",
}
ALIASES = {".jsx": ".js", ".ts": ".js", ".tsx": ".js", ".mjs": ".js", ".cjs": ".js", ".vue": ".js",
           ".svelte": ".js", ".kt": ".java", ".cs": ".java"}
ROUTES = [r"Route::(get|post|put|patch|delete|resource|apiResource)\(\s*['\"]([^'\"]*)",  # Laravel
          r"\b(?:app|router)\.(get|post|put|patch|delete)\(\s*['\"`](/[^'\"`]*)",  # Express and alike
          r"@(?:app|router|bp)\.(get|post|put|patch|delete|route)\(\s*['\"]([^'\"]*)"]  # Flask, FastAPI


def files_in(root):
    """The files of ROOT, relative with / separators, sorted: what git knows and does not ignore, else every
    file outside the folders in SKIP."""
    found = None
    if os.path.isdir(os.path.join(root, ".git")):
        try:  # fsmonitor off: a project's own git config must not make this run a program
            done = subprocess.run(["git", "-c", "core.fsmonitor=false", "ls-files", "-z", "-co",
                                   "--exclude-standard"], cwd=root, capture_output=True, timeout=120,
                                  encoding="utf-8", errors="replace")
            found = [name for name in done.stdout.split("\0") if name] if done.returncode == 0 else None
        except (OSError, subprocess.SubprocessError):
            found = None
    if found is None:
        found = []
        for folder, subfolders, names in os.walk(root):
            subfolders[:] = [name for name in subfolders if name not in SKIP]
            found += [os.path.relpath(os.path.join(folder, name), root).replace(os.sep, "/") for name in names]
    return sorted(path for path in set(found)
                  if not SKIP & set(path.split("/")[:-1]) and not path.startswith("docs/map/")
                  and not NOISE.search(path) and not SECRET.search(path)
                  and os.path.isfile(os.path.join(root, path)) and not os.path.islink(os.path.join(root, path)))


def read_text(root, path):
    """The text of ROOT/PATH, or "" for an asset, a binary, a big file, a secret file or a link out of ROOT."""
    full = os.path.join(root, path)
    inside = os.path.realpath(full).startswith(os.path.realpath(root) + os.sep)
    if ASSET.search(path) or SECRET.search(path) or not inside or not os.path.isfile(full) \
            or os.path.getsize(full) > MAX_BYTES:
        return ""
    with open(full, "rb") as handle:
        data = handle.read()
    return "" if b"\0" in data[:4096] else data.decode("utf-8", "replace")


def clean(line, limit=160):
    """One line for a table cell: no comment marks, no pipes that break the row, not too long. A long one loses
    its asides in brackets and then ends at a clause, so it reads as a whole; only without one, at a word."""
    line = re.sub(r"\s+", " ", line.strip().strip("\"'#*/").replace("<!--", "").replace("-->", "")).strip()
    line = line.replace("|", "/")
    if len(line) > limit:
        line = re.sub(r" \([^()]*\)", "", line)
    if len(line) <= limit:
        return line
    breaks = [found.start() for found in re.finditer(r"[;:,](?= )| \(| - ", line[:limit]) if found.start() >= 50]
    return line[:breaks[-1]] if breaks else line[:limit].rsplit(" ", 1)[0] + " ..."


def sentence(first, rest):
    """The first sentence of a comment, which may run over the next comment lines."""
    parts = [first]
    for line in rest:
        more = re.match(r"\s*(?://+|#+(?![!\[])|\*(?!/)|--(?=\s))\s*(\S.*)", line)
        if not more or re.search(r"([.!?]|\*/|-->)\s*$", parts[-1]) or more.group(1).startswith("@"):
            break
        parts.append(more.group(1))
    return re.split(r"(?<=[.!?])\s", " ".join(parts).replace("*/", "").replace("--}}", "").strip())[0]


def unlicensed(text):
    """TEXT without the licence notice at its top: it says nothing about this file."""
    start = end = re.match(r"(?:#!.*\n|<\?php.*\n|[ \t]*\r?\n)*", text).end()
    block = COMMENT_BLOCK.match(text, end)
    while block and LICENCE.search(block.group()):
        end = block.end()
        block = COMMENT_BLOCK.match(text, end)
    return text[:start] + text[end:].lstrip("\r\n")


def says(path, text):
    """What the file says about itself: its docstring, top comment or first heading, as one line. "" if nothing."""
    name = path.rsplit("/", 1)[-1].lower()
    if not name.endswith((".md", ".mdx")):  # there "#" is a title, not a comment
        text = unlicensed(text[:12000])
    head = text[:4000]
    if name == "__init__.py" and all(not line.strip() or line.startswith("#") for line in head.split("\n")):
        return "Marks its folder as a Python package."
    if name.endswith((".md", ".mdx")):
        front = re.match(r"---\n(?:.*\n)*?description:[ \t]*(?:[>|]-?[ \t]*\n)?((?:[ \t]*\S.*\n)(?:[ \t]+\S.*\n)*)", head)
        if front:  # a skill or a page with frontmatter: the first sentence of its description says more than its title
            return clean(re.split(r"(?<=\.)\s", " ".join(front.group(1).split()).strip("\"'"))[0])
        found = re.search(r"^#\s+(.+)$", head, re.M)
        return clean(found.group(1)) if found else ""
    if name.endswith(".py"):
        found = re.match(r"(?:\s*#[^\n]*\n)*\s*[rubRUB]*(\"\"\"|''')\s*(.+?)(?:\n\s*\n|\1)", head, re.S)
        if found:
            return clean(re.split(r"(?<=\.)\s", " ".join(found.group(2).split()))[0])
    if name.endswith(".json"):
        found = re.search(r'^\s*\{\s*"(?:_about|about|description)":\s*"([^"]+)"', head)
        return clean(re.split(r"(?<=\.)\s", found.group(1))[0]) if found else ""
    if name.endswith((".csv", ".txt", ".lock")):
        return ""
    lines = head.split("\n")
    for number, line in enumerate(lines[:12]):
        stripped = line.strip()
        comment = re.match(r"(//+|#+(?!\[)|/\*+|<!--|\{\{--|\*(?!\S)|--(?=\s))\s*(.*)", stripped)
        if comment:
            words = clean(comment.group(2).replace("*/", "").replace("--}}", ""))
            if words and not NOT_SAID.match(words):
                return clean(sentence(comment.group(2), lines[number + 1:number + 5]))
        elif stripped and not re.match(r"(<\?php|declare|['\"]use |package |namespace |<!doctype|<html|$)",
                                       stripped, re.I) and number > 0:
            break
    return ""


def defines(path, text, limit=5):
    """The names and routes PATH defines, each with its line as name:12, as a short list; "" when none."""
    kind = os.path.splitext(path)[1].lower()
    line = lambda at: text.count("\n", 0, at) + 1
    names = {}  # name -> its first line
    pattern = DEFINES.get(ALIASES.get(kind, kind))
    if pattern:
        for found in re.finditer(pattern, text, re.M):
            group = next((number for number in range(1, len(found.groups()) + 1) if found.group(number)), 0)
            if group and not found.group(group).startswith("_"):
                names.setdefault(found.group(group), line(found.start(group)))
    routes = {}
    for one in ROUTES:
        for found in re.finditer(one, text):
            routes.setdefault("%s %s" % (found.group(1).upper(), found.group(2) or "/"), line(found.start(1)))
    if path.endswith("urls.py"):
        for found in re.finditer(r"\bpath\(\s*['\"]([^'\"]*)", text):
            routes.setdefault("path /%s" % found.group(1), line(found.start(1)))
    listed = ["%s:%d" % item for item in list(routes.items()) + list(names.items())]
    page = re.match(r"(?:.*/)?app/(?:(.*)/)?(page|route)\.[jt]sx?$", path)
    if page:  # Next.js: the folder is the route
        listed.insert(len(routes), "%s /%s" % (page.group(2), re.sub(r"\([^)]*\)/?", "", page.group(1) or "")))
    listed = [one.replace("|", "/") for one in listed]
    return ", ".join(listed[:limit]) + (" +%d" % (len(listed) - limit) if len(listed) > limit else "")


def compose_services(text):
    """[(service, image or build, ports)] of a compose file, by indentation."""
    block = re.search(r"^services:[ \t]*\n((?:(?:[ \t]+.*|[ \t]*(?:#.*)?)\n?)*)", text, re.M)
    if not block:
        return []
    indent = re.search(r"^([ \t]+)[\w.-]+:", block.group(1), re.M)
    found = []
    for part in re.split(r"^(?=%s[\w.-]+:)" % (indent.group(1) if indent else "  "), block.group(1), flags=re.M):
        name = re.match(r"[ \t]+([\w.-]+):", part)
        if not name:
            continue
        image = re.search(r"^\s+image:\s*(\S+)", part, re.M)
        ports = re.search(r"^\s+ports:\s*\n((?:\s+-\s.*\n?)+)", part, re.M)
        found.append((name.group(1), image.group(1) if image else "built here" if "build:" in part else "?",
                      " ".join(port.strip("\"'") for port in re.findall(r"-\s+(\S+)", ports.group(1))) if ports else ""))
    return found


def test_command(root, paths):
    """The command for a Python tests folder, which no manifest names."""
    tests = [path for path in paths if re.match(r"tests?/(.*/)?test_\w+\.py$", path)]
    if not tests:
        return []
    folder = tests[0].split("/")[0]
    unittest = any(re.search(r"^(import unittest|from unittest)", read_text(root, path), re.M) for path in tests[:10])
    return [("python3 -m unittest discover -s %s" % folder if unittest else "pytest %s" % folder, folder)]


def commands(root, paths):
    """[(command, where it is defined)] to run, test and build: package.json and composer.json scripts, Make
    targets, manage.py and artisan."""
    found = []
    for path in paths:
        folder, _, name = path.rpartition("/")
        where = "cd %s && " % folder if folder else ""
        if name in ("package.json", "composer.json") and path.count("/") < 3:
            try:
                scripts = json.loads(read_text(root, path) or "{}").get("scripts", {})
            except (ValueError, AttributeError, RecursionError):
                continue
            tool = "npm run" if name == "package.json" else "composer"
            found += [("%s%s %s" % (where, tool, key), path) for key in scripts if not key.startswith(("pre", "post"))]
        elif name == "Makefile" and path.count("/") < 2:
            found += [("%smake %s" % (where, key), path)
                      for key in re.findall(r"^([a-zA-Z][\w-]*):(?!=)", read_text(root, path), re.M)]
        elif name in ("manage.py", "artisan"):
            found.append((where + ("python manage.py" if name == "manage.py" else "php artisan"), path))
    return (found + test_command(root, paths))[:25]


def infra(root, paths):
    """The infrastructure as Markdown: services, images, ports, CI and environment variable names (never values)."""
    lines, names = [], []
    for path in paths:
        name = path.rsplit("/", 1)[-1]
        if re.match(r"((docker|podman)-)?compose[\w.-]*\.ya?ml$", name):
            lines += ["", "## Services in `%s`" % path, "", "| service | image | ports |", "| --- | --- | --- |"]
            lines += ["| %s | %s | %s |" % row for row in compose_services(read_text(root, path))]
        elif re.match(r"(Dockerfile|Containerfile)(\.(?!dockerignore)[\w-]+)?$", name):
            text = read_text(root, path)
            lines += ["", "## Image `%s`" % path, "", "From: %s. Exposes: %s." % (
                ", ".join(re.findall(r"^FROM\s+(?:--\S+\s+)?(\S+)", text, re.M | re.I)) or "?",
                ", ".join(re.findall(r"^EXPOSE\s+(.+?)\s*$", text, re.M | re.I)) or "nothing")]
        elif re.match(r"\.?env\.(example|sample|dist|template)$|env\.example$", name):
            names += re.findall(r"^\s*(?:export\s+)?([A-Za-z_]\w*)\s*=", read_text(root, path), re.M)
        elif path.startswith(".github/workflows/") or name == ".gitlab-ci.yml":
            lines += ["", "CI: `%s`" % path]
        elif name in ("nginx.conf", "Caddyfile", "Procfile") or path.endswith((".tf", ".service", ".timer")):
            lines += ["", "Config: `%s`" % path]
    if names:
        lines += ["", "## Environment variables (names only)", "", ", ".join(sorted(set(names)))]
    return "\n".join(lines).strip()
