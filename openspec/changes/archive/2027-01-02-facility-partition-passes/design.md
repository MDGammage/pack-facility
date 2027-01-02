# Design

## Context

`layout.state` cuts a partitioned room in two across its whole width at the wall's centre line y0 (`_clip`). The wall body is only `x1..x2` by y0 plus and minus half the thickness. Both false passes of card D-002, group 2, come from that difference. Line references are to `python/facility_pack/layout.py` at `a5a1c34`.

## Goals / Non-Goals

**Goals:** a partition drawn short loses no cut that a wall run on to the room's walls would list (D3 says what a cut still misses); no half of a room is in separate pieces; a partition that reaches both walls of a convex room gives the same results as today, apart from the two added cuts D1 describes.

**Non-Goals:** groups 3 and 4 of the card; widths of the floor left beside a wall; tying openings to room walls.

## Decisions

### D1. A short wall is reported, not refused

For openings only, the test for a cut (`_reaches_wall`) takes the wall as also running along y0 to the room's own walls, 0.01 ft (`check_fit.TOL`) beyond them. A short wall then lists the openings that a wall ending where the line meets those walls would list, as the existing `opening` finding, which fails the phase. Items and fixed items are still tested against the wall body alone: the conflict gate's overlaps and clear zones do not go by room, so a gap hides no overlap or clear-zone conflict, and an item standing across the line beyond the wall's end touches no wall.

"The room's own walls" are the two ends of the stretch of the line y = y0, through or along the floor, that holds the line's way through the room. So a line that goes on along a step of the outline counts to the end of the step, as a wall drawn that far would, and it does not jump floor that is not the room's to meet the outline again.

Nothing listed today is dropped. For a wall that reaches both ends of that stretch, an opening can be added only where it lies within the 0.01 ft past the wall's end: a door drawn just off a side wall, or a door on a slanting side wall that reaches into the wall's thickness, not to the centre line, and comes within 0.01 ft in x of where the line meets that wall. The second is on the wall and was missed.

*Rejected: refuse a short wall.* It is the larger change. In a scratch prototype on `a5a1c34`, refusing a wall that does not cover the line gave 77 errors, subtests counted, in a run of 1051 tests, which build short partitions as fixtures. It refuses every intended partial wall, and it needs its own rule for the tolerance: forgive a 0.01 ft shortfall and the door at the end of the wall is hidden again.

*Rejected: list an opening only when the centre line itself crosses it.* A door that ends on the line, with the wall's body across part of it, is cut by a full wall and would not be by a short one.

### D2. A side in separate pieces is refused

`read_layout` refuses a partition, at the `room` column, when:
- the centre line runs through the inside of the room (floor on both sides of it) in more than one piece; or
- the floor north of y0 plus half the thickness, or south of y0 minus half the thickness, is in more than one piece.

The first keeps each half of the model in one piece. The second finds a piece sealed by the wall's thickness, such as the floor either side of a notch whose tip ends inside the wall. Pieces that touch at a point are two. Only float noise is allowed (1e-9), so no new figure is needed.

The pieces beyond a face are counted by cutting the floor into slabs at the outline's vertex heights, and at each height where two walls of an outline that crosses itself meet, and joining spans of neighbouring slabs that share a length of edge. Between those heights the walls keep their west-to-east order; the pieces of the centre line and the run-on of D1 are read the same way. An outline that crosses itself is still read, its floor taken by even-odd crossing. Counting the crossings of the face line instead refuses good rooms whose extra crossing is a sliver inside the wall.

The message says that a partial wall meant this way is refused too, and that the wall should be drawn where each side of the room stays in one piece.

*Rejected: report the pieces.* It needs a new finding kind, and the door paths would still judge a move into a half by a room id that names two places.

A convex room has one piece of line and one piece of floor beyond each face, so none is refused.

### D3. What is still not caught (for the README and the review)

- The doorway gate is unchanged and goes by the wall's body: a wall that stops short of a door, by 1 ft for one, is not in it. While the authority's depth is blank, the gate then does not report that door as blocked by the wall or count it as shut; with a depth given, a wall within it is short of it. The phase fails on the cut either way.
- A recess in a side wall that lies wholly within the wall's thickness is closed by the wall's end and is not counted.
- The floor may join two parts of a side by a strip of any width; no gate measures it (the card's "floor between a room's places and its door").
- An opening drawn more than 0.01 ft off its room's wall is not tied to it: the readers do not check that an opening lies on an outline, so a cut can miss it.
- The two halves of a split room are not joined through the gap beside a short wall: no door path goes through it. That is stricter than the floor, as today.
- A station's nearest list holds the items of its own half only, so one nearer across a short wall's gap is left out. The list does not gate.
- On a side wall that is not north-south, a door that reaches into the wall's thickness but not its centre line can lie beyond where the line meets that wall, and is then listed neither by a short wall nor by a wall ending where the centre line meets that wall, though a wall drawn farther can list it (reproduced with a side wall from (32, 0) to (30, 17), y0 = 12, a door from y = 8 to 11.9). A side wall that steps within the wall's thickness does the same (side wall at x = 10 up to y = 5.1 and at x = 11 above it, y0 = 5, thickness 0.4, a door at x = 11 from y = 5.1 to 8). The doorway gate fails the slanted door as one it cannot check; it finds nothing at the stepped one, so nothing reports that door.
- An item across the line beyond a short wall's end goes to the half holding its centre, with no conflict.
- A door lying along the centre line, on a step of the outline with floor on one side, goes to the north half even when the floor is south of it.

### D4. Refusals a user may not expect

A wall is taken to cut along its two faces across the whole room, so a pillar or notch beyond the end of a short wall that rises into its thickness can refuse a layout whose floor does join around it. A thick wall can also be refused where the second piece of line is a pocket inside it. Both are layouts to redraw, and the card allows refusing an intended partial wall.

### D5. An opening cut waits on nothing

`check_layout.conflicts` classes a conflict `wait` when one of its two names is an undecided item's key, such as `#2`. The names of an opening cut are a door and a partition, which are never items, and a partition may be given such an id (of the construction rows, only a built item's id may not begin with `#`). So an opening cut does not read the undecided items. The same id still makes the other conflicts of that wall, and the doorway gate's short-depth finding, `wait` (`SIDE_QUESTS.md`). An opening id may be spelled the same as an item's key or a fixed item's id, so the gate does not tell the two kinds of conflict apart by name: `state` marks a door's (`Conflict.opening`). An item or a fixed item that crosses the wall is then judged as one whatever a door is called, so an undecided item waits on its question; before, where a door had its id, it was reported as an opening cut.

*Rejected: refuse the id when read.* The reader accepts it on purpose (`test_ids_that_stay_accepted`) and the doorway gate's tests state what it does; refusing it is a wider breaking change.

## Risks / Trade-offs

- A door far from the end of a deliberately short wall now fails the phase. The model already puts the whole door in one half. The finding is the unchanged `opening_cut`, with the opening's kind and room as facts, so a product's wording may say the wall cuts a door that its body does not touch.
- camdi-lab's layouts have not been checked against either rule.
- `_run_on` needs the room as it was before the split, which `state` holds as `old`.

## Open Questions

None that blocks. Whether openings should be checked to lie on their room's walls is a wider reader rule, outside group 2.
