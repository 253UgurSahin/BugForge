#!/usr/bin/env python3
"""Find secrets (API keys, passwords, private keys, tokens) in files before they leak.

Scans a file, or every text file under a folder, line by line, and says what, where, why it matters and how to fix it.
Secrets are masked (sk_l****). Usage: python3 secretscan.py PATH [--json] [--fail-on critical], a folder or one file.

Finds keys of Stripe (also webhook secrets), AWS, GitHub, Slack (also webhooks), Google, SendGrid, Mailgun, OpenAI and
Anthropic, private keys, passwords in connection strings (postgres://user:pass@host) and quoted passwords in code
(password = "...", define('DB_PASSWORD', '...')); in the project's own tests such a password is low, it is test data. A
real .env file (.env, .env.local, ...) is high, its lines are scanned. Two exceptions. One git ignores (so it stays on
this machine) is where secrets belong: no finding, only a line under the report, but a Stripe live key stays critical
(forge works in test mode only). In a folder that is no repository yet, its .gitignore files count the same way; without
git at all: high. One with only public build values (VITE_..., NEXT_PUBLIC_...) is fine, unless a name says SECRET,
PRIVATE or PASSWORD, and so is a .env.production with no settings. Skipped: placeholders (changeme, ${DB_PASS},
App\\Rules\\Password), design tokens (var(--ok), --ok, #0b122080; text-muted for a *_TOKEN name), lines with
forge:allow, SKIP_FOLDERS (.git, node_modules, vendor, build and cache folders, Laravel's bootstrap/cache, forge-work),
symlinks, binary files, files over 1 MB, and a password that is one ordinary word in a translation file (lang/,
locales/: the label of the field). Not checked: unquoted values, spaces, git history.

Exit codes: 0 nothing at or above --fail-on (default: high); 1 at least one finding at or above it; 2 bad usage, a missing path, or something under it could not be read (incomplete scan).
"""

import argparse
import collections
import json
import os
import re
import subprocess
import sys
import tempfile

from _report import counted, grouped, in_test, places, print_report  # next to this script

SEVERITIES = ["critical", "high", "medium", "low"]  # most severe first
MAX_BYTES = 1024 * 1024
SKIP_FOLDERS = set(""".git node_modules vendor venv .venv __pycache__ dist build .next .nuxt out coverage .cache .idea
    .vscode forge-work storage/framework bootstrap/cache""".split())
Rule = collections.namedtuple("Rule", "severity title pattern why fix")

# Keys with a fixed, recognisable shape. The whole match is the secret.
MAIL = "anyone with it can send email in your name and read your contact lists"
AI_BILL = "anyone with it can run up your bill and read what you stored with the provider"
NEW_KEY = "delete it in %s, make a new one, load it from .env"
KEY_RULES = [
    Rule("critical", "Stripe live secret key", re.compile(r"\b[rs]k_live_[0-9A-Za-z]{10,}"),
         "anyone who reads the code can charge cards and issue refunds on your Stripe account",
         "make a new key in the Stripe dashboard, delete the old one, load the new one from .env"),
    Rule("critical", "AWS access key id", re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
         "together with its secret it lets anyone use your Amazon account and run up the bill",
         "switch the key off in the AWS console, make a new one and load it from .env"),
    Rule("critical", "Private key",  # the shown part is the key type (RSA, OPENSSH, ...), masked
         re.compile(r"-----BEGIN (?P<secret>[A-Z0-9 ]*PRIVATE KEY)( BLOCK)?-----"),
         "anyone with it can log in to servers, sign things or decrypt traffic as you",
         "remove it from the code, make a new key pair, revoke the old key wherever it is trusted"),
    Rule("critical", "GitHub token", re.compile(r"\b(?:gh[posu]_\w{30,}|github_pat_\w{22,})"),
         "anyone with it can read and change your repositories, depending on its scopes",
         "revoke it at github.com/settings/tokens, make a new one, load it from .env"),
    Rule("high", "Slack token", re.compile(r"\bxox[abprs]-[0-9]+-[0-9A-Za-z-]{8,}"),
         "anyone with it can read or post messages in your Slack workspace",
         "revoke it in your Slack app settings, make a new one, load it from .env"),
    Rule("high", "Google API key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}"),
         "anyone can use it on your Google Cloud bill unless it is locked to your sites and APIs",
         "lock it to your sites and APIs in the Google Cloud console (or replace it), keep it in .env"),
    Rule("critical", "SendGrid API key", re.compile(r"\bSG\.[\w-]{22}\.[\w-]{43}"), MAIL,
         NEW_KEY % "SendGrid (Settings > API Keys)"),
    Rule("critical", "Mailgun API key", re.compile(r"\bkey-[0-9a-f]{32}\b"), MAIL,
         NEW_KEY % "Mailgun (API Security)"),
    Rule("high", "Stripe webhook secret", re.compile(r"\bwhsec_[0-9A-Za-z]{24,}"),
         "anyone with it can send fake Stripe events, such as a payment, that your app trusts",
         "roll the endpoint's signing secret in Stripe (Webhooks), load the new one from .env"),
    Rule("high", "Slack webhook", re.compile(r"https://hooks\.slack\.com/services/T\w+/B\w+/\w+"),
         "anyone with it can post in your Slack channel", NEW_KEY % "your Slack app settings"),
    Rule("high", "Anthropic API key", re.compile(r"\bsk-ant-[\w-]{20,}"), AI_BILL,
         NEW_KEY % "the Anthropic Console (API keys)"),
    Rule("high", "OpenAI API key", re.compile(r"\bsk-(?:proj-|svcacct-|admin-)?(?=[\w-]{0,200}?\d)"
         r"(?=[\w-]{0,200}?[A-Z])[\w-]{32,}"), AI_BILL,  # random: it has digits and capitals
         NEW_KEY % "the OpenAI dashboard (API keys)"),
    Rule("medium", "Stripe test secret key", re.compile(r"\bsk_test_[0-9A-Za-z]{10,}"),
         "it moves no real money, but it opens your Stripe test data and settings to anyone",
         "load it from .env instead of the code"),
]

