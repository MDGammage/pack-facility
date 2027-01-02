# Tasks

Run the tests with `python3 -m unittest discover -s tests -t .`. Each test is written first and seen to fail on today's code. Rooms are made up. A scratch prototype of D1 and D2, with its fuzz scripts, is under `~/apps/pack-facility/state/proof-partition/` (`rule.py`, `fuzz.py`, `fuzz_thick.py`, `copy2/`); it is a guide, not the code.

## 1. A short wall (design D1)

- [x] 1.1 Tests, each read through the conflict gate and `phases`: a wall short of the west wall and short of the east wall, by 0.005 ft and by feet, with a door the line crosses; a door ending on the line; a door clear of the thickness; a door 0.005 ft off the side wall; an `outside` door and a sloped side wall; a full wall in a convex room listing what it lists today; a wall short by 0.005 ft having the phase failures a full wall has, and one short by feet failing on the cut.
- [x] 1.2 `state` tests openings against the wall run on to the room's walls; update the module docstring.

## 2. Separate pieces (design D2)

- [x] 2.1 Tests: a U across one arm and both; a notch tip inside the thickness, from north and from south; a vertex on the line and pieces touching at a point; a T shoulder and an L cut once, reading as today; sloped, slanted-wall and large-thickness cases; that the message names the partial wall. Check any existing test or spec scenario that relied on a half in pieces.
- [x] 2.2 The refusal in `read_layout`, after `_stands_in` and the thickness. Update the module docstring.

## 3. README (card D-002, answer A)

- [x] 3.1 Layouts section: add the refusal, and replace "One that overshoots a wall, or stops short of one, still reads" with what a short wall now lists.
- [x] 3.2 Under "What a clean result does not prove", a list of the known limits of v0.1.0, each saying what is not caught. Try each on the code before writing its sentence. Group 3: a panel's working space turned past a wall; an existing fixed item against the room outline, clear zones and sprinkler heads; the egress lane and an item recorded in another room or a notch of its own room; a lane door's width against the lane; a door to `outside` not marked as an exit; an estimated door wider than the route's narrowest (S-008); a half running to the partition's centre line; a blank head height; installation space against the outline only; `eye wash` with a space; an estimated height in the sprinkler gate; an estimated partition in the installation-space gate. Group 4: evidence text rules that pass citations naming no document or measurement (S-007), with no gate running them. Every option leaves: the 0.01 ft tolerance; floor between a room's places and its door; the area beside a door; list ordering. And design D3's limits.

## 4. Records and checks

- [x] 4.1 `SIDE_QUESTS.md`: note which partition entries this change closes.
- [x] 4.2 All tests and `bash tools/generate.sh` pass with no file changed; `openspec validate --strict --all` passes, again after archiving (that second run is made at the close); removing each new rule makes a test fail.
- [x] 4.3 On layouts with no partition, or a full one in a convex room, the register, layout, findings and reports are equal before and after, apart from the added cuts design D1 describes (compare with `origin/main`; `tests/__init__.py` puts its own tree's `python/` first on the path, so import the two packages under different names).
- [x] 4.4 Scan the diff, commit messages and PR body for site facts; run the README's examples.

## 5. Review of PR #19 at ebc4aa0

- [x] 5.1 Tests, then the fix: walls that cross between vertex heights (`_levels`, design D2).
- [x] 5.2 Test, then the fix: an opening cut does not wait on an id (design D5).

## 6. Review of PR #19 at ed5acc0

- [x] 6.1 Tests, then the fix: a door's conflict is marked as one, not found by its id (design D5).
