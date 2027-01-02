"""Can a raw PHP query be proved to hold only fixed text? Used by codecheck.py to lower a false alarm.

Every variable in the SQL text has to trace back, inside its own function, to literals, "?" placeholder
lists, class constants or an allow-list. Anything that cannot be traced counts as NOT fixed, so a real
injection keeps its severity."""
import re

CALL = re.compile(r"(?:DB::raw|\b(?:select|from|where|orWhere|having|orHaving|orderBy|groupBy)Raw)\s*\(")
NAMED_FUNCTION = re.compile(r"\bfunction\s+&?\s*\w+\s*\(")
ANY_PARAMETERS = re.compile(r"\b(?:function\b\s*&?\s*\w*|fn)\s*\(")
LITERAL = re.compile(r"'(?:[^'\\]|\\.)*'|\"(?:[^\"\\$]|\\.)*\"|-?\d+(?:\.\d+)?|null|true|false", re.I | re.S)
INTERPOLATED = re.compile(r"\"(?:[^\"\\]|\\.)*\"", re.S)
VARIABLE = re.compile(r"\$(\w+)")
CONSTANT = re.compile(r"\\?(?:[A-Za-z_]\w*\\)*[A-Za-z_]\w*::[A-Z_][A-Z0-9_]*")
TABLE_NAME = re.compile(r"(?:\$\w+|\(\s*new\s+[\w\\]+(?:\(\s*\))?\s*\))->"
                        r"(?:getTable\(\s*\)|getQualifiedKeyName\(\s*\)|qualifyColumn\(\s*'[\w.]+'\s*\))")
PLACEHOLDER_MAP = re.compile(r"->map\(\s*(?:static\s+)?(?:fn|function)\s*\([^)]*\)\s*=>\s*'[^'$]*'\s*\)"
                             r"\s*->(?:implode|join)\(\s*'[^']*'\s*\)\s*$")
OPENERS, CLOSERS = "([{", ")]}"


def walk(text, start=0):
    """Yield (position, character, depth) for every character outside quotes."""
    depth, quote, skip = 0, "", False
    for position in range(start, len(text)):
        char = text[position]
        if quote:
            if skip:
                skip = False
            elif char == "\\":
                skip = True
            elif char == quote:
                quote = ""
            continue
        if char in "'\"":
            quote = char
        depth -= char in CLOSERS
        yield position, char, depth
        depth += char in OPENERS


def until(text, start, stops):
    """The expression from `start` up to the first of `stops` or a closing bracket at this level."""
    for position, char, depth in walk(text, start):
        if depth < 0 or (depth == 0 and char in stops):
            return text[start:position]
    return None


def split(expr, is_separator):
    """Split at the top level wherever is_separator(expr, position) gives a separator's length."""
    parts, last = [], 0
    for position, _, depth in walk(expr):
        width = is_separator(expr, position) if depth == 0 and position >= last else 0
        if width:
            parts.append(expr[last:position])
            last = position + width
    return [part.strip() for part in parts + [expr[last:]]]


def dot(expr, i):
    """The concatenation dot, not the one in 1.5, ... or .=."""
    near = expr[max(i - 1, 0):i + 2]
    return int(expr[i] == "." and not re.match(r"\d\.\d|\.\.", near) and expr[i + 1:i + 2] not in (".", "="))


def arguments(call):
    """The arguments of "name(a, b)"."""
    inside = call[call.index("(") + 1:call.rindex(")")]
    return split(inside, lambda e, i: int(e[i] == ","))


def without_comments(text):
    """PHP with its comments blanked; line breaks stay."""
    out, end = list(text), 0
    for position, char, _ in walk(text):
        if position < end:
            continue
        if char == "#" and text[position + 1:position + 2] != "[" or text[position:position + 2] == "//":
            end = text.find("\n", position)
        elif text[position:position + 2] == "/*":
            end = text.find("*/", position + 2) + 2
        else:
            continue
        end = end if end > position else len(text)
        out[position:end] = [c if c == "\n" else " " for c in text[position:end]]
    return "".join(out)