# A name that ENDS in one of these words holds a secret (DB_PASSWORD, apiKey); TOKEN_URL and tokenizer do not.
SECRET_NAME = (r"(?i:password|passwd|secret|secret[_-]?key|secret[_-]?access[_-]?key"
               r"|api[_-]?key|token|auth[_-]?key)\d*")

# Passwords that can look like anything. Only the (?P<secret>...) part is the secret.
LOOSE_RULES = [
    Rule("high", "Password inside a connection string",  # scheme://user:password@host, but
         re.compile(r"\b[A-Za-z][A-Za-z0-9+.-]{0,30}://[^\s:/@'\"]*:(?P<secret>[^\s:/@'\"]+)"
                    r"@(?!sha\d+:)[^\s/'\"]+"),  # not docker://image:tag@sha256:... (a digest)
         "anyone who reads the code can log in to that database or service",
         "put the whole URL in .env (for example DATABASE_URL) and change the password"),
    Rule("medium", "Password or secret written in the code",
         re.compile(r"(?:\bdefine\(\s*['\"]\w*?" + SECRET_NAME + r"['\"]\s*,"  # define('DB_PASSWORD',
                    r"|" + SECRET_NAME + r"['\"]?\s*"  # or a name, maybe quoted: 'password'
                    r"(?::\s*\w{1,40}\s*)?(?:=>|:=|=|:))"  # then = : => or :=  (password: str = ok)
                    r"""\s*['"](?P<secret>[^'"\s]{8,})['"]"""),  # a quoted value, 8+ chars, no spaces
         "anyone who reads the code learns it, and it stays in git history after you change it",
         "load it from .env or your framework's config, and change it if it was ever committed"),
]

ENV_FILE = Rule("high", "Real .env file in the project", None,
                "it holds real passwords and keys: they leak if git commits it (even once) or if it "
                "is copied into a container image or a zip", "list .env in .gitignore and "
                ".dockerignore; if `git ls-files` lists it, `git rm --cached` it and change its secrets")
PUBLIC_SECRET = Rule("high", "Secret-looking name in public build settings",
                     re.compile(r"^\s*(?:export\s+)?(?:VITE|NEXT_PUBLIC)_\w*(?i:secret|private|passw)"),
                     "VITE_ and NEXT_PUBLIC_ values go into the JavaScript every visitor downloads",
                     "keep secrets out of the browser: use them in server code, without that prefix")
