# 0008. A layered code map: facts by script, sentences by Claude

Status: accepted (2027-01-01, the owner's request)

## Context
People and AI both had to read the code to find their way. Research on context files for coding agents found
that long generated overviews add cost without helping agents find files, and that stale claims mislead.

## Decision
`/forge-map` writes a short index with "where to change what", one file per area opened only when needed, and the
infrastructure. `codemap.py` owns the facts and marks a hand-written line `(check)` when its file changed.

Since 2027-01-02 the map lives in `forge-work/map/`, out of git, and no `CLAUDE.md` line is added unless asked:
the owner wants as little as possible added to a project.

## Consequences
The index stays short, and the map says where it can no longer be trusted. Someone has to update those lines.

Measured on 2027-01-01 (this repo, 8 questions, each twice): with the map an AI answered as well but opened more
files (12 and 17 against 7 and 8). So the map is not sold as saving an AI reading: search by name comes first,
the map is for not knowing where to start, and for people. Not measured: large or badly named code, and people.
