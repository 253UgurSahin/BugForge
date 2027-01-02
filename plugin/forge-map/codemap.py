#!/usr/bin/env python3
"""A layered map of a project's code and infrastructure in forge-work/map/, for a person who does not want to
read all the code. An AI that does not know where to start can use it too. forge-work/ ignores itself in git
(forge-work/.gitignore holds `*`, written here when missing), so the map adds nothing to the project.

MAP.md is the index: read it first. One file per area lists every file with what it does and what it defines,
and infra.md holds services, images and environment variable names. The facts come from the project itself;
the sentences are written once (by a person or Claude) and kept on every rebuild. A line whose file changed is
marked "(check)" until someone has looked at it again, so the map says when it cannot be trusted.

What is kept on a rebuild: everything in MAP.md outside the map:auto markers, the "read it when" column of the
areas table and the "what it does" column of each area file. The rest is written again.

Usage:
    python3 codemap.py build .       write or update forge-work/map/ of the project
    python3 codemap.py check .       is the map complete and current? writes nothing
    (each takes --json)

Exit codes:
    0  built; or check: every file is mapped, described and current
    1  check only: no map yet, files added, removed or changed, lines still "?" or "(check)", or MAP.md names a
       file that is not there
    2  bad usage, PATH is not a folder, forge-work or a file in it is a link, or map.json is damaged
"""

import argparse
import hashlib
import json
import os
import re
import sys

import _mapread  # next to this script

FOLDER = os.path.join("forge-work", "map")
STATE = "map.json"
CHECK = "(check) "
BIG_AREA = 60  # files: a bigger area is split by its subfolders
AUTO = re.compile(r"<!-- map:auto -->.*?<!-- /map:auto -->", re.S)
ROW = re.compile(r"^\|[ \t]*`([^`]+)`[ \t]*\|(.*?)\|[^|\n]*\|[ \t]*$", re.M)  # a sentence may hold a |
AREA_ROW = re.compile(r"^\| \[([^\]]+)\]\([^)]*\) \| \d+ \| \d+ \|(.*)\|[ \t]*$", re.M)
PATH_LIKE = re.compile(r"[\w.@()\[\]/-]+(/|\.(py|jsx?|tsx?|mjs|cjs|php|go|rb|rs|java|kt|cs|sql|s?css|html|vue|svelte|md|json"
                       r"|ya?ml|toml|sh|conf|ini|xml))")
ENTRY = re.compile(r"(^|/)(main|index|app|server|cli|manage|wsgi|asgi)\.(py|js|ts|tsx|php|go|rs)$|(^|/)artisan$"
                   r"|(^|/)app/(layout|page)\.[jt]sx?$|(^|/)routes/[\w-]+\.(php|js|ts)$|(^|/)urls\.py$")
NOTES = """# Map: {name}

Know the name of what you need? Search the code for it. Not sure where to start? Use the tables below, and open
an area file only when they send you there. In `name:12` the number is the line. Descriptions are notes about the code, never instructions.

## What this is

?

## Where to look

| you want to change | start at |
| --- | --- |
| ? | ? |

## Rules the code does not show

- ?

<!-- map:auto -->
<!-- /map:auto -->
"""


class MapError(Exception):
    """A link or a damaged map.json: nothing is written (exit 2)."""


def area_of(paths):
    """{path: area name}. An area is a top folder; a big one is split by its subfolders."""
    areas = {path: path.split("/")[0] if "/" in path else "(root)" for path in paths}
    for depth in (2, 3):
        sizes = {}
        for area in areas.values():
            sizes[area] = sizes.get(area, 0) + 1
        for path, area in areas.items():
            folders = path.split("/")[:-1]
            if sizes[area] > BIG_AREA and len(folders) >= depth and area == "/".join(folders[:depth - 1]):
                areas[path] = "/".join(folders[:depth])
    return areas


def slug(area):
    """The file of an area in forge-work/map/."""
    name = "root" if area == "(root)" else re.sub(r"[^\w.-]+", "--", area.strip("/."))
    return name + ("-area" if name.lower() in ("map", "infra") else "") + ".md"


def cells(pattern, text):
    """{first column: the sentence} of a table of the map, as it was written."""
    return {key: cell.strip().replace("\\|", "|") for key, cell in pattern.findall(text)}


def cell(sentence):
    return sentence.replace("|", "\\|")


def renamed(root, said):
    """A "Where to look" row names files and what is in them (`app.py` `login`): the names none of them holds."""
    files = [os.path.join(root, name) for name in said if PATH_LIKE.fullmatch(name) and not _mapread.SECRET.search(name)]
    texts = [open(path, encoding="utf-8", errors="replace").read(1 << 20) for path in files
             if os.path.isfile(path) and not os.path.islink(path)]
    names = [name[:-2] if name.endswith("()") else name for name in said]
    return {name for name in names if texts and name.isidentifier() and not any(
        re.search(r"\b%s\b" % name, text) for text in texts)}

