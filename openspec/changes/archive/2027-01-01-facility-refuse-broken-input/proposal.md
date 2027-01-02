**Owner:** Claude B. **Reviewer:** Antigravity or ChatGPT B. **Lane:** 2. **Safety second review:** Claude A.

# Proposal

Card: D-002 (answered A, 2027-01-01). This change closes its group 1 before v0.1.0 is tagged.

Card: D-003 (answered A, 2027-01-02). Every line break in a data cell is refused, a valid two-line note included.

## Why

The readers take some broken input without an error, and some of it stops the gates with a bare Python error. A damaged file can then lose an exit door, a clear zone or a built item and still give a clean result.

## What Changes

Each refusal is a `RegisterError` or `LayoutError` that names the file, and the row and column where there is one.

- **BREAKING** (all below): input that reads today is refused when it has one of these faults.
- Damaged CSV, in every file the readers open: an unclosed quote, a quote that a later row closes, a row with fewer or more cells than the header, a line break in any cell (card D-003).
- Cells filled in that the row's kind (`construction.csv`) or action (`moves.csv`) does not use.
- A second `move` of one item in one phase.
- Repeated room ids, equipment numbers, fixed ids and construction ids; a built item with a panel's id; a built item or partition with a fixed item's id; a fixed or built item's id beginning with `#`.
- Two partitions in one room; a partition outside its room.
- A filled `ehs.csv` panel working width or egress lane width whose source is not the authority's.
- A room outline or an opening with no size; superscript digits in a number.
- The fit check, and so the measure list, refuses a register with a repeated room, equipment number or fixed id, or a `#` fixed id, when it was not read by the reader.

Not in this change: groups 2, 3 and 4 of the card.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `facility-register`: refuses damaged CSV, repeated rows and ids, `#` ids, shapes with no size, superscript numbers and an unattributed panel width.
- `layout-phases`: refuses unused cells, a second move, colliding ids, bad partitions and an unattributed lane width.
- `fit-check`: refuses a register whose ids would lose or swap a value.
- `measure-list`: today's values come from a register with unique ids; a superscript in an id no longer stops the ranking.
- `phase-reports`: a superscript in a name no longer stops the ranking.
- `egress-exits`: the lane width is attributed when read, and a `#` fixed id no longer reaches the gates from a file.

## Impact

`python/facility_pack/`: `register.py`, `layout.py`, `check_fit.py`, `check_layout.py` (one sort helper), the `measure_list.py` docstring; `tests/`; `README.md`. Every caller argument and return value is unchanged. A project that pins the pack may find that its files are refused; camdi-lab's data has been looked at only for line breaks (card D-003).
