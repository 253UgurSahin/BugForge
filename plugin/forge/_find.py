"""The file that counts as a level's evidence, for level.py (next to this script).

Not a script: no command line. Standard library only.
"""

import fnmatch
import os


def find(folder, parts, since=None, shown=""):
    """The first file below FOLDER that the pattern PARTS fits (** is any folders, also none, never a .hidden one),
    holding something and, in forge-work/, not older than SINCE: its path, or None. No link, node_modules, 30+ deep."""
    found = find(folder, parts[1:], since, shown) if parts[0] == "**" and len(parts) > 1 else None  # ** as none
    for name in [] if found or not os.path.isdir(folder) else sorted(os.listdir(folder)):
        path = os.path.join(folder, name)
        if os.path.islink(path) or name == "node_modules" or not fnmatch.fnmatch(name, parts[0].replace("**", "[!.]*")):
            continue
        if os.path.isdir(path) and (parts[0] == "**" or len(parts) > 1) and shown.count("/") < 30:
            found = find(path, parts if parts[0] == "**" else parts[1:], since, shown + name + "/")
        elif len(parts) == 1 and os.path.isfile(path) and os.path.getsize(path):  # a run's record: of this run
            found = shown + name if shown[:11] != "forge-work/" or os.path.getmtime(path) >= (since or 0) else None
        if found:
            break
    return found