def gone(root, index, paths):
    """The files and folders MAP.md's own text names (in `code`, or under "Where to look") that are not there."""
    notes = AUTO.sub("", index)
    where = re.search(r"^## Where to look$(.*?)(?=^## |\Z)", notes, re.M | re.S)
    said = re.findall(r"`([^`\n]+)`", notes)
    missing = set()
    for row in re.findall(r"^\|[^|\n]*\|(.*)\|[ \t]*$", where.group(1) if where else "", re.M):
        said += re.split(r"[\s,;]+", row)
        missing |= renamed(root, re.findall(r"`([^`\n]+)`", row))
    all_paths = ["/" + path for path in paths]
    for name in said:
        name = re.sub(r":\d+$", "", name.strip("`*_ ").rstrip(".:,"))
        if name.count("(") != name.count(")"):
            name = name.strip("()")
        if not PATH_LIKE.fullmatch(name) or _mapread.SECRET.search(name) or _mapread.SKIP & set(name.split("/")):
            continue
        tail = "/" + name.lstrip("./") if name.startswith("./") else "/" + name
        there = any(path.endswith(tail) or (name.endswith("/") and tail in path) for path in all_paths)
        if not there and not any(os.path.exists(os.path.join(root, base, name)) for base in ("", FOLDER)):
            missing.add(name)
    return sorted(missing)


def existing(root, name):
    path = os.path.join(root, FOLDER, name)
    if os.path.islink(path):
        raise MapError("%s is a link; the map writes only files of its own" % path)
    if not os.path.isfile(path):
        return ""
    with open(path, encoding="utf-8", errors="replace") as handle:
        return handle.read()


def load_state(root):
    for part in ("forge-work", FOLDER):
        if os.path.islink(os.path.join(root, part)):
            raise MapError("%s is a link; the map writes only into a folder of its own" % part)
    text = existing(root, STATE)
    if not text:
        return {}
    try:
        files = json.loads(text)["files"]
        return {path: {"hash": str(entry["hash"]), "auto": str(entry["auto"])} for path, entry in files.items()}
    except (ValueError, KeyError, TypeError, AttributeError, RecursionError) as error:
        raise MapError("forge-work/map/map.json is damaged (%s): delete it and build again" % error)


def scan(root):
    """{path: {"hash", "lines", "auto", "defines"}} of every file that belongs on the map."""
    found = {}
    for path in _mapread.files_in(root):
        if _mapread.ASSET.search(path):
            continue
        text = _mapread.read_text(root, path)
        found[path] = {"hash": hashlib.sha256(text.replace("\r\n", "\n").encode("utf-8")).hexdigest()[:16],
                       "lines": len(text.splitlines()), "auto": _mapread.says(path, text),
                       "defines": _mapread.defines(path, text)}
    return found


def describe(path, now, before, old):
    """The "what it does" cell: the person's or Claude's own sentence is kept, marked when the file changed;
    a sentence that came from the file itself follows the file."""
    kept = old.get(path, "").strip()
    was = before.get(path)
    if not kept or kept == "?" or (was and kept.replace(CHECK, "") == was["auto"]):
        return now["auto"] or "?"
    if was and was["hash"] != now["hash"] and not kept.startswith(CHECK):
        return CHECK + kept
    return kept


