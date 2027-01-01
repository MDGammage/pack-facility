## Context

The source is camdi-lab at `cc6bdb1`, whose seam changes left every definition the pack copies free of lab values: the gates read `lay.rules` and the register. The pack already holds `GateRules` with `sprinkler_clear_ft` and `scale`, so the two new gates need no new argument.

## Goals / Non-Goals

**Goals:** copy the last definitions unchanged; add the one selection the scope asks for; finish the owed README sections.

**Non-Goals:** no repair of a gap carried over (D5); no report writer, wording, command or CSV; no new figure.

## Decisions

### D1. What is copied

| From `model/` | To | Definitions |
|---|---|---|
| `check_layout.py` | `check_layout.py` | `sprinkler`, `_bbox`, `_space_fits`, `_diagonal`, `_box_inside`, `_scaled`, `clearance`, `no_installation_space`, `STATION_NEAREST`, `Station`, `_gap`, `stations`, `Cover`, `coverage`, `SEVERITY`, `Result`, `Measure`, `PhaseReport`, `_est`, `_body_estimates`, `_height_estimates`, `_span_estimates`, `_at_station`, `_opening_estimates`, `_outline_estimates`, `_closer_estimates`, `_natural`, `_changes`, `_finding_result`, `_ranked_results`, `phase_report`, `phases` |
| `measure_list.py` | `measure_list.py` | `WALL`, `_walls`, `_phases`, `TODAY`, `Deciding`, `collect`, `rank_key`, `_base_room` |

`_parent`, `_serves` and `STATION_WORDS` are in the pack already. Names, code and messages are unchanged. A comment or docstring that names a lab file, or says more than the code does, is reworded.

What stays in camdi-lab: `check`, both `main`s, `decided`, `_today`, and every writer of sentences, Markdown or the visit sheet, with its priorities and exceptions.

`STATION_NEAREST` (3) is the length of a list that gates nothing, not a safety figure, so it stays with its default. The words that recognise a station stay in the gates, as camdi-lab's gate seams decided.

### D2. The corridor and exterior ids

`phases` calls `layout.state`, and `layout.py` imports `CORRIDOR` and `EXTERIOR` from `check_layout.py`: adding the reverse import makes a cycle. The two ids are the register's own (`openings.csv`), so they move to `register.py`; `check_layout` and `layout` import them from there.

Alternatives not taken: an import inside `phases` (the copied function would differ from its source, and the cycle would stay hidden); an import placed below the constants (it works only while the order of lines holds).

### D3. The selection by priorities

camdi-lab keeps a priority per `(row, field)` with a reason. Its full list's writer puts a line under "Measure first" when it decides a result, always for a room's tape, and also for a priority on an item's footprint, height or position or an opening's clear width or door height; the visit sheet reads no priority, and no priority changes a rank. The selection applies a priority to any value asked for; which values to name stays the product's. The design of 2026-12-19 (J1.7) leaves the priorities with the product. So:

`select_first(asked, found, priorities)` takes the `(key, what)` values the product still asks for, as a sequence whose order settles ties, what `collect` found, and the product's `{(key, what): reason}`. It returns `[((key, what), reason or None)]` for each asked value that decides a result under that same key or is named, ordered by `rank_key("<key> <what>", results, blank)`; named values that decide nothing come after those that decide, by name only, since whether one is blank is not known (`rank_key` with `blank` false for all of them). Names that tie keep the asked order.

- `priorities` has no default. An asked value that is not a tuple of two non-blank strings raises `ValueError`: `Measure.what` strings, or a bare pair or a string-keyed dict passed as `asked`, would otherwise select nothing. A key that is not a pair of non-blank strings, or a reason that is not a non-blank string, raises `ValueError`.
- A priority for a value not asked is ignored: a value leaves the asked list once it is measured, while the product's priority stays. A misspelt key looks the same, so a product that wants to catch one compares `set(priorities)` with what it asks; the docstring says so.

This is new code, so the syntax-tree comparison does not cover it. Alternative not taken: the pack deciding what is still to measure, from the register. That is the writer's choice of lines, which stays with the product.

### D4. Tests and proof

- New tests on made-up rooms, on `tests/lanes.py` and `tests/rooms.py`. No camdi-lab test or fixture is copied.
- Parity, run by hand: a syntax-tree comparison of each copied definition (docstrings apart), and camdi-lab's registers and layouts giving the same phase reports and `collect` results through the pack. The PR body reports pass or fail and counts only.
- A mutation pass on the copied definitions.
- A local scan of the diff, commit messages and PR body for camdi-lab's ids, names and figures. The list of words is not committed.

### D5. Gaps that exist today are carried over

