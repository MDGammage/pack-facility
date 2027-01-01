## Context

Card D-001 A: camdi-lab takes its own values and names out of the code first, then the pack copies the definitions. The source is camdi-lab's `model/check_layout.py` at `cc6bdb1`. The pack already has the layout reader, whose `GateRules` carries every figure these gates read (`lane_doors`, `passage_room`, `lane_room`, `passage_walls`, `headroom_ft`, `scale`), and the register reader, which holds the authority's exit depth to its attribution. This repository is public, and camdi-lab's tests and fixtures are built from its real register.

## Goals / Non-Goals

**Goals:** the three gates in the pack, behaving as in camdi-lab; no fact of any site in the repository; no default for any value a check depends on.

**Non-Goals:** new or stricter rules on layout data, except the refusals of D5; renaming definitions; the sprinkler, clearance and station gates, the per-phase results and the measure list (the last piece); any change in camdi-lab.

## Decisions

### D1. What moves

Into the existing `check_layout.py`, names unchanged, so the last piece and `pin-facility` change imports only.

| Part | Definitions |
|---|---|
| Egress lane | `Leg`, `LaneFailure`, `Egress`, `_centre`, `_seg_dist`, `_crosses`, `_box_dist`, `_seg_seg`, `_segments`, `_beside`, `_passage`, `_without_outline`, `_walls_met`, `_leg_rooms`, `_sides`, `_standing`, `egress` |
| Room exits | `exits` |
| Doorways | `UNMODELLED`, `NOT_CHECKED`, `DOOR_ORDER`, `DoorSide`, `Door`, `DoorFailure`, `DoorGate`, `_no_length`, `_axis`, `_ahead`, `_in_opening`, `_into`, `_wall_depth`, `_reaches_out`, `doorways` |
| Helper | `_parent` |

A scratch copy with these definitions appended to the pack's module left no name undefined (a syntax-tree walk), imported, and passed the pack's tests. `_est` and the `*_estimates` helpers, sprinkler, clearance, stations, coverage and `phase_report` stay for the last piece.

Allowed differences from the source, and no others:
- imports become relative, adding `register` (for `EXIT_DEPTH_FIGURE`) and `zones` (for `_inside`); neither imports `layout` or `check_layout`, so no cycle forms;
- comments and docstrings that name camdi-lab's files, specs, ids or authority, or describe the lab itself, are reworded, and the module docstring gains the three gates;
- `egress`'s docstring no longer says it returns every body in the lane (the limits of D4);
- the refusals of D5.

Every message and case string is kept as it is.

### D2. The figures stay the caller's

No gate reads a constant of any site. The figures come from `lay.rules`, which `read_layout` already guards, and from `lay.ehs`, which is blank until the authority gives a figure. The stand-in width for a blank lane width (the narrowest exit door on the route) and the "undetermined" verdict for a blank exit depth are the source's rules and move unchanged. The constants that stay in the code (`check_fit.TOL`, the 0.1 ft floor-standing limit, float-noise margins) are the model's own.

### D3. Tests and proof

- New tests on made-up rooms. The existing made-up register cannot carry a valid lane (its two rooms share a wall with no passage between them, and its outer door does not open to `exterior`), so a new helper, `tests/lanes.py`, writes its own: two rooms with a passage between them, a passage room, a lane room, the door joining them and an exit to the exterior. `tests/rooms.py` and `tests/layouts.py` are not edited. No camdi-lab test or fixture is copied.
- Parity with camdi-lab is shown by a local run, not in CI: a syntax-tree comparison of each moved definition (docstrings apart), and camdi-lab's register and layout giving the same gate results through the pack. The PR body reports pass or fail and counts only.
- A local scan of the change's diff and PR body for camdi-lab's ids, names and figures. The list of words is not committed.

### D4. Gaps that exist today are carried over

A move does not change results. The limits below are camdi-lab's today, and the specs state them so that no requirement claims more than the gates do. They were reproduced on made-up rooms on a scratch copy of the moved code, except three that are read from the source: the passage leg's east-west assumption, and that a body beside a door's strip and the sides in `outside` and `exterior` are not measured.

