# 0007. Claude chooses the depth, and 3D is only built on the user's ask

Status: accepted (2027-01-01, the owner's request)

## Context
Every run asked the user to pick levels. Picking a high level for quality produced decorative 3D and motion, and
the gate asked for a minimum number of moving places, which rewarded more movement rather than better design.

## Decision
When the user names no level, Claude picks one from the app and records its reason (`level.py set --why`), never
above look 2, header 2 or dashboard 3. The motion counts the gate asks for are lowered to a proof that motion is
wired in. Design quality has its own floor and references, the same at every level.

## Consequences
No level questions. A user who wants depth, 3D or a scroll journey says so.
