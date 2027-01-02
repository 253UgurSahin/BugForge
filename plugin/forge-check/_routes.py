"""Which Laravel controller methods the routes files put behind a permission check, for flowcheck.py.

A controller that never names a permission can still be guarded: Route::middleware('permission:orders.manage')
around its routes. Only a check of who may do this counts, not a login (auth), and only when every route to the
method has it. Reads the *.php files in folders named routes/; runs nothing. Where it cannot follow a route
(a file loaded by name, an action built at run time) it counts nothing, so the finding stays as it was.
Not a script: no command line. Standard library only.
"""

import os
import re

PERMIT = re.compile(r"""['"](?:can|permission|role|role_or_permission|ability|abilities):[^'"]*['"]"""
                    r"""|['"](?:is[_.-]?)?(?:super[_-]?)?admin['"]"""
                    r"""|\b(?:Role|Permission|RoleOrPermission)Middleware\b|\bEnsure\w*(?:Admin|Role|Permission)\w*""")
# where a permission can stand: a middleware list or ->can(); a URI or a route name saying 'admin' is no check
MIDDLEWARE = re.compile(r"""(?:\bmiddleware\s*\(|\bcan\s*\(|['"]middleware['"]\s*=>)""")
COMMENTS = re.compile(r"""('(?:\\.|[^'\\])*'|"(?:\\.|[^"\\])*")|//[^\n]*|\#(?!\[)[^\n]*|/\*.*?\*/""", re.S)
STRINGS = re.compile(r"""'(?:\\.|[^'\\])*'|"(?:\\.|[^"\\])*\"""", re.S)
NAME = r"([\\\w]+)::class"
PATH = r"""['"][^'"]*['"]"""
ARRAY = re.compile(r"\[\s*%s\s*,\s*['\"](\w+)['\"]\s*\]" % NAME)
VERB = r"(?:Route::|->)(?:get|post|put|patch|delete|any|options|match\(\s*\[[^\]]*\]\s*,|view)"
INVOKED = re.compile(r"%s\(?\s*%s\s*,\s*%s" % (VERB, PATH, NAME))
BY_NAME = re.compile(r"%s\(?\s*%s\s*,\s*['\"](\w+)['\"]" % (VERB, PATH))
AT = re.compile(r"""['"]([\\\w]+)@(\w+)['"]""")
RESOURCE = re.compile(r"(?:Route::|->)(apiResource|resource)\(\s*%s\s*,\s*%s" % (PATH, NAME))
ACTIONS = ("index", "create", "store", "show", "edit", "update", "destroy")
LOW = {"severity": "low", "title": "Only a permission on the route ({0}) guards this record",
       "why": "everyone with that permission reaches every record, also one of another team or person",
       "fix": "check that this is meant; if not, load the record through its owner or add a policy check"}


def blank(text):
    """TEXT with the inside of every string blanked, same length: brackets in strings do not count."""
    return STRINGS.sub(lambda found: found.group(0)[0] + "_" * (len(found.group(0)) - 2) + found.group(0)[-1], text)


def closing(mask, start):
    """The index of the bracket that closes the one at START, or the end of MASK."""
    depth = 0
    for index in range(start, len(mask)):
        depth += (mask[index] in "([{") - (mask[index] in ")]}")
        if depth == 0:
            return index
    return len(mask)


def permission(head):
    """The permission check HEAD (a route or a group) asks for, or None."""
    mask = blank(head)
    for found in MIDDLEWARE.finditer(head):
        call, start = found.group(0).rstrip(), found.end()
        if call.endswith("=>"):
            start += len(head[start:]) - len(head[start:].lstrip())
            end = closing(mask, start) if mask[start:start + 1] == "[" else head.find(",", start)
        else:
            start -= 1
            end = closing(mask, start)
        inside = head[start:len(head) if end < 0 else end + 1]
        if call.startswith("can"):
            return "can:" + (re.findall(r"""['"]([^'"]*)['"]""", inside) or ["..."])[0]
        permit = PERMIT.search(inside)
        if permit:
            return permit.group(0).strip("'\"")
    return None


def statements(text):
    """The statements of TEXT: split at each ; that is inside no bracket."""
    mask, start, depth = blank(text), 0, 0
    for index, char in enumerate(mask):
        depth += (char in "([{") - (char in ")]}")
        if char == ";" and depth <= 0:
            yield text[start:index]
            start, depth = index + 1, 0
    yield text[start:]


