"""A made-up register and layout with an egress lane: a passage between two rooms, then a lane room with the exit.

HALL is the passage room, between NORTH and SOUTH; LAB is the lane room. D1 joins HALL to LAB and D2 is the exit from
LAB to the exterior, both on the passage's middle line, y = 16. NORTH and SOUTH each open onto HALL.
"""
import shutil
import tempfile

from facility_pack import layout, register

from tests import layouts
from tests import rooms as made_up

ROOMS = ("NORTH", "SOUTH", "HALL", "LAB")
UNDECIDED = {2: "keep the kiln?"}
RULES = dict(layouts.RULES, lane_doors=("D1", "D2"), passage_room="HALL", lane_room="LAB",
             passage_walls=("NORTH", "SOUTH"))
OUTLINES = {"NORTH": "0 20; 30 20; 30 30; 0 30", "SOUTH": "0 0; 30 0; 30 12; 0 12",
            "HALL": "0 12; 30 12; 30 20; 0 20", "LAB": "30 0; 50 0; 50 30; 30 30"}


def room(name, outline=None):
    return {"room": name, "outline": outline or OUTLINES[name], "outline_basis": "measured", "outline_source": "tape",
            "height_ft": "10", "height_basis": "measured", "height_source": "tape", "ceiling": "open"}


def door(opening, room_a, room_b, ends, width="4", exit="no"):
    x1, y1, x2, y2 = ends
    return {"id": opening, "room_a": room_a, "room_b": room_b, "x1": str(x1), "y1": str(y1), "x2": str(x2),
            "y2": str(y2), "clear_width_ft": width, "kind": "door", "exit": exit, "basis": "measured",
            "source": "tape", "height_ft": "8", "height_basis": "measured", "height_source": "tape"}


def first_door(**cells):
    return dict(door("D1", "HALL", "LAB", (30, 14, 30, 18)), **cells)


def exit_door(**cells):
    return dict(door("D2", "LAB", "exterior", (50, 14, 50, 18), exit="yes"), **cells)


NORTH_DOOR = door("D3", "NORTH", "HALL", (10, 20, 14, 20))
SOUTH_DOOR = door("D4", "SOUTH", "HALL", (10, 12, 14, 12))


def doors(first=None, last=None):
    return [first or first_door(), last or exit_door(), NORTH_DOOR, SOUTH_DOOR]


def item(number, name, room_name, x, y):
    return {"number": str(number), "name": name, "room": room_name, "shape": "box", "x_ft": str(x), "y_ft": str(y),
            "rot_deg": "0", "w_ft": "2", "d_ft": "2", "h_ft": "4", "footprint_basis": "measured",
            "footprint_source": "tape", "position_basis": "measured", "position_source": "tape",
            "height_basis": "measured", "height_source": "tape"}


# Both stand clear of the lane until a test moves them.
ITEMS = [item(1, "press", "NORTH", 4, 26), item(2, "kiln", "SOUTH", 4, 4)]


def mounted(x, y, z, h="1", room_name="HALL", **cells):
    """A fixed item 1 ft square with its underside at z."""
    return dict({"id": "M1", "kind": "cabinet", "room": room_name, "shape": "box", "x_ft": str(x), "y_ft": str(y),
                 "w_ft": "1", "d_ft": "1", "h_ft": str(h), "z_ft": str(z), "position_basis": "measured",
                 "position_source": "tape"}, **cells)


def ehs(**values):
    """The rows of ehs.csv, each figure blank unless given as (value, source)."""
    rows = []
    for figure in register.EHS_FIGURES:
        value, source = values.get(figure, ("", ""))
        rows.append({"figure": figure, "value_ft": value, "source": source, "por_ref": "", "note": ""})
    return rows


def move(number, to_room, x, y, **cells):
    return layouts.move(number=str(number), to_room=to_room, x_ft=str(x), y_ft=str(y), **cells)


def partition(room_name, y, x1, x2, **cells):
    return layouts.partition(**dict({"room": room_name, "phase": "1", "x1": str(x1), "y1": str(y), "x2": str(x2),
                                     "y2": str(y)}, **cells))


def folder(case, openings=None, rooms=None, fixed=(), equipment=None, moves=(), construction=(), figures=None):
    """The made-up register and layout in a folder removed when `case` ends."""
    d = tempfile.mkdtemp()
    case.addCleanup(shutil.rmtree, d, True)
    made_up.write(d, "rooms.csv", [room(n) for n in ROOMS] if rooms is None else rooms)
    made_up.write(d, "openings.csv", doors() if openings is None else openings)
    made_up.write(d, "equipment.csv", ITEMS if equipment is None else equipment)
    made_up.write(d, "fixed.csv", list(fixed))
    made_up.write(d, "ehs.csv", ehs() if figures is None else figures)
    layouts.write(d, "moves.csv", list(moves))
    layouts.write(d, "construction.csv", list(construction))
    return d


def read_register(d):
    return register.read_register(d, ROOMS, made_up.PANEL, layouts.needs_zone, made_up.AUTHORITY, made_up.HEAD_RULE)


def read(d, reg=None, rules=None):
    return layout.read_layout(d, reg if reg is not None else read_register(d), layouts.PHASES, dict(UNDECIDED),
                              rules or layout.GateRules(**RULES), made_up.PANEL, layouts.needs_zone, made_up.AUTHORITY)
