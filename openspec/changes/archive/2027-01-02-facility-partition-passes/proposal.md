**Owner:** Claude B. **Reviewer:** Antigravity or ChatGPT B. **Lane:** 2. **Safety second review:** Claude A.

# Proposal

Card: D-002 (answered A, 2027-01-01). This change closes its group 2 before v0.1.0 is tagged, and writes the README's list of what v0.1.0 does not catch.

## Why

A partition splits its room across the room's whole width, but its wall is only the body between its two ends, and two things go unreported because of it (reproduced on made-up rooms at `a5a1c34`):

- A partition ending short of a side wall, by 1 ft or by 0.005 ft, does not list the door its line crosses as cut. Short by 0.005 ft, that is the one failure of the phase a full wall has and the short wall loses. Short by 1 ft, the doorway gate also does not count the wall as standing in the door, which is right: its body leaves free depth there.
- A partition across a room that is not convex can give a half that is in separate pieces under one room id. It is accepted and nothing reports it, and a door path can be judged on the wrong piece (card D-002).

## What Changes

- A partition lists as cut the openings of its room that a wall run on to the room's walls would list, so a door on a side wall that its centre line crosses is listed wherever the wall ends. It fails the phase as a door cut by a full wall does today. No file is refused for a wall being short.
- **BREAKING:** `read_layout` refuses a partition whose centre line runs through its room in more than one piece, or beyond either face of which the room's floor is in more than one piece. A partial wall that is intended is refused too where it does this, and the message says so.
- An opening cut is classed `fail` whatever the partition's or the door's id: one spelled like an undecided item's key no longer makes it `wait`. A conflict of an item or a fixed item with a partition is no longer reported as an opening cut because a door has the same id.
- The README lists the known limits of v0.1.0: groups 3 and 4 of card D-002, and the limits the card says every option leaves.

No new figure, caller argument or finding kind. No rule of group 3 or 4 changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `layout-phases`: a door the centre line crosses is cut wherever the wall ends; a partition that leaves a side in pieces is refused, where today the pieces share one id.
- `layout-gates`: the door-path requirement no longer describes a half in separate pieces.

## Impact

`python/facility_pack/layout.py` and `check_layout.py` (critical paths), `tests/`, `README.md`, `SIDE_QUESTS.md`, the `layout-phases` and `layout-gates` specs. A project that pins the pack may see a new `opening` failure for a short partition, or find a layout refused. camdi-lab's data has not been checked.