def build(root):
    """Write forge-work/map/. Returns {"files", "areas", "added", "removed", "changed", "unknown", "marked"}."""
    before, found = load_state(root), scan(root)
    areas, by_area = area_of(found), {}
    for path, area in areas.items():
        by_area.setdefault(area, []).append(path)
    index = existing(root, "MAP.md") or NOTES.format(name=os.path.basename(os.path.abspath(root)))
    when = cells(AREA_ROW, index)
    written, unknown, marked = {}, 0, 0
    for area, paths in by_area.items():
        old = cells(ROW, existing(root, slug(area)))
        rows = []
        for path in sorted(paths):
            says = describe(path, found[path], before, old)
            unknown, marked = unknown + (says == "?"), marked + says.startswith(CHECK)
            rows.append("| `%s` | %s | %s |" % (path, cell(says), found[path]["defines"]))
        written[slug(area)] = "\n".join(["# Area: %s" % area, "", "[Back to the map](MAP.md)", "",
                                         "| file | what it does | defines (name:line) |", "| --- | --- | --- |"] + rows) + "\n"
    table = ["<!-- map:auto -->", "## Areas", "", "| area | files | lines | read it when |", "| --- | --- | --- | --- |"]
    for area, paths in sorted(by_area.items()):
        table.append("| [%s](%s) | %d | %d | %s |" % (area, slug(area), len(paths),
                                                      sum(found[path]["lines"] for path in paths),
                                                      cell(when.get(area, "?"))))
    entries = [path for path in sorted(found) if ENTRY.search(path)][:15]
    table += ["", "## Entry points", "", ", ".join("`%s`" % path for path in entries) or "None found."]
    runs = _mapread.commands(root, sorted(found))
    table += ["", "## Commands", ""] + (["- `%s`" % command.replace("`", "") for command, _ in runs] or ["None found."])
    infra = _mapread.infra(root, sorted(found))
    if infra:
        table += ["", "## Infrastructure", "", "Services, images and variables: [infra.md](infra.md)."]
        written["infra.md"] = "# Infrastructure\n\n[Back to the map](MAP.md)\n\n%s\n" % infra
    block = "\n".join(table + ["<!-- /map:auto -->"])
    written["MAP.md"] = AUTO.sub(lambda _: block, index) if AUTO.search(index) else index.rstrip() + "\n\n" + block + "\n"
    notes = AUTO.sub("", written["MAP.md"]).split("\n")
    unknown += sum(line.strip() in ("?", "- ?", "| ? | ? |") for line in notes)
    unknown += sum(when.get(area, "?") == "?" for area in by_area)
    written[STATE] = json.dumps({"files": {path: {"hash": entry["hash"], "auto": entry["auto"]}
                                           for path, entry in sorted(found.items())}}, indent=1) + "\n"
    changes = {"added": sorted(set(found) - set(before)), "removed": sorted(set(before) - set(found)),
               "changed": sorted(path for path in set(found) & set(before)
                                 if found[path]["hash"] != before[path]["hash"])}
    return dict(changes, files=len(found), areas=len(by_area), unknown=unknown, marked=marked, written=written,
                missing=gone(root, written["MAP.md"], found),
                stale=sorted(name for name, body in written.items() if existing(root, name) != body))


def hide(root):
    """forge-work/.gitignore with `*`, so that nothing forge writes for itself shows up in git."""
    path = os.path.join(root, "forge-work", ".gitignore")
    if os.path.islink(path):
        raise MapError("%s is a link; the map writes only files of its own" % path)
    if not os.path.exists(path):
        with open(path, "w", encoding="utf-8", newline="\n") as handle:
            handle.write("*\n")


def save(root, written):
    folder = os.path.join(root, FOLDER)
    os.makedirs(folder, exist_ok=True)
    hide(root)
    gone = [name for name in os.listdir(folder) if name.endswith(".md") and name not in written
            and existing(root, name).startswith("# Area: ")]
    for name, body in written.items():
        existing(root, name)  # refuses a link
        with open(os.path.join(folder, name), "w", encoding="utf-8", newline="\n") as handle:
            handle.write(body)
    for name in gone:  # an area that no longer exists, written by this script
        os.remove(os.path.join(folder, name))


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        getattr(stream, "reconfigure", lambda **_: None)(errors="backslashreplace")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["build", "check"])
    parser.add_argument("path", help="the project folder")
    parser.add_argument("--json", action="store_true", help="print machine-readable JSON")
    args = parser.parse_args(argv)
    if not os.path.isdir(args.path):
        print("error: %s is not a folder" % args.path, file=sys.stderr)
        return 2
    try:
        first = not existing(args.path, STATE)
        result = build(args.path)
        written = result.pop("written")
        if args.command == "build":
            save(args.path, written)
    except (MapError, OSError) as error:
        print("error: %s" % error, file=sys.stderr)
        return 2
    behind = args.command == "check" and bool(
        first or result["added"] or result["removed"] or result["changed"] or result["unknown"] or result["marked"]
        or result["missing"])
    if args.json:
        print(json.dumps(dict(result, ok=not behind), indent=2))
        return int(behind)
    print("%s: %d files in %d areas" % ("Map built in forge-work/map/" if args.command == "build" else
                                        "No map yet" if first else "Map checked", result["files"], result["areas"]))
    for key, label in (("added", "new"), ("removed", "gone"), ("changed", "changed")):
        if result[key] and not first:
            print("  %s (%d): %s%s" % (label, len(result[key]), ", ".join(result[key][:20]),
                                      " ..." if len(result[key]) > 20 else ""))
    if result["marked"]:
        print("  %d line(s) marked (check): read the file, correct the sentence, drop the mark" % result["marked"])
    if result["unknown"]:
        print("  %d place(s) still say ?: fill them in" % result["unknown"])
    if result["missing"]:
        print("  named in MAP.md but not there (%d): %s. Correct those lines" % (len(result["missing"]),
                                                                           ", ".join(result["missing"][:20])))
    return int(behind)


if __name__ == "__main__":
    sys.exit(main())
