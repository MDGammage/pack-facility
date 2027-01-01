# pack-facility

## Use

The pack needs only Python's standard library. Put its `python/` folder on the import path.

| The pack gives | What it does |
|---|---|
| `facility_pack.register` | reads a register's CSV files and refuses a malformed row |
| `facility_pack.zones` | the plan geometry of clear zones |
| `facility_pack.check_fit` | equipment outside its room, overlaps and clear-zone encroachments, as records |
| `facility_pack.check_register` | whether a cited source will do for a manufacturer's document, a building drawing or a measured value |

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
                             needs_zone=lambda kind, label: kind == "panel",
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
