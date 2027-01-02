#!/usr/bin/env python3
"""The forge gate: which phase comes next, and may this phase be marked done?

forge-work/state.json records the mode and each phase that is done (with the user's words of go and the time)
or skipped (with the reason). A phase is done only when its exit checks pass (phasecheck.py, next to this script),
the words are given and every earlier phase (MODES) is done or skipped. In auto mode the words are those the user
asked for it with (done --auto): no new go per phase, but for secure (ASKS). motion is skipped only at look level 1.
Only this script writes state.json. Run it from the project root. init also writes forge-work/.gitignore (`*`).

Usage:
    python3 gate.py init --mode idea --about 'a booking app for my salon'   (clone, idea or improve)
    python3 gate.py status | check plan     every phase and the next step | one phase's exit checks (--json)
    python3 gate.py done plan --approved 'ja, ga door'       (auto mode: --auto '<the user's ask for it>')
    python3 gate.py skip compare --reason 'no rivals worth reading'     (the optional phases only)

Exit codes:
    0  state started, checks passed, phase recorded, or status shown
    1  refused: a check fails, no words or no reason, an earlier phase is still open, the phase may not be skipped
       (motion: only at look level 1 or none), --auto for secure, or a state exists already (init without --force)
    2  a phase not in this mode; a damaged or linked state.json (a link is never read); for status, done and
       skip no state.json here (check then only looks at the files: run status first); for init, done and skip a
       linked forge-work (init: or its .gitignore): nothing written
"""

import argparse
import datetime
import json
import os
import re
import shlex
import subprocess
import sys
import unicodedata

import _files  # next to this script: a file in forge-work written whole

STATE = os.path.join("forge-work", "state.json")
LINKED = ("%s is a link. forge writes only into a folder of its own in the project, so it wrote nothing. "
          "Change nothing yourself: tell the user and ask them to look (ls -la forge-work).")
VERSION = 1  # of the state.json format
TIMEOUT = 1800  # seconds for one phase's exit checks: up to two scripts of 600 seconds each, and more
HERE = os.path.dirname(os.path.abspath(__file__))  # phases.json, phasecheck.py and level.py are next to this script
try:  # phases.json: each mode's phases, which may be skipped, each one's skill, what the gate says (see its _about)
    with open(os.path.join(HERE, "phases.json"), encoding="utf-8") as table:
        table = json.load(table)
    MODES, OPTIONAL, ONLY, KEPT, ADDED, RETIRED, ASKS, PARTS, STEPS = (table[key] for key in (
        "modes", "optional", "skip_only", "kept", "added", "retired", "asks", "parts", "steps"))
except (OSError, ValueError, LookupError, TypeError) as table_error:
    sys.exit("error: forge/phases.json is missing or broken (%s)" % table_error)
PHASES = list(dict.fromkeys(phase for phases in MODES.values() for phase in phases))
SKILL = {**{phase: "forge-" + phase for phase in PHASES},  # the skill to run for a phase: its own, or the part of one
         **{phase: "forge-%s %s" % (skill, phase) for skill, parts in PARTS.items() for phase in parts}}
AUTO = "auto mode: "  # what auto mode records starts with this
PYTHON = shlex.quote(sys.executable) if os.name == "nt" and sys.executable else "python3"  # no python3 on Windows
PLACEHOLDER = re.compile(r"^(<.*>|\{\{.*\}\}|TEXT)$", re.S)  # copied from the docs, not said by the user
TIME = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:[+-]\d\d:\d\d)?\Z")  # as this script writes it
ESCAPE = {code: "\\u%04x" % code for code in [*range(0x10000), *range(0xE0000, 0xE0080)]  # hidden or acted on:
          if unicodedata.category(chr(code)) in ("Cc", "Cf", "Cs", "Zl", "Zp")}  # no words, shown as \u escapes


class StateError(Exception):
    """No state.json, a damaged one, a phase that is not in its mode, or a link where it would write (exit 2)."""


def now():
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


def shows(text):
    """TEXT has a character a reader sees: more than spaces, line breaks, control and format characters."""
    return any(ord(char) not in ESCAPE and not char.isspace() for char in text)


def quote(text):
    """TEXT in double quotes as JSON writes it, with hidden and control characters as \\u escapes."""
    return json.dumps(text, ensure_ascii=False).translate(ESCAPE)


