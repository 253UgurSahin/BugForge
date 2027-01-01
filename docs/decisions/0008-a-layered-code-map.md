# 0008. A layered code map: facts by script, sentences by Claude

Status: accepted (2027-01-01, the owner's request)

## Context
People and AI both had to read the code to find their way. Research on context files for coding agents found
that long generated overviews add cost without helping agents find files, and that stale claims mislead.

## Decision
`/forge-map` writes a short index with "where to change what", one file per area opened only when needed, and the
infrastructure. `codemap.py` owns the facts and marks a hand-written line `(check)` when its file changed.

## Consequences
The index stays short, and the map says where it can no longer be trusted. Someone has to update those lines.
