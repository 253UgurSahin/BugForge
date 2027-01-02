"""Shared by the scripts in this folder that print a report of findings (codecheck.py, flowcheck.py, deps.py,
headers.py, pagecheck.py): printing it to a reader that may stop early, and the blocks people read.

Not a script: no command line. The scripts next to it import it by name, which works because Python puts a
script's own folder first on sys.path. Standard library only.
"""

import errno
import os
import re
import sys

SEVERITIES = ["critical", "high", "medium", "low"]  # most severe first


# A file of the project's own tests, as a path from the scanned folder. Only root test folders and test file
# names: app/api/test/route.ts is a page of the app, not a test.
TEST_FILE = re.compile(r"^(?:tests?|__tests__|spec|e2e|cypress)/|(?:^|/)__tests__/|\.(?:test|spec)\.[cm]?[jt]sx?$"
                       r"|(?:^|/)test_[^/]*\.py$|_test\.(?:py|go)$|Test\.php$")


# Code and manifests forge's own checks do not read. A script says so: silence would read as "clean".
OTHER_CODE = {".go": "Go", ".rb": "Ruby", ".java": "Java", ".kt": "Kotlin", ".cs": "C#", ".rs": "Rust",
              ".swift": "Swift", ".dart": "Dart", ".ex": "Elixir", ".exs": "Elixir", ".scala": "Scala",
              ".c": "C/C++", ".cc": "C/C++", ".cpp": "C/C++"}
OTHER_MANIFESTS = {"go.mod": ("Go", "govulncheck ./..."), "Cargo.toml": ("Rust", "cargo audit"),
                   "Gemfile": ("Ruby", "bundle audit"), "pom.xml": ("Java", "osv-scanner scan source -r ."),
                   "build.gradle": ("Java/Kotlin", "osv-scanner scan source -r ."),
                   "build.gradle.kts": ("Java/Kotlin", "osv-scanner scan source -r ."),
                   "mix.exs": ("Elixir", "osv-scanner scan source -r ."),
                   "pubspec.yaml": ("Dart", "osv-scanner scan source -r .")}


def other_manifests(names):
    """[(file, why it was not checked)] for the manifests of other languages among the file NAMES of a folder."""
    found = [(name, OTHER_MANIFESTS[name]) for name in sorted(names) if name in OTHER_MANIFESTS]
    found += [(name, ("C#", "dotnet list package --vulnerable")) for name in sorted(names) if name.endswith(".csproj")]
    return [(name, "%s packages are not checked by this script: run `%s` when it is installed" % pair)
            for name, pair in found]


def not_read_line(counts):
    """{"Go": 34, "Ruby": 1} as one line, or "" when there is nothing to say."""
    listed = ", ".join("%s (%d %s)" % (name, count, "file" if count == 1 else "files") for name, count in sorted(counts.items()))
    return "NOT READ, so this says nothing about them: " + listed if listed else ""


def in_test(findings, relative):
    """FINDINGS of the file at RELATIVE: in the project's own tests they are low, since none of it ships."""
    if not TEST_FILE.search(relative):
        return findings
    return [dict(item, severity="low", title=item["title"] + " (in a test)") for item in findings]


def count_other(root, skip, read=()):
    """{language: files} of the code under ROOT that the caller does not read (READ: the suffixes it does)."""
    counts = {}
    for _, subfolders, names in os.walk(root):
        subfolders[:] = [name for name in subfolders if name not in skip]
        for name in names:
            suffix = os.path.splitext(name)[1].lower()
            if suffix in OTHER_CODE and suffix not in read:
                counts[OTHER_CODE[suffix]] = counts.get(OTHER_CODE[suffix], 0) + 1
    return counts


def grouped(findings, key=("severity", "title", "why", "fix")):
    """The same problem in ten places is one block: [(first finding, [findings])], in the order found."""
    blocks = {}
    for finding in findings:
        blocks.setdefault(tuple(finding.get(part) for part in key), []).append(finding)
    return [(items[0], items) for items in blocks.values()]


def places(wheres):
    """["a.js:3", "a.js:9", "b.js:1"] as "a.js:3, 9; b.js:1"."""
    lines = {}
    for where in wheres:
        path, _, line = where.rpartition(":")
        if not path or not line.isdigit():
            path, line = where, ""
        lines.setdefault(path, []).append(line)
    return "; ".join(path + (":" + ", ".join(filter(None, found)) if any(found) else "") for path, found in lines.items())


def counted(items):
    return " (%d places)" % len(items) if len(items) > 1 else ""


def print_report(text):
    """Print TEXT. When the reader stopped early (| head), end quietly, without a traceback."""
    try:
        print(text, flush=True)
    except OSError as error:
        if error.errno not in (errno.EPIPE, errno.EINVAL):  # EINVAL: what Windows says there
            raise
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())


def format_findings(findings, summary, intro):
    """The report for people: the intro, one block per finding, then a one-line summary."""
    lines = [intro, ""]
    for f, items in grouped(findings):
        lines.append("%-8s  %s%s\n          where: %s\n          why:   %s\n          fix:   %s\n"
                     % (f["severity"].upper(), f["title"], counted(items), places(i["where"] for i in items),
                        f["why"], f["fix"]))
    counts = ", ".join("%d %s" % (summary[sev], sev) for sev in SEVERITIES if summary[sev])
    noun = "finding" if len(findings) == 1 else "findings"
    lines.append("%d %s: %s." % (len(findings), noun, counts) if findings else "No findings.")
    return "\n".join(lines)