def is_time(text):
    """TEXT is a time as this script writes it, and one the calendar has: not 2026-11-31, hour 25 or +99:99."""
    try:  # TypeError: not a text. OSError: a time with no offset is local, and Windows has none before 1970
        return datetime.datetime.fromisoformat(text).timestamp() is not None and bool(TIME.match(text))
    except (TypeError, ValueError, OverflowError, OSError):  # fromisoformat and timestamp: as last_go reads it
        return False


def state_problem(state):
    """What is wrong with a loaded state.json, in plain words, or None. Only what gate.py writes passes:
    it keeps the phases in order (those ADDED later aside), so a gap or a placeholder means a hand edit."""
    if not (isinstance(state, dict) and type(state.get("version")) is int and state["version"] == VERSION
            and str(state.get("mode")) in MODES and isinstance(state.get("phases"), dict)
            and is_time(state.get("started"))):
        return "it is not a forge state: version %d, a mode (clone, idea or improve), phases, a start time" % VERSION
    for phase, entry in state["phases"].items():
        entry = entry if isinstance(entry, dict) else {}
        if phase in RETIRED:
            continue
        words = entry.get({"done": "approved", "skipped": "reason"}.get(str(entry.get("status"))))
        if (phase not in MODES[state["mode"]] or not isinstance(words, str) or not shows(words)
                or PLACEHOLDER.match(words.strip()) or not is_time(entry.get("at"))
                or (entry["status"] == "skipped" and phase not in OPTIONAL)):
            return "%r is not a %s phase done with the user's words or skipped with a reason, at a time" % (
                phase, state["mode"])
    recorded = [phase for phase in MODES[state["mode"]] if phase in state["phases"]]
    gap = [phase for phase in still_open(state, recorded[-1]) if phase not in ADDED] if recorded else []
    return "%s is recorded while %s before it is not" % (recorded[-1], ", ".join(gap)) if gap else None


def load_state(root, phase=None):
    """The state in ROOT. StateError when it is missing or damaged, or PHASE is not in its mode."""
    path = os.path.join(root, STATE)
    if not os.path.lexists(path):
        raise StateError("no forge state in %s. Run gate.py in the project root, or start: gate.py init" % path)
    if os.path.islink(path):  # it could point anywhere: a pipe would hang this, /dev/zero fill the memory
        raise StateError(LINKED % STATE)
    try:
        with open(path, encoding="utf-8") as handle:
            state = json.load(handle)
        problem = state_problem(state)
    except (OSError, ValueError, RecursionError) as error:
        state, problem = None, "it cannot be read as JSON (%s)" % error
    if problem:
        raise StateError("%s is damaged: %s. Do not guess: tell the user. Only with their go: gate.py init --mode "
                         "<mode> --force (approvals go; reports must be newer than the new start)." % (path, problem))
    if phase and phase not in MODES[state["mode"]]:
        raise StateError("%s is not a phase of %s mode: %s" % (phase, state["mode"], ", ".join(MODES[state["mode"]])))
    return state


def write_whole(root, name, text):
    """Write forge-work/NAME whole (a state as JSON): a temporary file next to it, then a rename over the old
    one, which replaces a link there instead of following it. Never into a linked forge-work (StateError)."""
    folder = os.path.join(root, "forge-work")
    if os.path.islink(folder):
        raise StateError(LINKED % "forge-work")
    _files.write_whole(folder, name, text if isinstance(text, str) else json.dumps(text, indent=2, ensure_ascii=False)
                       + "\n")


def still_open(state, phase=None):
    """The phases before PHASE (or all phases) that are not done or skipped yet."""
    order = MODES[state["mode"]]
    return [name for name in order[:order.index(phase) if phase else None] if name not in state["phases"]]


def last_go(state, phase):
    """The time of the last go before PHASE: the start, or the latest phase before it that was recorded."""
    order, stamp = MODES[state["mode"]], lambda at: datetime.datetime.fromisoformat(at).timestamp()
    return max([state["started"]] + [entry["at"] for name, entry in state["phases"].items()
                                     if order.index(name) < order.index(phase)], key=stamp)


