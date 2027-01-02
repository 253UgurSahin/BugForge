"""Can a Python query be proved to hold only fixed text? Used by codecheck.py to drop a false alarm.

sql + " order by a.start" is no injection when `sql` only ever got literals. Python's own parser traces every
name in the query, inside its function or the module: literals, "?" or "%s" placeholder lists and int() of
anything count as fixed. Anything else, a parameter, a loop variable or an import, keeps the finding."""
import ast
import functools

QUERY_CALLS = ("execute", "executemany", "executescript", "raw", "extra")
SCOPES = (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)
GROWS = ("append", "extend", "insert")  # parts.append(x) gives `parts` the value x


@functools.lru_cache(maxsize=1)  # one file is asked about once per finding
def parse(text):
    """(tree, {child: parent}), or None for code this Python cannot read: then nothing is proved."""
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return None
    return tree, {child: node for node in ast.walk(tree) for child in ast.iter_child_nodes(node)}


def grown(node):
    """(name, value) when `node` changes a list or dict in place, else None. value None: not traceable."""
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in GROWS:
        if isinstance(node.func.value, ast.Name) and node.args:
            return node.func.value.id, node.args[-1]
    if isinstance(node, ast.Subscript) and not isinstance(node.ctx, ast.Load) and isinstance(node.value, ast.Name):
        return node.value.id, None


def bound(scope):
    """{name: [the expressions it gets]} for one function or module. None in the list: bound in a way
    that cannot be traced (a parameter, a loop, an import, global, unpacking)."""
    names, todo = {}, list(ast.iter_child_nodes(scope))
    while todo:
        node = todo.pop()
        if isinstance(node, SCOPES + (ast.ClassDef,)):
            names.setdefault(getattr(node, "name", ""), []).append(None)
            for inner in ast.walk(node):  # it can change our names from inside
                changed = grown(inner)
                if changed:
                    names.setdefault(changed[0], []).append(None)
                elif isinstance(inner, (ast.Global, ast.Nonlocal)):
                    for name in inner.names:
                        names.setdefault(name, []).append(None)
            continue
        changed = grown(node)
        if changed:
            names.setdefault(changed[0], []).append(changed[1])
        todo += ast.iter_child_nodes(node)
        targets = node.targets if isinstance(node, ast.Assign) else [getattr(node, "target", None)]
        if isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
            simple = [target for target in targets if isinstance(target, ast.Name)]
            adds = not isinstance(node, ast.AugAssign) or isinstance(node.op, ast.Add)
            for target in simple:
                names.setdefault(target.id, []).append(node.value if adds else None)
                todo = [other for other in todo if other is not target]  # counted here, not again below
        elif isinstance(node, ast.Name) and not isinstance(node.ctx, ast.Load):
            names.setdefault(node.id, []).append(None)
        elif isinstance(node, (ast.Global, ast.Nonlocal, ast.alias)):
            for name in getattr(node, "names", None) or [node.asname or node.name.split(".")[0]]:
                names.setdefault(name, []).append(None)
    if isinstance(scope, SCOPES):
        for argument in ast.walk(scope.args):
            if isinstance(argument, ast.arg):
                names.setdefault(argument.arg, []).append(None)
    return names


def fixed(node, scopes, seen):
    """Does `node` hold only text that is written in the code?"""
    def all_fixed(*parts):
        return all(fixed(part, scopes, seen) for part in parts)

    if isinstance(node, ast.Constant):
        return True
    if isinstance(node, ast.Name):
        for depth, scope in enumerate(scopes):  # the nearest function that binds it, then the module
            names = bound(scope)
            if node.id in names:
                if (node.id, scope) in seen:  # sql = sql + " x": the other values decide
                    return True
                seen.add((node.id, scope))
                return all(value is not None and fixed(value, scopes[depth:], seen) for value in names[node.id])
        return False
    if isinstance(node, ast.JoinedStr):
        return all_fixed(*[part.value for part in node.values if isinstance(part, ast.FormattedValue)])
    if isinstance(node, ast.BinOp):
        return all_fixed(node.left, node.right)
    if isinstance(node, ast.IfExp):
        return all_fixed(node.body, node.orelse)
    if isinstance(node, (ast.Tuple, ast.List)):
        return all_fixed(*node.elts)
    if isinstance(node, (ast.ListComp, ast.GeneratorExp)):  # "?" for _ in ids
        return isinstance(node.elt, ast.Constant)
    if isinstance(node, ast.Call):
        if isinstance(node.func, ast.Name):
            return node.func.id in ("int", "len")
        if isinstance(node.func, ast.Attribute) and node.func.attr in ("join", "format"):
            return all_fixed(node.func.value, *node.args, *[word.value for word in node.keywords])
    return False


def queries(tree, line):
    """The query texts on `line`: the first argument of a query call there, and built strings starting there."""
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in QUERY_CALLS:
            if node.func.end_lineno == line and node.args:
                yield node.args[0]
        elif isinstance(node, (ast.JoinedStr, ast.BinOp)) and node.lineno == line:
            yield node
        elif (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
              and node.func.attr == "format" and node.lineno == line):
            yield node


def fixed_query(text, line):
    """True only when every query text on `line` (counted from 1) is proved fixed."""
    parsed = parse(text)
    if not parsed:
        return False
    tree, parents = parsed
    found = []
    for node in queries(tree, line):
        scopes, parent = [], node
        while parent in parents:
            parent = parents[parent]
            if isinstance(parent, SCOPES):
                scopes.append(parent)
        try:
            found.append(fixed(node, scopes + [tree], set()))
        except RecursionError:
            return False
    return bool(found) and all(found)