Egress lane:
- it takes the bodies recorded in a leg's own rooms, so an existing fixed item recorded elsewhere, or straddling a wall, is not seen in the lane, and no other gate checks it against its room;
- the legs are tested for walls against `passage_walls` only, so a notch or a neck in the lane room's or passage room's own outline is crossed by a leg that reads as checked;
- nothing compares a door's clear width or height with the lane;
- the stand-in width has no floor: a narrow exit narrows the strip searched;
- the lane width's source is not held to its attribution, as the exit depth's is;
- the passage leg runs from the west edge of the north room to the east edge of the south room and on to the first door, whether or not those rooms border the passage room; floor of the passage room more than half the checked width from that line is not searched;
- two lane doors at the same place give a lane room leg with no length;
- a partition recorded in any room but a leg's own can go unseen in that leg, even one of the other leg's room;
- a lane door is taken where it is drawn: one drawn inside a room, not on a wall, shortens or bends a leg that reads as checked;
- a passage leg that is not checked lists no body and no partition; its failure stands for them;
- the passage leg assumes an east-west passage with `passage_walls` given north first;
- a body, partition or wall that reaches 0.01 ft (`check_fit.TOL`) or less into a leg is not reported;
- a fixed item whose top is 0.1 ft or less above the floor is dropped, raised or not, here and at the doorways;
- walls are tested edge by edge, so a leg wholly inside the outline of a room beside the passage, clear of all those rooms' edges, reads as checked.

Room exits and doorways:
- any opening to `outside` or `exterior` counts as a way out, marked as an exit or not;
- places are known by id alone: a half left in separate pieces counts as one room, and a half's own opening counts for it even when blocked or shallow;
- an opening entered as leading `outside` or to the `exterior` is not tested against the other rooms' walls;
- the two ends of an opening are trusted and not compared with its clear width;
- no clear width is too narrow to be a way out, and no door's height is looked at;
- which openings are checked counts only the blocked ones as closed: where a room's other door is short of the depth or cannot be measured, the remaining door may get no depth and no report;
- the floor between a room's places and its openings is not searched, so what stands beyond the depth can cut part of a room off from its door unseen;
- a side is measured to its own room's outline: an overlapping outline of another room in front of an opening is not seen, and overlapping outlines are not refused;
- a fixed item the gates count (below the headroom, not flush with the floor) whose id begins with `#` passes the readers; the lane classes bodies by id, so such an item and the equipment with that number can take each other's class, and the doorway gate raises (`AttributeError`) instead of returning records;
- a body beside a door's strip is not measured, and the sides in `outside` and `exterior` are not checked;
- a body or partition that overlaps an opening's strip by 0.01 ft or less counts as beside it, and an opening whose ends are 0.01 ft or less apart across its line is taken as straight, so either can read `pass`; the mean of those two ends is held to the room's outline, so one end can be further than 0.01 ft off it;
- what makes a side short is told undecided by its id, and the readers accept a partition with the id `#` and an undecided item's number: if the opening is empty and it overlaps the span by more than 0.01 ft and is the nearest wall or partition (at the same distance the room's wall is taken first, then the partition listed first in `construction.csv`; float rounding can decide a tie either way), with no decided body short in front of it, the side it leaves short is `wait` with that item's question, even when a decided body level with or behind it, which is then not measured, would alone make the side `fail`.

Caller's values:
- any `headroom_ft` above 0 is accepted, and a small one drops raised fixed items from the lane and the doorways.

At exactly 0.01 ft (`check_fit.TOL`), float rounding can decide either way, for every limit above that is given as 0.01 ft.

### D5. Two refusals

Both are inputs on which a gate can pass over part of a way out, and neither picks a value or a rule for a site: an input is refused, never read another way. camdi-lab's register and rules hold neither.

| Input | Refused with | Without the refusal |
|---|---|---|
| `rules.passage_room` equal to `rules.lane_room` | `ValueError`, with the other guards of `rules` | the passage is never looked at: the passage leg is not checked (`not_joined`), or, where the first lane door has that room on both sides (itself the refusal below), takes the lane room's bodies |
| an opening whose two sides are one room | `LayoutError`, naming `openings.csv` and the opening | a door that leads nowhere passes as an exit, and its far side is not measured |

The register reader still accepts such a row (`facility-register` is not changed here), and so does a `Layout` or a register built by hand.

## Risks / Trade-offs

- A copied comment keeps a site fact → the local scan, and both reviews read the whole diff.
- `check_layout.py` roughly doubles in length → it is one module in camdi-lab too, and splitting it would change the imports the last piece and `pin-facility` rely on.
- `README.md` may still be held by #7 at close → the README section stays owed, and the PR says so.

## Open Questions

- Which of the gaps of D4 get a rule or a refusal before v0.1.0 is tagged, and in which change? Each new rule is a departure from "move the code as it is" (card D-001 A). It does not hold this change, which changes no result camdi-lab gives. Recorded in `SIDE_QUESTS.md`: the seat's suggestion limit was full.
