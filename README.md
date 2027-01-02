# pack-facility

## Use

The pack needs only Python's standard library. Put its `python/` folder on the import path.

| The pack gives | What it does |
|---|---|
| `facility_pack.register` | reads a register's CSV files and refuses a damaged file or a malformed row |
| `facility_pack.zones` | the plan geometry of clear zones |
| `facility_pack.check_fit` | equipment outside its room, overlaps and clear-zone encroachments, as records |
| `facility_pack.check_register` | whether a cited source will do for a manufacturer's document, a building drawing or a measured value |
| `facility_pack.layout` | reads a layout's moves, construction items and authority figures, and forms the register as each phase leaves it |
| `facility_pack.check_layout` | the layout gates on a phase state, the shower and eyewash lists, and a report for each phase |
| `facility_pack.measure_list` | the values of a site that decide a result, their ranking, and which to measure first |

The pack holds no site's data. A product passes these to `read_register`, and none has a default:

| Argument | What it is |
|---|---|
| `folder` | the folder that holds the register's CSV files |
| `rooms` | the room ids the register may name |
| `panel` | `depth_ft` and `width_ft`, the least clear zone of an electrical panel, and `section`, the rule that asks for it |
| `needs_zone(kind, label)` | `True` for a fixed item that must have that zone, `False` for any other |
| `authority` | the safety authority's `name`, and `attribution_example` and `code_example`, the example texts of two messages |
| `head_rule` | the rule behind the head-height check |

This example writes a made-up register and checks it. Every name and number in it is invented. From the repository's
root, run it with `PYTHONPATH=python`:

```python
import collections
import csv
import os
import tempfile

from facility_pack.check_fit import check
from facility_pack.register import COLUMNS, read_register

Panel = collections.namedtuple("Panel", "depth_ft width_ft section")
Authority = collections.namedtuple("Authority", "name attribution_example code_example")

saw = {"name": "saw", "room": "SHOP", "shape": "box", "y_ft": "5", "rot_deg": "0", "w_ft": "4", "d_ft": "3",
       "h_ft": "4", "footprint_basis": "measured", "footprint_source": "tape", "position_basis": "measured",
       "position_source": "tape", "height_basis": "measured", "height_source": "tape"}
rows = {
    "rooms.csv": [{"room": "SHOP", "outline": "0 0; 23 0; 23 19; 0 19", "outline_basis": "measured",
                   "outline_source": "tape", "height_ft": "13", "height_basis": "measured", "height_source": "tape",
                   "ceiling": "open"}],
    "openings.csv": [],
    "equipment.csv": [dict(saw, number="1", x_ft="6"), dict(saw, number="2", x_ft="9")],
    "fixed.csv": [],
}

with tempfile.TemporaryDirectory() as folder:
    for name, table in rows.items():
        with open(os.path.join(folder, name), "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, COLUMNS[name])
            writer.writeheader()
            writer.writerows(table)
    register = read_register(folder, rooms=("SHOP",), panel=Panel(5.0, 4.0, "the example rule"),
                             needs_zone=lambda kind, label: kind == "panel" or label.startswith("PB-"),
                             authority=Authority("Safety Team", "Safety Team memo 2031-04-02", "Code 00-000"),
                             head_rule="the example head rule")

failures, found = check(register)
print(failures)
print(found["overlaps"])
```

It prints no failure and one overlap, of the two saws:

```
[]
[{'a': '#1', 'b': '#2', 'overlap_ft': 1.0}]
```

## What the readers refuse

A `RegisterError` or a `LayoutError` from `read_register` or `read_layout` names the file, and the row and column or the
id concerned where it can. Save the files as UTF-8 without a byte-order mark: other bytes can stop a read with a bare
`UnicodeDecodeError`, and a mark is reported as a missing first column.

Each CSV file they open is refused as damaged for:

- a quoted cell left open, or with text after its closing quote;
- a row with fewer or more cells than the header, blank ones included: a row may not leave off its trailing blank cells;
- a line break in any cell, a column name among them: write each note on one line.

