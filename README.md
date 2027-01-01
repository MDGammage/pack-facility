# pack-facility

## Use

The pack needs only Python's standard library. Put its `python/` folder on the import path.

| The pack gives | What it does |
|---|---|
| `facility_pack.register` | reads a register's CSV files and refuses a malformed row |
| `facility_pack.zones` | the plan geometry of clear zones |
| `facility_pack.check_fit` | equipment outside its room, overlaps and clear-zone encroachments, as records |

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