def exit_checks(root, phase, state=None, as_json=False, until=None):
    """Run phasecheck.py for PHASE in ROOT and show what it says: 0 when every check passes, else 1. With a STATE: in
    its mode, and the report must be newer than the last go before it and its inputs before UNTIL (its own go)."""
    command = [sys.executable, os.path.join(HERE, "phasecheck.py"), phase] + (state and [
        "--mode", state["mode"], "--since", last_go(state, phase)] + (["--until", until] if until else []) or [])
    try:
        done = subprocess.run(command + (["--json"] if as_json else []), cwd=root, stdin=subprocess.DEVNULL,
                              capture_output=True, encoding="utf-8", errors="replace", timeout=TIMEOUT,
                              env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    except subprocess.TimeoutExpired:
        print("FAIL: the exit checks of %s did not finish within %d seconds." % (phase, TIMEOUT))
        return 1
    print(done.stdout, end="")
    print(done.stderr, end="", file=sys.stderr)
    return 0 if done.returncode == 0 else 1


def next_step(state):
    """The next step in plain words, with the commands to run: one of phases.json's steps, filled in."""
    waiting, gate = still_open(state), PYTHON + " " + shlex.quote(os.path.abspath(__file__))
    if not waiting:
        return STEPS["done"]
    mode = "plain" if waiting[0] in ASKS else {True: "auto", False: "plain", None: "default"}[state.get("auto")]
    text = STEPS[mode]  # ASKS: never --auto; None: nothing recorded yet, so neither choice was made
    return (text + STEPS["skip"] * skippable(state, waiting[0])).format(waiting[0], gate, SKILL[waiting[0]],
                                                                     ONLY.get(waiting[0], ""))


def skippable(state, phase):
    return phase in OPTIONAL and phase not in KEPT.get(state["mode"], [])


def refuse(text):
    print("REFUSED: " + text)
    return 1


def cmd_init(root, args):
    for name in ("forge-work", "forge-work/.gitignore", STATE):  # git stores links: a repo can carry any as one
        if os.path.islink(os.path.join(root, name)):
            raise StateError(LINKED % name)
    if os.path.lexists(os.path.join(root, STATE)) and not args.force:
        return refuse("%s exists already. Resume with: gate.py status. Start over only when the user asks for "
                      "it: gate.py init --mode %s --force (forgets every approval)." % (STATE, args.mode))
    os.makedirs(os.path.join(root, "forge-work"), exist_ok=True)
    write_whole(root, ".gitignore", "# forge notes, reports and screenshots: git ignores this whole folder, "
                                    "from the start\n*\n")
    state = {"version": VERSION, "mode": args.mode, "phases": {}, "started": now()}
    state.update({"about": args.about.strip()} if shows(args.about or "") else {})  # for a later session, too
    write_whole(root, "state.json", state)
    print("Started forge in %s mode in %s.\nPhases: %s.\n%s\n%s"
          % (args.mode, root, ", ".join(MODES[args.mode]), next_step(state), STEPS["init"]))
    return 0


def cmd_status(root, args):
    state, rows = load_state(root), []
    for phase in MODES[state["mode"]]:
        entry = state["phases"].get(phase, {})
        status = entry.get("status") or ("next" if phase == still_open(state)[0] else "waiting")
        rows.append(dict(entry, phase=phase, status=status, skill=SKILL[phase], optional=skippable(state, phase)))
    if args.json:
        print(json.dumps({"mode": state["mode"], "about": state.get("about"), "started": state["started"],
                          "phases": rows, "next_step": next_step(state)}, indent=2))
        return 0
    print("forge, %s mode, started %s" % (state["mode"], state["started"]))
    print("About: %s\n" % quote(state["about"]) if "about" in state else "")
    for row in rows:
        detail = "/" + row["skill"] + ("  (may be skipped%s)" % ONLY.get(row["phase"], "") if row["optional"] else "")
        if row["status"] in ("done", "skipped"):  # quote() shows line breaks and hidden characters as escapes
            label = "approved" if row["status"] == "done" else "reason"
            detail = "%s  %s: %s" % (row["at"], label, quote(row[label]))
        print("%-8s %-8s %s" % (row["status"], row["phase"], detail))
    print("\n" + next_step(state))
    return 0


def cmd_check(root, args):
    """The exit checks: of the state's mode when there is one (a phase of another mode: exit 2), else of the files."""
    state = load_state(root, args.phase) if os.path.lexists(os.path.join(root, STATE)) else None
    return exit_checks(root, args.phase, state, args.json, state and state["phases"].get(args.phase, {}).get("at"))


def cmd_mark(root, args):
    """done and skip: record a phase, after every check the gate asks for."""
    state, phase, skipping = load_state(root, args.phase), args.phase, args.command == "skip"
    auto = not skipping and args.auto is not None
    if auto and phase in ASKS:
        return refuse("%s always needs the user's own go for it: --approved '<their exact words>'." % phase)
    words = (args.reason if skipping else args.auto if auto else args.approved).strip()
    if skipping and not skippable(state, phase):
        return refuse("secure can never be skipped: nothing ships without Verdict: PASS." if phase == "secure" else
                      "%s cannot be skipped in %s mode." % (phase, state["mode"]) if phase in KEPT.get(state["mode"], [])
                      else "%s cannot be skipped. Only %s may be." % (phase, ", ".join(OPTIONAL)))
    got = subprocess.run([sys.executable, os.path.join(HERE, "level.py"), "get", "look"], cwd=root, timeout=120,
                         input=b"", capture_output=True) if skipping and phase in ONLY else None
    if got and (got.returncode, got.stdout[:2] if got.returncode == 0 else got.stderr) not in ((0, b"1 "), (1, b"")):
        said = " ".join((got.stderr or got.stdout).decode("utf-8", "replace").split())  # "4 Showpiece", or why not
        return refuse(STEPS["held"].format(said[:1]) if got.returncode == 0 else STEPS["unread"].format(said[:400]))
    if not shows(words) or PLACEHOLDER.match(words):
        return refuse("--reason needs the user's reason for skipping it." if skipping else "--approved and --auto "
                      "need the user's own words, as they typed them in this chat. No go yet: wait for it.")
    if still_open(state, phase):
        return refuse("%s comes after %s: not done or skipped yet. See gate.py status." % (phase, ", ".join(still_open(state, phase))))
    if not skipping and exit_checks(root, phase, state):
        return refuse("%s stays open until every check passes." % phase)
    entry = {"status": "skipped", "reason": words} if skipping else {"status": "done", "approved": auto * AUTO + words}
    state["phases"][phase] = dict(entry, at=now())
    state["auto"] = auto if not skipping and phase not in ASKS else state.get("auto", False)
    write_whole(root, "state.json", state)
    print("Recorded: %s %s. %s: %s\n%s" % (phase, entry["status"], "Reason" if skipping else "The user said",
                                           quote(words), next_step(state)))
    return 0


def main(argv=None):
    """Run one gate command. Returns the exit code: 0, 1 or 2 (see the top)."""
    for stream in (sys.stdout, sys.stderr):  # what the console cannot show comes out as \u escapes, not a crash
        getattr(stream, "reconfigure", lambda **_: None)(errors="backslashreplace")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", metavar="COMMAND", required=True)
    init = commands.add_parser("init", help="start forge-work/state.json for a mode")
    init.add_argument("--mode", required=True, choices=list(MODES))
    init.add_argument("--about", metavar="TEXT", help="what the user asked for, in their words: idea, URL or repo")
    init.add_argument("--force", action="store_true", help="replace an existing state: every approval is forgotten")
    status = commands.add_parser("status", help="show every phase and the next step")
    check = commands.add_parser("check", help="run the exit checks of a phase")
    done = commands.add_parser("done", help="mark a phase done after the user's go (runs its checks first)")
    words = done.add_mutually_exclusive_group(required=True)
    words.add_argument("--approved", metavar="TEXT", help="the user's exact words of go")
    words.add_argument("--auto", metavar="TEXT", help="auto mode: the user's exact words that asked for it")
    skip = commands.add_parser("skip", help="skip an optional phase: %s" % ", ".join(OPTIONAL))
    skip.add_argument("--reason", required=True, metavar="TEXT", help="the user's reason")
    for command in (check, done, skip):
        command.add_argument("phase", choices=PHASES)
    for command in (status, check):
        command.add_argument("--json", action="store_true", help="print machine-readable JSON")
    args = parser.parse_args(argv)
    run = {"init": cmd_init, "status": cmd_status, "check": cmd_check, "done": cmd_mark, "skip": cmd_mark}
    try:
        return run[args.command](os.getcwd(), args)
    except (StateError, OSError, UnicodeError) as error:  # OSError: state.json could not be written, for one
        print("error: %s" % error, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