class Scope:
    """One PHP function (or the top of a script): what is its variable $name made of?"""

    def __init__(self, text):
        self.text, self.seen = text, set()
        self.code = {position for position, _, _ in walk(text)}  # outside "...": "$column = ?" assigns nothing
        self.unsure = bool(re.search(r"<<<|\?>|\$\$|\b(?:extract|parse_str)\s*\(", text))  # or HTML mixed in

    def parameter(self, name):
        """True when $name comes in as an argument of this function or a closure in it."""
        for found in ANY_PARAMETERS.finditer(self.text):
            listed = until(self.text, found.end(), ")")
            if listed is None or re.search(r"\$%s\b" % name, listed):
                return True
        return False

    def variable(self, name):
        """True when every value $name can get is fixed, and it gets at least one."""
        if name in self.seen:
            return True  # $sql = $sql . ' AND x': the other assignments decide
        v = r"\$%s\b" % name
        outside = (r"&\s*%s|\b(?:global|static)\s[^;]*%s|%s\s*(?:\?\?|[-+*/|&^%%])=|%s\s*\[[^\]]*\]\s*\.?=(?!=)"
                   r"|(?:\[|\blist\s*\()[^\[\]()=;]*%s[^\[\]()=;]*[\])]\s*=(?!=|>)"
                   r"|\b(?:preg_match(?:_all)?|sscanf)\s*\([^;]*,\s*%s") % ((v,) * 6)
        if self.unsure or self.parameter(name) or re.search(outside, self.text):
            return False
        self.seen.add(name)
        sources = [until(self.text, found.end(), ";") for found in
                   re.finditer(v + r"\s*\.?=(?![=>])", self.text) if found.start() in self.code]
        for loop in re.finditer(r"\bforeach\s*\(", self.text):
            head = until(self.text, loop.end(), ")") or ""
            both = re.split(r"\sas\s", head, maxsplit=1)
            if len(both) == 2 and re.search(v, both[1]):
                sources.append(both[0])
        good = bool(sources) and all(source is not None and self.fixed(source) for source in sources)
        self.seen.discard(name)
        return good

    def string(self, text):
        """A "..." string: every $ in it must be a plain variable (or a table name) that is fixed."""
        for block in re.findall(r"\{\$[^{}]*\}|\$\{[^{}]*\}", text):
            inner = block[1:-1] if block.startswith("{") else block
            if not (TABLE_NAME.fullmatch(inner) or re.fullmatch(r"\$\w+", inner) and self.variable(inner[1:])):
                return False
        rest = re.sub(r"\\.|\{\$[^{}]*\}|\$\{[^{}]*\}", " ", text)
        if re.search(r"\$\w+(?:->|\[)", rest):
            return False
        return all(self.variable(name) for name in VARIABLE.findall(rest))

    def choice(self, expr):
        """A ternary or ??; None when expr is neither."""
        either = split(expr, lambda e, i: 2 if e.startswith("??", i) else 0)
        if len(either) > 1:
            return all(self.fixed(part) for part in either)
        asked = split(expr, lambda e, i: int(e[i] == "?" and e[i + 1:i + 2] not in ("-", ":", "?")
                                             and e[i - 1:i] != "?"))
        if len(asked) != 2:
            return None
        picks = split(asked[1], lambda e, i: int(e[i] == ":" and e[i + 1:i + 2] != ":" and e[i - 1:i] != ":"))
        if len(picks) != 2:
            return False
        listed = re.fullmatch(r"in_array\s*\(.*\)", asked[0], re.S)
        if listed:  # in_array($x, ['a', 'b'], true) ? $x : 'a' is an allow-list
            given = arguments(asked[0])
            if len(given) > 1 and given[0] == picks[0] and self.fixed(given[1]):
                return self.fixed(picks[1])
        return self.fixed(picks[0]) and self.fixed(picks[1])

    def fixed(self, expr):
        """True when the PHP expression can only be text written in the code."""
        expr = expr.strip()
        if LITERAL.fullmatch(expr) or CONSTANT.fullmatch(expr) or TABLE_NAME.fullmatch(expr):
            return True
        if re.match(r"(?:throw\b|abort\s*\()", expr):
            return True  # never becomes part of the query
        choice = self.choice(expr)
        if choice is not None:
            return choice
        parts = split(expr, dot)
        if len(parts) > 1:
            return all(self.fixed(part) for part in parts)
        if INTERPOLATED.fullmatch(expr):
            return self.string(expr)
        if re.fullmatch(r"\$\w+", expr):
            return self.variable(expr[1:])
        looked_up = re.fullmatch(r"\$(\w+)\s*\[.*\]", expr, re.S)
        if looked_up:  # $columns[$sort]: any key, but only values written in the code
            return self.variable(looked_up.group(1))
        return self.built(expr)

    def built(self, expr):
        """Arrays, match, "?" lists and the usual ways to glue fixed text."""
        if expr.startswith("(") and expr.endswith(")"):
            return self.fixed(expr[1:-1])
        if expr.startswith("[") and expr.endswith("]"):
            items = split(expr[1:-1], lambda e, i: int(e[i] == ",") or (2 if e.startswith("=>", i) else 0))
            return all(self.fixed(item) for item in items if item)
        if re.match(r"match\s*\(", expr) and expr.endswith("}"):
            arms = split(expr[expr.index("{") + 1:-1], lambda e, i: int(e[i] == ","))
            values = [split(arm, lambda e, i: 2 if e.startswith("=>", i) else 0) for arm in arms if arm]
            return bool(values) and all(len(pair) == 2 and self.fixed(pair[1]) for pair in values)
        if PLACEHOLDER_MAP.search(expr):
            return True
        called = re.fullmatch(r"(\w+)\s*\(.*\)", expr, re.S)
        given = arguments(expr) if called else []
        name = called.group(1) if called else ""
        if name == "array_fill" and len(given) == 3:
            return self.fixed(given[2])
        if name == "array_map" and len(given) == 2:
            return bool(re.match(r"(?:static\s+)?fn\s*\([^)]*\)\s*=>\s*'[^'$]*'$", given[0]))
        if name in ("implode", "join") and len(given) == 2:
            return self.fixed(given[0]) and self.fixed(given[1])
        if name in ("str_repeat", "rtrim", "trim", "substr", "strtoupper", "strtolower") and given:
            return self.fixed(given[0])
        return False


def fixed_only(lines, index):
    """True when every raw query that starts on line `index` holds only fixed text."""
    starts = [i for i in range(index, -1, -1) if NAMED_FUNCTION.search(lines[i])]
    first = starts[0] if starts else 0
    after = next((i for i in range(index + 1, len(lines)) if NAMED_FUNCTION.search(lines[i])), len(lines))
    scope = Scope(without_comments("\n".join(lines[first:after])))
    here = without_comments("\n".join(lines[index:index + 20]))
    calls = [found for found in CALL.finditer(here) if found.start() < len(lines[index])]
    for found in calls:
        argument = until(here, found.end(), ",")
        if argument is None or not scope.fixed(argument):
            return False
    return bool(calls)
