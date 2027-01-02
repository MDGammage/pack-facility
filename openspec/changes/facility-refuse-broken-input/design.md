# Design

## Context

Group 1 of card D-002. Every case below was run on made-up rooms at `514e4dd` by helper agents before this was written. The scope in `.jig/phases.toml` is "every case in the card's group 1, and only those", and "input that is valid today still reads the same".

## Goals / Non-Goals

**Goals:** each listed case is refused, with a test that fails on today's code; other input reads as today.

**Non-goals:** card groups 2, 3 and 4; faults the card does not list (below).

## Cases

| Case | Today | Refused in | Rule |
|---|---|---|---|
| Unclosed quote | rows swallowed; an exit door can vanish | one CSV reader, used by all four places that open a CSV | D1 |
| Row cut short | a clear zone or `until_phase` is lost | the same | D1 |
| Unquoted comma | `por_ref` `P-4, 2` sets `until_phase` 2 | the same | D1 |
| Unused cells | a built item typed `utility`, or a move typed `out`, is not checked | `read_layout` | D2 |
| Second move | the last row wins | `read_layout` | a second row with action `move`, the same number (as an integer) and phase |
| Repeated room, equipment number, fixed id | last one taken by the fit check or measure list | `read_register`, and `check_fit.check` | ids compared stripped, numbers as integers |
| Repeated construction id | conflicts lost; `TypeError` | `read_layout` | any two rows, whatever their phases |
| Built item with a panel's id | left out of the zone check | `read_layout` | a `fixed` construction id equal to the id of a fixed item with a working width |
| `#` id | `AttributeError`; values swapped | `read_register`, `read_layout`, `check_fit.check` | a `fixed.csv` id, or a `fixed` construction id, beginning `#` |
| Two partitions in one room | `StopIteration` | `read_layout` | a second `partition` row for a room |
| Partition outside its room | `TypeError`, or a split with no wall | `read_layout` | D3 |
| Panel or egress width, source not the authority's | replaces the register's width | the `ehs.csv` row reader | D4 |
| Room outline with no size | only a fit failure for what stands in it | `read_register` | D5 |
| Opening with no size | a 0.02 ft opening passes | `read_register` | its ends less than 0.05 ft apart (rounded to 6 places) |
| Superscript digits | bare `ValueError` | `register.py`, `layout.py`, `check_layout._natural` | D6 |

## Decisions

**D1. CSV shape.** `csv` strict mode (text after a closing quote); `csv.Error` becomes the file's error class; every non-blank record has as many cells as the header, blank extras included; and no cell holds both a line break and at least as many commas as the header has columns less one.
- Strict mode alone misses a quote that a later row closes before a comma or line end. Where the two quotes are in different columns the merged row has the wrong cell count. Where they are in the same column the count is right, but the merged cell holds at least the columns less one commas. A check of 7,960 made-up placements of two stray quotes, with full-width rows, found none that passes strict mode, the count and this rule.
- Rejected: refusing every line break in a cell. It would refuse an ordinary multi-line note, which reads correctly today.
- Blank extra cells are not forgiven: the overflow of `P-4, 2` in a full row is one blank cell.
- Blank lines are still skipped, row numbers are counted as today, and a trailing comma on the header and every row still reads. A row that leaves off trailing blank cells, or adds a trailing comma the header lacks, is now refused: it cannot be told from a damaged row.
- `ehs.csv` keeps its "more cells than the header" message, and the last header column is named.

**D2. Unused cells.** A cell is filled if it holds any non-blank text; its content is not parsed.

| Row | Refused if filled |
|---|---|
| `partition` | `x_ft`, `y_ft`, `w_ft`, `d_ft`, `h_ft`, `z_ft` (clear cells and `until_phase` are refused today) |
| `fixed` | `x1`, `y1`, `x2`, `y2`, `thickness_ft` |
| `utility` | all of both lists above, `position_basis`, `position_source` |
| `out` move | `to_room`, `x_ft`, `y_ft`, `rot_deg`, `position_basis`, `position_source` |

Columns the pack does not know stay ignored. This refuses some rows that read today, such as an `out` row with `rot_deg` 0 or a utility with a recorded position: the card asks for exactly that.

**D3. A partition outside its room** is one whose centre line has no piece longer than 0.01 ft that is inside the room and more than 0.01 ft (the pack's tolerance) from every wall. This covers a wall beyond the room, on a north or south wall, or in the notch of an L. A wall that overshoots a side wall or crosses a notch stands partly in the room and still reads: it is not "outside", and the short-wall cases are group 2's. Two tests draw a partition wholly outside its room to reach a limit; they change.

**D4. The authority's source** is what the pack already holds the exit depth to: it begins with the authority's name, holds a full date and has no placeholder word. A blank value with a blank source stays TBD. The words `pending` and `TBC` are not placeholder words today, for the exit depth either, and are not added.

**D5. An outline with no size** is one whose enclosed area, divided by the greatest distance between two of its points, is below 0.05 ft (the pack's smallest size). Collinear points and slivers at any angle are caught; repeated points and a closing point are not refused by themselves.

**D6. Superscripts.** Equipment and move numbers are tested with `isdecimal`, as `int` accepts. An id such as `K²` reads today and then crashes the sort of the measure list: it sorts as text and is not refused.

**D7. Used alone.** `check_fit.check` refuses a repeated room, equipment number or fixed id, and a `#` fixed id, in a register built by hand; `measure_list.collect` calls it first. There is no row to name, so the message names the file and id. `read_layout` keeps its own repeated-room and shared-number refusals for such registers.

## Risks / Trade-offs

- A project's real file is refused at the pin → every message names the place; camdi-lab's data has not been checked.
- What D1 cannot see: a row one blank cell short that also has one unquoted comma; a last cell cut mid-value; stray quotes around a row that was already short.
- Not listed in group 1, left as today: a byte-order mark or non-UTF-8 bytes, a repeated header name, a self-crossing outline, `_` inside a number, a move then `out` of one item in one phase, and a partition or utility id that is a fixed item's or begins with `#`.

## Open Questions

None that changes what is built.
