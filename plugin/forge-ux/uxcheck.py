#!/usr/bin/env python3
"""Is a screen calm and clear? Judges what uxmeasure.example.mjs measured against the limits in ux.json.

uxmeasure.mjs opens each page at 1440 and 390 wide and counts what a person sees in the first screen: filled
buttons in a strong colour, menu items, things to click, typefaces, text sizes and weights, strong colours,
corner radii, shadows, motion that never stops, the longest line of text and the form fields. This script
holds those numbers to ux.json (next to it), each rule resting on a UX law of laws.md, and prints one finding
per rule a page breaks, with why and the fix. It reads one JSON file; it changes nothing.

Usage:
    python3 uxcheck.py forge-work/ux/measure.json [--fail-on medium] [--allow few-radii] [--json]

--allow RULE: a rule the user agreed to break on purpose (give it again for more); its findings are listed
as allowed and never fail. --fail-on: the lowest severity that fails (default: high).

Exit codes:
    0  no finding at or above --fail-on
    1  a finding at or above --fail-on: the screen is too busy or inconsistent, fix what the report names
    2  the measure file or ux.json is missing, not JSON, over 5 MB or holds no page
"""

import argparse
import json
import os
import sys

SEVERITIES = ["critical", "high", "medium", "low"]  # most severe first
LIMITS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ux.json")
MAX_BYTES = 5 * 1024 * 1024


def load(path, what):
    """The JSON at PATH. ValueError, naming WHAT, when it is missing, too big or not JSON."""
    try:
        if os.path.getsize(path) > MAX_BYTES:
            raise ValueError("over 5 MB")
        with open(path, encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, ValueError, RecursionError) as error:
        raise ValueError("%s %s cannot be read (%s)" % (what, path, error))


def load_rules(path=LIMITS):
    """The rules of ux.json, each checked for the keys uxcheck needs. ValueError when it is broken."""
    rules = load(path, "the limits file").get("rules")
    if not isinstance(rules, list) or not rules:
        raise ValueError("the limits file %s holds no rules" % path)
    for rule in rules:
        if not isinstance(rule, dict) or not all(isinstance(rule.get(key), str) for key in (
                "id", "measure", "severity", "law", "why", "fix")) or ("max" in rule) == ("min" in rule):
            raise ValueError("a rule in %s needs id, measure, severity, law, why, fix and one of max or min: %r"
                             % (path, rule))
        if rule["severity"] not in SEVERITIES or rule.get("worse_severity", "low") not in SEVERITIES:
            raise ValueError("rule %s has a severity that is not one of %s" % (rule["id"], ", ".join(SEVERITIES)))
    return rules


def value(page, measure):
    """The number a rule reads: the measure itself, or the length of a list. None when the page has none."""
    found = page.get(measure)
    if isinstance(found, bool):
        return None
    if isinstance(found, (int, float)):
        return found
    return len(found) if isinstance(found, list) else None


def judge(page, rule):
    """The severity RULE gives PAGE, or None when the page is within its limit (or has no such measure)."""
    number = value(page, rule["measure"])
    if number is None:
        return None
    if "min" in rule:
        return rule["severity"] if number < rule["min"] else None
    if number <= rule["max"]:
        return None
    return rule.get("worse_severity", rule["severity"]) if "worse" in rule and number > rule["worse"] else rule[
        "severity"]


def shown(page, measure):
    """The measured value in words: a list as its items, a number as it is."""
    found = page.get(measure)
    if isinstance(found, list):
        return "%d (%s)" % (len(found), ", ".join(str(item) for item in found[:8]) + (", ..." if len(found) > 8 else ""))
    return str(found)


def check(data, rules, allowed=()):
    """Every finding for every page of DATA: {rule, severity, law, where, what, why, fix, allowed}."""
    findings = []
    for page in data["pages"]:
        for rule in rules:
            severity = judge(page, rule)
            if severity:
                limit = "at least %s" % rule["min"] if "min" in rule else "at most %s" % rule["max"]
                findings.append({
                    "rule": rule["id"], "severity": severity, "law": rule["law"], "allowed": rule["id"] in allowed,
                    "where": "%s at %spx" % (page.get("path", "?"), page.get("width", "?")),
                    "what": "%s is %s, %s" % (rule["measure"], shown(page, rule["measure"]), limit),
                    "why": rule["why"], "fix": rule["fix"]})
    findings.sort(key=lambda item: (item["allowed"], SEVERITIES.index(item["severity"]), item["where"]))
    return findings


def report(findings, pages, fail_on):
    """The report for people: one block per finding, then one line that says pass or fail."""
    lines = ["UX check of %d measured screen%s (../forge-ux/laws.md has the laws)." % (pages, "" if pages == 1 else "s"), ""]
    for item in findings:
        lines.append("%-8s  %s: %s%s\n          where: %s\n          law:   %s\n          why:   %s\n          fix:   %s\n"
                     % (item["severity"].upper(), item["rule"], item["what"], " (allowed by the user)" if item[
                         "allowed"] else "", item["where"], item["law"], item["why"], item["fix"]))
    failing = failures(findings, fail_on)
    lines.append("FAIL: %d finding%s at %s or above: the screen is too busy or not consistent." % (
        len(failing), "" if len(failing) == 1 else "s", fail_on) if failing else
        "PASS: calm and consistent enough (%d finding%s below %s)." % (
            len(findings), "" if len(findings) == 1 else "s", fail_on))
    return "\n".join(lines)


def failures(findings, fail_on):
    """The findings that fail: not allowed, and at FAIL_ON or more severe."""
    top = SEVERITIES.index(fail_on)
    return [item for item in findings if not item["allowed"] and SEVERITIES.index(item["severity"]) <= top]


def main(argv=None):
    """Judge one measure file. Returns the exit code: 0, 1 or 2 (see the top)."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("file", help="the JSON uxmeasure.mjs wrote")
    parser.add_argument("--fail-on", choices=SEVERITIES, default="high", help="the lowest severity that fails")
    parser.add_argument("--allow", action="append", default=[], metavar="RULE", help="a rule the user agreed to break")
    parser.add_argument("--json", action="store_true", help="print machine-readable JSON")
    args = parser.parse_args(argv)
    try:
        rules, data = load_rules(), load(args.file, "the measure file")
        if not isinstance(data, dict) or not isinstance(data.get("pages"), list) or not data["pages"] or not all(
                isinstance(page, dict) for page in data["pages"]):
            raise ValueError("the measure file %s holds no measured page: run uxmeasure.mjs first" % args.file)
        unknown = sorted(set(args.allow) - {rule["id"] for rule in rules})
        if unknown:
            raise ValueError("--allow names no rule of ux.json: %s" % ", ".join(unknown))
    except ValueError as error:
        print("error: %s" % error, file=sys.stderr)
        return 2
    findings = check(data, rules, set(args.allow))
    failing = failures(findings, args.fail_on)
    if args.json:
        print(json.dumps({"ok": not failing, "fail_on": args.fail_on, "pages": len(data["pages"]),
                          "findings": findings}, indent=2))
    else:
        print(report(findings, len(data["pages"]), args.fail_on))
    return 1 if failing else 0


if __name__ == "__main__":
    sys.exit(main())