PUBLIC_NAME = re.compile(r"^\s*(?:export\s+)?(?:VITE|NEXT_PUBLIC)_\w*\s*=")
# the password key in lang/nl says Wachtwoord, the label of a field: one ordinary word in a translation file
TRANSLATION = re.compile(r"(?:^|[/\\])(?:lang|locales?|i18n|translations)[/\\]")
LABEL = re.compile(r"[A-ZÀ-Þ]?[a-zß-ÿ]+(?:-[A-ZÀ-Þ]?[a-zß-ÿ]+)*[.:!?…]*$")

# A real key is random, so only clear fakes are skipped: AKIAIOSFODNN7EXAMPLE, sk_live_yourkey...
KEY_PLACEHOLDER_WORDS = ("example", "placeholder", "xxxxxx", "yours", "your_", "your-")
PLACEHOLDER_VALUES = {"password", "passwd", "pass", "secret", "token", "null", "none"}
# A password-like value that matches this is a placeholder or a reference, not a secret.
PLACEHOLDER = re.compile(r"""
      ^<.*>$ | ^\{.*\}$ | ^\$\{.*\}$ | ^\$[A-Z_][A-Z0-9_]*$   # <pw>  {pw}  ${DB_PASS}  $DB_PASS
    | ^%s$ | ^%\(\w+\)s$ | ://                     # format strings; URLs (checked by the rule above)
    | env\( | getenv | process\.env | os\.environ | ^var\(-- | ^(?:rgb|hsl|oklch|oklab|color)a?\(  # the env; CSS
    | ^--[a-z][a-z0-9-]*$ | ^\#(?:[0-9a-fA-F]{3,4}){1,2}$     # a CSS variable's name, a hex colour: #0b122080
    | ^\(\?[imsx]+\)                                  # a regular expression: (?i)...
    | ^(?:bail|required|nullable|sometimes|string|confirmed)\|   # Laravel rules: required|min:8
    | ^\\{0,2}(?:[A-Za-z_]\w*\\{1,2})+[A-Za-z_]\w*$     # a PHP class name: App\\Rules\\Password
    | (?i: your[-_] | changeme | change[-_]me | example | placeholder | xxx )
""", re.VERBOSE)
TOKEN_VALUE = re.compile(r"(?:color|bg|text|border|ring|fill|stroke|space|radius|rounded|shadow|font|motion|duration"
                         r"|ease|chart|size|layout)-[a-z0-9-]+(?:/\d{1,3})?$")  # a token: text-muted, bg-surface/80

def is_placeholder(rule, value, before=""):
    """True for clear fakes ('changeme', '${DB_PASS}', '<pw>', '****'), and a TOKEN_VALUE after BEFORE's *_TOKEN =."""
    low = value.lower()
    if rule in KEY_RULES:
        return any(word in low for word in KEY_PLACEHOLDER_WORDS)
    token = re.search(r"(?i)token\d*['\"]?\s*(?:=>|:=|=|:)\s*['\"]$", before) and TOKEN_VALUE.match(value)
    return low in PLACEHOLDER_VALUES or len(set(low)) == 1 or PLACEHOLDER.search(value) is not None or bool(token)

def scan_line(line):
    """Return (rule, secret) pairs for one line. Every rule runs; text already reported by one
    rule (a Stripe key assigned to api_key) is not reported again by another."""
    if "forge:allow" in line:  # the user's opt-out for this line
        return []
    hits, taken = [], []  # taken: (start, end) of each secret already reported
    for rule in KEY_RULES + LOOSE_RULES:
        part = "secret" if "secret" in rule.pattern.groupindex else 0  # 0 = the whole match
        for match in rule.pattern.finditer(line):
            start, end = match.span(part)
            seen = any(start < old_end and old_start < end for old_start, old_end in taken)
            if not seen and not is_placeholder(rule, match.group(part), line[match.start():start]):
                hits.append((rule, match.group(part)))
                taken.append((start, end))
    return hits