def names(text):
    """The `use` lines of a PHP file: {short name: full name}."""
    found = {}
    for full, short in re.findall(r"(?m)^\s*use\s+([\\\w]+)(?:\s+as\s+(\w+))?\s*;", text):
        found[short or full.rsplit("\\", 1)[-1]] = full.lstrip("\\")
    for prefix, group in re.findall(r"(?m)^\s*use\s+([\\\w]+)\\\{([^}]*)\}\s*;", text):
        for item in filter(None, (part.split() for part in group.split(","))):
            found[item[-1].rsplit("\\", 1)[-1]] = prefix.lstrip("\\") + "\\" + item[0]
    return found


def full(name, known):
    head, _, rest = name.partition("\\")
    return name[1:] if name.startswith("\\") else known[head] + ("\\" + rest if rest else "") \
        if head in known else name


def actions(statement, controller, known):
    """(class, method) for each route one statement defines."""
    for name, method in ARRAY.findall(statement) + AT.findall(statement):
        yield full(name, known), method
    for name in INVOKED.findall(statement):
        yield full(name, known), "__invoke"
    for method in BY_NAME.findall(statement) if controller else ():
        yield controller, method
    for kind, name in RESOURCE.findall(statement):
        listed = {key: re.findall(r"\w+", items) for key, items in
                  re.findall(r"->(only|except)\(([^)]*)\)", statement)}
        for method in ACTIONS:
            if ((kind == "apiResource" and method in ("create", "edit")) or method in listed.get("except", ())
                    or method not in listed.get("only", ACTIONS)):
                continue
            yield full(name, known), method


def walk(text, known, table, guard=None, controller=None):
    """Add each route of TEXT to TABLE: {(class, method): [the permission on it, or None]}. GUARD and
    CONTROLLER come from the groups around it."""
    for statement in statements(text):
        mask = blank(statement)
        brace = mask.find("{")
        head = statement if brace < 0 else statement[:brace]
        inner = guard or permission(head)
        if "withoutMiddleware" in statement:
            inner = None
        if brace >= 0:  # a group, or a block such as if (...) { ... }
            end = closing(mask, brace)
            named = re.search(r"controller\(\s*%s" % NAME, head)
            walk(statement[brace + 1:end], known, table, inner,
                 full(named.group(1), known) if named else controller)
            walk(statement[end + 1:], known, table, guard, controller)
        elif "Route::" in statement:
            for action in actions(statement, controller, known):
                table.setdefault(action, []).append(inner)


def routes(root):
    """The table of every routes file below ROOT."""
    table = {}
    for folder, folders, files in os.walk(root):
        folders[:] = [name for name in folders if name not in ("vendor", "node_modules", "storage", ".git",
                                                              "forge-work", "tests")]
        if "routes" not in os.path.relpath(folder, root).split(os.sep):
            continue
        for name in sorted(files):
            if name.endswith(".php") and not os.path.islink(os.path.join(folder, name)):
                with open(os.path.join(folder, name), encoding="utf-8", errors="replace") as handle:
                    text = COMMENTS.sub(lambda found: found.group(1) or " ", handle.read(1_000_000))
                walk(text.replace("<?php", ""), names(text), table)
    return table


def method_at(text, line):
    """(class, method) around LINE (from 1) of a controller file, or None."""
    lines = text.split("\n")[:line]
    space = re.search(r"(?m)^\s*namespace\s+([\\\w]+)\s*;", text)
    held = re.findall(r"(?m)^\s*(?:(?:final|abstract|readonly)\s+)*class\s+(\w+)", "\n".join(lines))
    methods = re.findall(r"\bfunction\s+(\w+)\s*\(", "\n".join(lines))
    if not held or not methods:
        return None
    return (space.group(1) + "\\" if space else "") + held[-1], methods[-1]


def guarded(root, findings, rule="flow-no-access-check"):
    """FINDINGS, with RULE turned low for a PHP method whose every route asks for a permission."""
    if not os.path.isdir(root):
        return findings
    table, result = None, []
    for item in findings:
        if item["rule"] == rule and item["file"].endswith(".php"):
            table = routes(root) if table is None else table
            with open(os.path.join(root, item["file"]), encoding="utf-8", errors="replace") as handle:
                guards = table.get(method_at(handle.read(1_000_000), item["line"]), [None])
            if all(guards):
                item = dict(item, **dict(LOW, title=LOW["title"].format(guards[0])))
        result.append(item)
    return result
