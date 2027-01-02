"""Shared by craftcheck.py: what does not count as a code smell.

Not a script: no command line. Standard library only.
"""

import re

# Laravel's config files and migrations repeat by design: a shared helper there would make them worse.
FRAMEWORK_COPIES = re.compile(r"(^|/)config/[^/]+\.php$|(^|/)migrations/")


def markup_lines(text):
    """The line numbers inside `return ( <...> )` and `=> ( <...> )`: markup is not a long function."""
    found = set()
    for start in re.finditer(r"(?:\breturn|=>)\s*\((?=\s*<)", text):
        depth = 1
        for at in range(start.end(), len(text)):
            depth += (text[at] == "(") - (text[at] == ")")
            if not depth:
                found.update(range(text.count("\n", 0, start.end()) + 2, text.count("\n", 0, at) + 1))
                break
    return found