def make_finding(rule, path, line=None, secret=None):
    """One finding. The secret is masked: first 4 characters (fewer if it is short), then ****."""
    where = path if line is None else "%s:%d" % (path, line)
    masked = secret[:min(4, len(secret) // 3)] + "****" if secret else None
    return {"severity": rule.severity, "title": rule.title, "where": where, "why": rule.why,
            "fix": rule.fix, "file": path, "line": line, "match": masked}

def scan_text(text, path):
    """Scan the text of one file. Pure: no file access, so tests can call it directly."""
    labels = (LOOSE_RULES[1],) if TRANSLATION.search(path) else ()  # any line ending: \r\n, \r or \n
    return [make_finding(rule, path, number, secret)
            for number, line in enumerate(re.split(r"\r\n|\r|\n", text), start=1)
            for rule, secret in scan_line(line) if not (rule in labels and LABEL.match(secret))]

def is_real_env_file(name):
    """'.env' and '.env.local' are real; '.env.example', '.env.sample' etc. are templates."""
    is_env = name == ".env" or name.startswith(".env.")
    return is_env and name.rsplit(".", 1)[-1] not in ("example", "sample", "dist", "template")

def only_public_values(lines, name):
    """True when each setting is a VITE_ or NEXT_PUBLIC_ build value; .env.production may have none."""
    settings = [line for line in lines if line.strip() and not line.lstrip().startswith("#")]
    return (bool(settings) or name == ".env.production") and all(PUBLIC_NAME.match(line) for line in settings)

def git_ignores(file_path, root=None):
    """True when git ignores this file and does not track it (git check-ignore says so). In no repository yet,
    ROOT's .gitignore files are read by git the same way. False when git is missing or says no."""
    folder, name = os.path.split(os.path.abspath(file_path))
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    def git(*args, cwd=folder):  # no GIT_DIR and the like from outside, no fsmonitor program from the repo
        return subprocess.run(["git", "-c", "core.fsmonitor=false", *args], cwd=cwd, env=env, timeout=20,
                              stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode
    try:
        if git("rev-parse", "--git-dir") == 0:
            return git("check-ignore", "-q", "--", name) == 0
        with tempfile.TemporaryDirectory() as empty:  # an empty repository elsewhere: nothing is written in ROOT
            relative = os.path.relpath(os.path.abspath(file_path), os.path.abspath(root or folder))
            return git("init", "-q", "--bare", empty) == 0 and git(
                "--git-dir=" + empty, "--work-tree=.", "check-ignore", "-q", "--", relative, cwd=root or folder) == 0
    except (OSError, subprocess.SubprocessError):
        return False

def env_file_findings(text, path, root=None, local=None):
    """Findings for a real .env file and its lines (see the top). An ignored one goes on LOCAL."""
    lines = re.split(r"\r\n|\r|\n", text)
    if only_public_values(lines, os.path.basename(path)):
        return scan_text(text, path) + [
            make_finding(PUBLIC_SECRET, path, number) for number, line in enumerate(lines, start=1)
            if PUBLIC_SECRET.pattern.match(line) and "forge:allow" not in line]
    if not git_ignores(path, root):
        return [make_finding(ENV_FILE, path)] + scan_text(text, path)
    local is None or local.append(path)  # where secrets belong: named under the report, not a finding
    return [finding for finding in scan_text(text, path) if finding["title"] == "Stripe live secret key"]

def files_under(folder, unreadable):
    """Yield every regular file under FOLDER, minus skipped folders and symlinks.
    Folders that cannot be opened are added to the unreadable list."""
    to_visit = [folder]
    while to_visit:  # a to-do list instead of recursion, so very deep trees work on Python 3.9
        folder = to_visit.pop()
        try:
            entries = list(os.scandir(folder))
        except OSError:
            unreadable.append(folder)
            continue
        parent = os.path.basename(os.path.normpath(folder))  # for 'storage/framework'
        for entry in entries:
            if entry.is_dir(follow_symlinks=False):
                if entry.name not in SKIP_FOLDERS and parent + "/" + entry.name not in SKIP_FOLDERS:
                    to_visit.append(entry.path)
            elif entry.is_file(follow_symlinks=False):
                yield entry.path

def scan_path(path):
    """Scan a file or folder. Returns (findings sorted most severe first, stats): how many files
    were checked, how many were skipped (binary or over 1 MB) and which could not be read."""
    findings, unreadable, checked, skipped, local = [], [], 0, 0, []
    root = path if os.path.isdir(path) else os.path.dirname(os.path.abspath(path))
    for file_path in files_under(path, unreadable) if os.path.isdir(path) else [path]:
        real_env = is_real_env_file(os.path.basename(file_path))
        try:
            with open(file_path, "rb") as handle:
                data = handle.read(MAX_BYTES + 1)
        except OSError:
            unreadable.append(file_path)
            continue
        if len(data) > MAX_BYTES or b"\0" in data[:8192]:  # too big, or binary (a NUL byte)
            skipped += 1
            findings += [make_finding(ENV_FILE, file_path)] if real_env else []
            continue
        checked, text = checked + 1, data.decode("utf-8", errors="replace")
        found = env_file_findings(text, file_path, root, local) if real_env else scan_text(text, file_path)
        if os.path.isdir(path):  # a made-up password in a test is test data; a real key stays what it is
            rel = os.path.relpath(file_path, path).replace(os.sep, "/")  # as in_test() reads it
            found = [in_test([item], rel)[0] if item["title"] == LOOSE_RULES[1].title else item for item in found]
        findings.extend(found)
    findings.sort(key=lambda f: (SEVERITIES.index(f["severity"]), f["file"], f["line"] or 0))
    return findings, {"files_checked": checked, "files_skipped": skipped,
                      "unreadable": sorted(unreadable), **({"local_env": sorted(local)} if local else {})}

def format_human(findings, summary):
    """The plain-text report: one block per finding, then what was checked and the verdict."""
    lines = []
    for f, items in grouped(findings):
        matches = [item["match"] for item in items if item["match"]]
        found = ["          found: " + ", ".join(dict.fromkeys(matches))] if matches else []
        lines += ["%-8s  %s%s" % (f["severity"].upper(), f["title"], counted(items)),
                  "          where: " + places(item["where"] for item in items)]
        lines += found + ["          why:   " + f["why"], "          fix:   " + f["fix"], ""]
    counts = ", ".join("%d %s" % (summary[sev], sev) for sev in SEVERITIES if summary[sev])
    noun = "finding" if len(findings) == 1 else "findings"
    result = "%d %s: %s." % (len(findings), noun, counts) if findings else "No findings."
    skipped = ", skipped: %d (binary or over 1 MB)" % summary["files_skipped"] if summary["files_skipped"] else ""
    lines.append("Files checked: %d%s. %s" % (summary["files_checked"], skipped, result))
    if summary.get("local_env"):
        lines.append("Ignored by git, as it should be (never commit or share it): " + ", ".join(summary["local_env"]))
    verdict = "FAIL: at least one finding is %s or worse." if summary["failed"] else "PASS: nothing is %s or worse."
    lines.append("INCOMPLETE, so not a pass. Could not read: " + ", ".join(summary["unreadable"])
                 if summary["unreadable"] else verdict % summary["fail_on"])
    # A file name with bytes that are not UTF-8 prints as \udce9 instead of crashing the output.
    return "\n".join(lines).encode("utf-8", "backslashreplace").decode("utf-8")

def main(argv=None):
    """Run the scan from the command line. Returns the exit code: 0, 1 or 2 (see the top)."""
    getattr(sys.stdout, "reconfigure", lambda **_: None)(errors="backslashreplace")  # cp1252 pipes: escapes, no crash
    parser = argparse.ArgumentParser(description="Find secrets (keys, passwords, tokens) in files.")
    parser.add_argument("path", help="file or folder to scan")
    parser.add_argument("--json", action="store_true", help="print machine-readable JSON")
    parser.add_argument("--fail-on", choices=SEVERITIES, default="high",
                        help="exit 1 when a finding is this bad or worse (default: high)")
    args = parser.parse_args(argv)
    if not (os.path.isfile(args.path) or os.path.isdir(args.path)):
        print("error: %s is not a file or folder that exists" % args.path, file=sys.stderr)
        return 2
    findings, stats = scan_path(args.path)
    too_bad = any(SEVERITIES.index(f["severity"]) <= SEVERITIES.index(args.fail_on) for f in findings)
    summary = {sev: len([f for f in findings if f["severity"] == sev]) for sev in SEVERITIES}
    summary.update(stats, total=len(findings), fail_on=args.fail_on, failed=too_bad or bool(stats["unreadable"]))
    print_report(json.dumps({"findings": findings, "summary": summary}, indent=2) if args.json
                 else format_human(findings, summary))  # a reader that stops early (| head) is fine
    return 2 if stats["unreadable"] else 1 if too_bad else 0  # 2: some files were never read

if __name__ == "__main__":
    sys.exit(main())