The specs state the limits of the new requirements. In short: existing fixed items are not checked against the sprinkler heads (one that shares its id with a construction item is, which the readers do not refuse); the installation-space search gives the fit check's tolerance to one wall of a pair, but can split it where the outline has a diagonal wall or another vertex lies within the tolerance of a wall; the station distances are between bounding rectangles, and they and the route lengths are rounded to 3 places before they are ordered, so a rounded tie goes by text (`#<number> <name>` for equipment; step ids, then station id, for routes) and can list or choose the farther one; `collect` takes today's values from one table by id (equipment as `#<number>`, then fixed items, a later row replacing an earlier one), so a repeated equipment or fixed id, or a fixed item with an item's number (`#1`), can leave out the position, footprint, outline or clear zone depth behind a today's result, or ask for another row's; a fixed item whose id starts with `#` and that reaches past its room's outline can get a today's placement result that the fit check does not give, where its position or the outline is estimated (one that the doorway gate counts makes `phases` raise instead, as below; card D-002 lists both kinds of id); a half of a split room runs to the partition's centre line, so a space may fit into half its thickness; a blank head height puts the heads at the ceiling, which is the most favourable place; the sprinkler gate takes every height as exact, estimated or not, so a body that just clears gives no finding; the drawn-outline test of installation space reads the outline's basis and never a partition's, so in a half of a split room whose outline is not estimated a space that fits only by where an estimated partition is drawn gives no finding, and this gate asks for no partition position; where a report looks an opening's estimates up by its id, a fixed item of that id is read in its place, so the opening's estimated clear width and position can be left off (a door path still lists the clear width); installation space is tried against the room's outline only, not against what stands in the room; a machine with no installation space is listed and not judged; the station lists set no figure and gate nothing, but the two words that know a station in its kind or label also decide a gate: in the last phase a machine that meets an `eyewash` in plan and height fails (one wholly below a mounted eyewash is not found), while one the layout has not placed, on an existing `eye wash`, does not: it is only reported (or waits) if that stands on the floor with its top more than 0.1 ft up, and nothing is found if that is mounted or flush; only sprinkler results, door paths and station overlaps list a height (none behind an egress finding, though a mounted body's height may decide it), and an overlap that is not with a station lists none, so a mounted item's `fail` can rest on an estimated height that is not asked for; the measure list holds no position of a built item or partition whose id has no space and is not also in the register; any id with a space is split at it in the keys of values taken from a phase report's list (not today's outline or a blank head height), and such a built id's position is listed; a built item or partition that shares the register's id shares its records: where that is a fixed item's, a built item's results ask only for the register item's position, so the built body's estimated position can be left off, where a partition shares a fixed item's or an opening's id, the reports of the phases in which the partition stands ask only for the partition's position, so the register's can be left off them (today's fit findings still ask for a fixed item's); where it shares an item of equipment's (`#1`), they ask only for the item's, and the partition's can be left off; a report lists no estimated partition position behind a placement, installation-space or door-path result, no item position that only picks a half, and, behind a door-path result, no estimated door width that is not the narrowest on a route it still considers (an estimated corridor width on the route it shows is listed even where it is not the narrowest); two construction rows may share an id, and a fixed item that shares a built panel's id is not tested against its clear zone; an id of one character then a non-decimal digit (a superscript) makes the ranking raise `ValueError`; the name order drops the first character of an id that is one character then digits.

Among the inputs the readers accept that make `phases` raise, in code earlier pieces moved: an id that begins with `#` on a fixed item, from `fixed.csv` or `construction.csv`, that the doorway gate counts (`AttributeError` in `doorways`); a partition outside its room, with a move into the empty half (`TypeError`); two partitions of one room (`StopIteration`); an id ending in ` wall` on a body in a doorway (`StopIteration`); a built item in the empty half of a partition outside its room (`TypeError`); a number too large to square (`OverflowError`).

## Risks / Trade-offs

- [A reader takes a clean phase report for a safe layout] → the module docstring, the specs and the README say what is not looked at.
- [Moved docstrings claim more than the code does] → each new sentence is probed against the code before review.

## Open Questions

- Card D-002 (`docs/plans/decisions.md` on `main`) asks which of these gaps get a fix or a refusal before v0.1.0. It holds the tag, not this change.
- Gaps recorded in `SIDE_QUESTS.md` and in suggestions S-002 to S-010 include two false passes at a partition and gaps of the egress and doorway gates, some marked to be settled before v0.1.0. Which get a rule or a refusal, and in which change, is the owner's to decide before `jig ship` makes the tag. It does not hold this change, which changes no result camdi-lab gives.
