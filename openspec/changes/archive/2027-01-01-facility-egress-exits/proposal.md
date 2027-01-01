**Owner:** Claude A (backing up main-worker, Claude B). **Reviewer:** Antigravity or ChatGPT B. **Lane:** 2. **Safety second review:** Claude B.

## Why

The pack judges a proposed layout for items past their rooms, conflicts and door paths. It does not yet check that the ways out stay clear. This is the fifth of the six pieces of v0.1.0 (card D-001, answer A; phase `v0`, `facility-egress-exits`): the egress lane as legs, and the exit-opening and doorway gates.

It is in a critical area (`python/`): it needs the approval and the safety second review, and carries no `Kind`. No card: no number or rule is chosen or changed.

## What Changes

- `python/facility_pack/check_layout.py`: the egress lane, leg by leg; the room-exit check; the doorway gate; and `_parent`, which the lane calls. The definitions are copied from camdi-lab at `cc6bdb1` with their names unchanged, and return findings as data. The module also imports `register` and `zones`.
- The layout reader refuses two more inputs that would leave a way out unchecked: a passage room that is also the lane room, and an opening from a room to itself (design D5).
- Tests on made-up rooms, with the probes of findings F2 (a blocked exit door, and the passage leg) and F12 (a wall-mounted item narrowing the lane).
- The README sections owed from the last piece and this one, if the open change #7, which holds `README.md`, has merged by close.

**What does not change:** any rule, criterion or tolerance, or anything the gates already in the pack return. Apart from the two refusals, each with a new message, results and messages are camdi-lab's. No command goes under `bin/`.

**Read before relying on a clean result:** the gates as camdi-lab has them pass several unsafe layouts. Probes on made-up rooms reproduced them (design D4). The specs state each limit; closing them needs new rules, which this move does not choose.

## Size

508 non-blank, non-comment source lines, docstrings included, counted at `cc6bdb1` (D-001 had 503 at an earlier commit). Tests are written new; D-001 estimated about 640 lines, unchecked. One piece, as D-001 A sized it; no split.

## Capabilities

### New Capabilities

- `egress-exits`: the egress lane, the room-exit check and the doorway gate on a phase state.

### Modified Capabilities

- `layout-phases`: the layout reader refuses two more inputs (design D5).

## Impact

- Edited: `python/facility_pack/check_layout.py`, which grows from the three gates to six, and the guards of `python/facility_pack/layout.py`.
- New: tests and a made-up fixture for them under `tests/`.
- camdi-lab is not touched; it pins the pack later (`pin-facility`).
- No card number is taken.