So no row can run over two lines, and a stray quote cannot join two rows. These signs do not catch every damaged file: a
stray quote or comma can still leave a row with the header's count.

Among other things, `read_register` also refuses:

- a second row of `rooms.csv` for one room, a second equipment row with one number (`1` and `01` are one) and a second
  row of `fixed.csv` or `openings.csv` with one id;
- a fixed item's id that begins with `#`, the mark of equipment;
- a room outline whose net area divided by its longest distance is below 0.05 ft (where an outline crosses itself,
  parts drawn in opposite directions cancel), and an opening whose ends are less than 0.05 ft apart;
- an equipment number with a superscript or circled digit.

A filled figure of `ehs.csv` is refused unless its source begins with the authority's name, holds a full date and has
none of `tbd`, `assumption` or `estimate`. `read_register` holds the panel working width to this, and `read_layout` all
three figures.

`facility_pack.check_fit.check`, which `collect` runs first, refuses a register that repeats a room, an equipment number
or a fixed id, or has a fixed id beginning `#`, however the register was made. What `read_layout` also refuses is under
[Layouts](#layouts).

## Cited sources

`check_manufacturer_doc(source, rules)` and `check_facilities_drawing(source, rules)` of
`facility_pack.check_register` each return `None`, or a short reason why the cited source will not do. They read the
words of the citation only: they open no file or URL, and a citation they pass can still name no findable document.
No gate in the pack reads these rules yet.

A product passes its own values in an `EvidenceRules`. It has no default, and it refuses a blank or padded value
that could never match.

| Field | What it is |
|---|---|
| `intake_files` | file names that summarise what was taken in, and are no evidence when cited as written |
| `scaled_plan_files` | scaled floor-plan files, which are no drawing |
| `scale` | how far a size scaled from them may be out, as a fraction |
| `record_name` | the name of the record a citation may point back to |
| `drawing_authority` | who a building drawing must come from |
| `non_sheet_ids` | pattern of ids that are no sheet number. It is tried on an id read after a word such as "drawing" or "sheet"; the same id in a file name, or written some other ways, can still count |
| `own_acronyms` | the product's own names, in upper case. One that is a whole comma field or bracket, or the whole text after `observer:`, is no observer of a measured value; exceptions are `NE`, `NW`, `SE`, `SW` and one that ends in a full stop or holds `OBSERVER:`, a comma, semicolon, `\|`, slash, backslash or bracket. After `by`, some still pass (`tape, by QRVLABS, 2031-04-02`). Give a `set` or a `frozenset`: with a tuple or a list the measured check raises `TypeError` for any source that is not blank |

Every name and number in this example is invented. Run it the same way:

```python
from facility_pack.check_register import EvidenceRules, check_facilities_drawing, check_manufacturer_doc

rules = EvidenceRules(intake_files=("intake-digest.md",), scaled_plan_files=("sketch-plan.png",), scale=0.07,
                      record_name="Site Ledger", drawing_authority="Estates Office", non_sheet_ids=r"kx\d+",
                      own_acronyms=frozenset({"QRV"}))

print(check_manufacturer_doc("Quillford ZT-8800 data sheet, quillford_zt8800.pdf", rules))
print(check_manufacturer_doc("Quillford ZT-8800 data sheet", rules))
print(check_facilities_drawing("Estates Office drawing A-900, door schedule 12", rules))
print(check_facilities_drawing("Estates Office, traced from sketch-plan.png", rules))
```

It prints:

```
None
missing retrievable document locator (file name, document/part/catalog/serial ID, revision, or URL)
None
cites the ±7 % scaled intake floor-plan excerpt (sketch-plan.png) rather than a Estates Office drawing
```

## Measured values

`facility_pack.check_register` also gives three functions for the basis of a value.

| Function | What it gives |
|---|---|
| `check_measured_source(source, rules)` | `None`, or a short reason why the source is not worded as carrying the date of the measurement and who made it |
| `check_dim_evidence(dim, subject_kind, label, rules)` | for a `measured` value the check above, and for a `spec` value the document check (`equipment`) or the drawing check (`opening`, `building`, `fixed`, `placement`). It returns `None`, or a message that begins with `label`. A `spec` value of any other subject kind raises `ValueError` |
| `iter_register_dims(reg, lay=None)` | a `(key, label, subject_kind, dim)` for each value a register holds with a basis, and each a layout holds. The safety authority's figures are left out |

The pack runs no evidence check over a register by itself, and no gate reads these rules: a product walks the values
and decides what to do with each message.

The measured check reads words and their places, not facts. It passes sources it should not, for example a
capitalised word it does not list in the observer's place, or a later field that takes the claim back, and it refuses
some good ones, for example a date written `2031/04/02`.

This example reuses `rules` from the one above. The names and dates are invented.

```python
from facility_pack.check_register import check_dim_evidence, check_measured_source
from facility_pack.register import Dim

print(check_measured_source("tape, Dana, 2031-04-02", rules))
print(check_measured_source("tape, 2031-04-02", rules))
print(check_dim_evidence(Dim(4.5, "measured", "tape, QRV, 2031-04-02"), "opening", "opening D1 height", rules))
```

It prints:

```
None
missing observer (person name or initials)
opening D1 height: a measured value must carry a calendar date and its observer (missing observer (person name or initials)), not 'tape, QRV, 2031-04-02'
```

To walk a register read as in the first example, and hold each value to its basis:

```python
from facility_pack.check_register import iter_register_dims

for key, label, subject_kind, dim in iter_register_dims(register):
    problem = check_dim_evidence(dim, subject_kind, label, rules)
    if problem:
        print(problem)
```

## Layouts

`read_layout` of `facility_pack.layout` reads `moves.csv`, `construction.csv` and `ehs.csv` from the register's folder.
A product passes these, and none has a default:

| Argument | What it is |
|---|---|
| `folder` | the folder that holds the CSV files |
| `reg` | the register, read from the same folder with the same authority |
| `phases` | the phases a row may name, as `(0, 1, 2)` |
| `undecided` | item number to the open question it waits on; `{}` when there is none |
| `rules` | a `GateRules`, below |
| `panel`, `needs_zone`, `authority` | as for `read_register` |

| `GateRules` field | What it is |
|---|---|
| `lane_doors` | the egress lane's two door ids, in route order |
| `passage_room`, `lane_room` | the rooms of the lane's first and second legs |
| `passage_walls` | the rooms north and south of the passage |
| `headroom_ft` | a body with any part below it can stand in a way out (a fixed item no more than 0.1 ft high on the floor cannot) |
| `scale` | the uncertainty of a dimension scaled from a drawing, as a fraction |
| `sprinkler_clear_ft` | the clear depth below the sprinkler heads |

Among other things, beside a damaged file and a malformed row, `read_layout` refuses:

- a filled cell the row does not use: `x_ft`, `y_ft`, `w_ft`, `d_ft`, `h_ft` or `z_ft` on a partition; `x1`, `y1`,
  `x2`, `y2` or `thickness_ft` on a built item; any of those, or a position basis or source, on a utility; and
  `to_room`, `x_ft`, `y_ft`, `rot_deg`, or a position basis or source, on an `out` move;
- a second `move` of one item in one phase;
- a second row of `construction.csv` with one id, whatever the two rows' phases;
- a built item or partition with the id of an item of `fixed.csv`, and a built item's id that begins with `#`;
- a second partition of one room;
- a partition that does not stand in its room: no piece of its centre line longer than 0.01 ft is inside the outline
  and more than 0.01 ft from every wall;
- a partition that would leave a side of its room in separate pieces: its centre line runs through the room in more
  than one piece, or the floor beyond a face of the wall is in more than one. A partial wall you intend is refused too
  where it does this. A notch beyond the end of a short wall that rises into the wall's thickness is one way.

A partition is not refused for overshooting a wall or stopping short of one. Its room is split along the whole
centre line. For openings the wall also counts as run on along that line to where the line meets the room's walls,
and one it then reaches is listed as cut, as a door across a full wall is.

Among the things the reader does not check, these need care:

- A built item reaches `needs_zone` with the kind `fixed`, so the function must know a panel by its label. One that
  reads only the kind accepts a built panel with no clear zone. The first example's reads both.
- `reg` must be read from the same folder, with the same authority: the conflict gate takes the panel's working-space
  width from it.

`facility_pack.check_layout.phases(reg, lay)` runs every gate on every phase and gives a `PhaseReport` for each. The
gates can also be called one at a time on a state from `layout.state(reg, lay, phase)`. A report's `failures` fail the
phase, `waiting` waits on an open question, `reported` holds conflicts between bodies the layout has not placed, and
`undetermined` what only a panel's unconfirmed working-space width decides. The four are not the whole report. In none
of them are a `report` finding of the egress, doorway, sprinkler or installation-space gate, a door path classed
`report`, a door's verdict that waits on the authority's depth, or a machine with no installation space. Read `egress`,
`doorway`, `door_paths`, `sprinkler`, `clearance` and `no_space` too.

`facility_pack.measure_list` works from the same register and layout:

- `collect(reg, lay)` gives, by `(id, dimension)`, the estimated and unmeasured values that the reports list behind
  results (not a position a move gives), today's fit findings included, and a blank head height behind a sprinkler
  result. Not every value behind a result is listed: for one, no height behind an egress finding or behind an overlap
  that is not with a station. Today's values are looked up by id, which the fit check's refusals keep to one row.
- `select_first(asked, found, priorities)` picks, from the values the product still asks for, those that decide a
  result, then those its priorities name. `priorities` is the product's `{(id, dimension): reason}` and has no default.
  A priority for a value not asked for is ignored, so a misspelt key is too: compare `set(priorities)` with what you
  ask to catch one.

A value the list does not name is not thereby right. The list holds no position of a built item or partition unless
its id has a space in it, is an opening's, or is `#<number>` of an item of equipment, and an id with a space is split
at it in some keys.

This example goes on from the first one, in the same Python session. Every name and number in it is invented.

```python
from facility_pack.check_layout import phases
from facility_pack.layout import COLUMNS as LAYOUT_COLUMNS
from facility_pack.layout import GateRules, read_layout
from facility_pack.measure_list import collect, select_first


def room(name, outline):
    return {"room": name, "outline": outline, "outline_basis": "measured", "outline_source": "tape", "height_ft": "13",
            "height_basis": "measured", "height_source": "tape", "ceiling": "open"}


def door(name, room_a, room_b, x1, y1, x2, y2, exit="no"):
    return {"id": name, "room_a": room_a, "room_b": room_b, "x1": x1, "y1": y1, "x2": x2, "y2": y2,
            "clear_width_ft": "4", "kind": "door", "exit": exit, "basis": "measured", "source": "tape",
            "height_ft": "8", "height_basis": "measured", "height_source": "tape"}


press = dict(saw, number="1", name="press", room="NORTH", x_ft="5", y_ft="24", w_ft="3.8", footprint_basis="estimated",
             footprint_source="sketch")
rack = dict(saw, number="2", name="rack", room="SHOP", x_ft="36", y_ft="5", h_ft="12", height_basis="estimated",
            height_source="sketch")
rows = {
    "rooms.csv": [room("NORTH", "0 17; 23 17; 23 29; 0 29"), room("HALL", "0 11; 23 11; 23 17; 0 17"),
                  room("SOUTH", "0 0; 23 0; 23 11; 0 11"), room("SHOP", "23 0; 41 0; 41 29; 23 29")],
    "openings.csv": [door("D1", "HALL", "SHOP", "23", "12", "23", "16"),
                     door("D2", "SHOP", "exterior", "41", "12", "41", "16", exit="yes"),
                     door("D3", "NORTH", "HALL", "8", "17", "12", "17"),
                     door("D4", "SOUTH", "HALL", "8", "11", "12", "11")],
    "equipment.csv": [press, rack],
    "fixed.csv": [],
    "moves.csv": [{"number": "1", "phase": "1", "action": "move", "to_room": "SHOP", "x_ft": "32", "y_ft": "23",
                   "rot_deg": "0", "position_basis": "estimated", "position_source": "sketch", "por_ref": "plan 1"}],
    "construction.csv": [{"id": "K1", "kind": "fixed", "label": "PB-2", "phase": "1", "room": "SHOP", "x_ft": "40.75",
                          "y_ft": "22", "w_ft": "0.5", "d_ft": "3", "h_ft": "5", "z_ft": "0",
                          "position_basis": "estimated", "position_source": "sketch", "clear_side": "W",
                          "clear_depth_ft": "5", "clear_basis": "spec", "clear_source": "maker", "por_ref": "plan 2",
                          "clear_width_ft": "4", "clear_width_basis": "spec", "clear_width_source": "maker"}],
    "ehs.csv": [{"figure": figure} for figure in ("egress_lane_width", "panel_working_width", "exit_front_depth")],
}

panel = Panel(5.0, 4.0, "the example rule")
authority = Authority("Safety Team", "Safety Team memo 2031-04-02", "Code 00-000")


def needs_zone(kind, label):
    return kind == "panel" or label.startswith("PB-")


with tempfile.TemporaryDirectory() as folder:
    for name, table in rows.items():
        with open(os.path.join(folder, name), "w", newline="", encoding="utf-8") as f:
            columns = LAYOUT_COLUMNS[name] if name in LAYOUT_COLUMNS else COLUMNS[name]
            if name == "openings.csv":      # the door heights are optional columns, so COLUMNS leaves them out
                columns = columns + ["height_ft", "height_basis", "height_source"]
            writer = csv.DictWriter(f, columns)
            writer.writeheader()
            writer.writerows(table)
    register = read_register(folder, rooms=("NORTH", "HALL", "SOUTH", "SHOP"), panel=panel, needs_zone=needs_zone,
                             authority=authority, head_rule="the example head rule")
    rules = GateRules(lane_doors=("D1", "D2"), passage_room="HALL", lane_room="SHOP",
                      passage_walls=("NORTH", "SOUTH"), headroom_ft=6.25, scale=0.08, sprinkler_clear_ft=1.25)
    layout = read_layout(folder, register, (0, 1), {}, rules, panel, needs_zone, authority)

for report in phases(register, layout):
    print(report.phase, len(report.failures), [(f.cls, f.a) for f in report.sprinkler],
          [m.what for m in report.measure])

asked = [("#1", "footprint"), ("#2", "height"), ("SHOP", "head height"), ("NORTH", "outline")]
priorities = {("NORTH", "outline"): "the example reason"}
for value, reason in select_first(asked, collect(register, layout), priorities):
    print(value, reason)
```

It prints, for each phase, the number of failures, the sprinkler findings and what to measure, then the values picked.
Nothing fails; the rack is reported for standing too close under the ceiling, in a room with no head height.

```
0 0 [('report', '#2')] ['#2 height']
1 0 [('report', '#2')] ['#2 height']
('#2', 'height') None
('SHOP', 'head height') None
('NORTH', 'outline') the example reason
```

### What a clean result does not prove

The gates pass some unsafe layouts. Each spec in `openspec/specs` states the limits of its gates, and `SIDE_QUESTS.md`
lists further gaps that are known. Among them:

Fixed items, clear zones and overlaps:

- A fixed item of the register is not tested against its room's outline, against a clear zone or against the
  sprinkler heads, unless a construction item of its id (a `utility` row) stands. A cabinet past a wall, or in a
  panel's working space, can give nothing.
- No clear zone is tested against the walls of its room's outline, so a panel whose working space is turned out
  through one can read clean. A partition in a zone is an encroachment.
- An overlap of less than 0.01 ft between two items, or an item and a clear zone, is not counted.

Ways out and door paths:

- The egress lane takes the bodies recorded in a leg's own rooms. One that stands in the lane but is recorded in
  another room is not seen there. The fit check reports an item of equipment past its recorded room's walls; it does
  not test a fixed item.
- A leg of the lane is tested for walls against `passage_walls` only, so it can cross a notch in its own room's
  outline and read as checked.
- No gate compares a lane door's width with the lane.
- A door to `outside` or `exterior` counts as a way out whether or not it is marked as an exit.
- The wall beside a door is not measured: a body against it, clear of the door's width, gets no finding from the
  doorway gate.
- The floor between a room's places and its door is not measured, and no width is asked of the floor left beside a
  wall or a notch. A rack can cut part of a room off, and a move out of that part can still read as fitting.
- A door path tests an estimated opening width for scale error only where that opening is at the route's narrowest
  width. A slightly wider estimated door that the item barely clears can pass with nothing to measure.

Sprinkler heads and installation space:

- A blank head height puts the heads at the ceiling.
- The sprinkler gate takes an estimated height, of a body, the heads or the ceiling, as exact. With 1.25 ft required
  under a measured 11 ft ceiling, a body estimated at 9.75 ft gets no finding and one at 9.77 ft does.
- An installation space does not fail if a rectangle of that size, square to the plan and either way round, fits
  somewhere in the room's outline. Where in the room the item stands, and what else stands there, are not considered;
  in a split room, where it stands decides which half is tried.
- A half of a split room runs to the partition's centre line, so a space can fit into half the wall's thickness. The
  installation-space gate takes an estimated partition as drawn: it adds no finding and asks for no measurement on
  that account.

Emergency showers and eyewashes:

- A station is known by `shower` or `eyewash` in its kind or label. A fixed item of the register written `eye wash` is
  not listed and gets no station rule. Unless a construction item of its id (a `utility` row) stands, in the last
  phase a machine the layout has not placed, on top of it, does not fail: where the `eye wash` stands on the floor with
  its top more than 0.1 ft up, the overlap is only reported (or waits, for an undecided machine), and where it is
  mounted or lies flush with the floor, no overlap of a machine with it is found.
- The station lists gate nothing. A list holds up to three items of equipment of the station's own room, or half of
  a split room, so one across a short wall's gap is left out however near. Items are ordered by rounded distance, then
  by text, so of two that round alike the farther can come first.

Partitions:

- The doorway gate goes by the wall's body, so a wall that stops well short of a door is not counted as standing in
  it.
- An opening drawn more than 0.01 ft off its room's wall is not tied to that wall, so a cut can miss it.
- On a side wall that slants, or steps within the wall's thickness, a door that reaches into that thickness but not
  the centre line can be listed as cut neither by a short wall nor by a wall ending where the centre line meets that
  side wall, though a wall drawn farther can list it.
- An item the layout has not moved, standing across the line beyond a short wall's end, goes to the half holding its
  centre and is listed in no conflict with the partition.
- A recess in a side wall that lies wholly within the wall's thickness is not counted as a separate piece.
- A door lying along the centre line, on a step of the outline, goes to the north half even when the floor is south of
  it.
- No door path goes through the gap beside a short wall. This is stricter than the floor.

Readers and evidence rules:

- The readers accept some rows that are misread or make the gates raise. A size or coordinate written `1_5` is read as
  15. A built item in a doorway whose id ends in ` wall` can make `phases` raise, and a machine in `equipment.csv` at
  an `x_ft` of `1e200` can make `collect` raise.
- `check_dim_evidence` passes some sources that name no real document or measurement, for example a `spec` source
  `data sheet pending, Acme ZX200 rev B` for equipment, and a `measured` source `tape, Dana, 2031-04-02, not verified`.
  No gate or command in the pack runs it.
