"""A made-up layout beside the made-up register of tests/rooms.py: moves, construction items and gate figures."""
from facility_pack import layout, register

from tests import rooms as made_up

PHASES = (0, 1, 2, 3)
UNDECIDED = {2: "keep the drum?"}
RULES = {"lane_doors": ("D1", "D2"), "passage_room": "STORE", "lane_room": "BAY", "passage_walls": ("BAY", "STORE"),
         "headroom_ft": 6.25, "scale": 0.07, "sprinkler_clear_ft": 1.25}


def needs_zone(kind, label):
    """A built item reaches the classification with the kind `fixed`, so a panel is known by its label."""
    return "breaker" in kind or label.startswith("BB-")


def _columns(name, values):
    return dict(dict.fromkeys(layout.COLUMNS[name], ""), **values)


def move(**cells):
    """A row of moves.csv: item 1 to STORE in Phase 1, changed by `cells`."""
    return _columns("moves.csv", dict({"number": "1", "phase": "1", "action": "move", "to_room": "STORE",
                                       "x_ft": "38", "y_ft": "13", "rot_deg": "0", "position_basis": "estimated",
                                       "position_source": "sketch", "por_ref": "P-1"}, **cells))


def gone(number="2", phase="3"):
    return _columns("moves.csv", {"number": number, "phase": phase, "action": "out", "por_ref": "P-2"})


def partition(**cells):
    """A partition of BAY at y = 12 ft from Phase 2."""
    return _columns("construction.csv", dict(
        {"id": "K-1", "kind": "partition", "label": "wall", "phase": "2", "room": "BAY", "x1": "0", "y1": "12",
         "x2": "31", "y2": "12", "thickness_ft": "0.4", "position_basis": "estimated", "position_source": "sketch",
         "por_ref": "P-3"}, **cells))


def built(**cells):
    """A built bench in STORE from Phase 1, with a clear zone to its west."""
    return _columns("construction.csv", dict(
        {"id": "K-2", "kind": "fixed", "label": "new bench", "phase": "1", "room": "STORE", "x_ft": "41", "y_ft": "3",
         "w_ft": "2", "d_ft": "1.5", "h_ft": "3.5", "z_ft": "0", "position_basis": "estimated",
         "position_source": "sketch", "clear_side": "W", "clear_depth_ft": "2.5", "clear_basis": "spec",
         "clear_source": "maker", "por_ref": "P-4"}, **cells))


def built_panel(**cells):
    """A built breaker board: a panel by its label, so held to the panel rules."""
    return built(**dict({"id": "K-4", "label": "BB-9", "clear_depth_ft": "4.5", "clear_width_ft": "5",
                         "clear_width_basis": "spec", "clear_width_source": "maker"}, **cells))


def utility(**cells):
    return _columns("construction.csv", dict(
        {"id": "K-3", "kind": "utility", "label": "air drop", "phase": "3", "room": "STORE", "por_ref": "P-5"},
        **cells))


def write(d, name, rows):
    made_up.write(d, name, rows, layout.COLUMNS[name])


def folder(case, moves=None, construction=None):
    """A fresh copy of the made-up register and layout in a folder removed when `case` ends."""
    d = made_up.folder(case)
    write(d, "moves.csv", [move(), gone()] if moves is None else moves)
    write(d, "construction.csv", [partition(), built(), utility()] if construction is None else construction)
    return d


def read_register(d):
    return register.read_register(d, made_up.ROOMS, made_up.PANEL, needs_zone, made_up.AUTHORITY, made_up.HEAD_RULE)


def arguments(**changed):
    """The caller's arguments of the layout reader, changed by `changed`."""
    args = {"phases": PHASES, "undecided": dict(UNDECIDED), "rules": layout.GateRules(**RULES), "panel": made_up.PANEL,
            "needs_zone": needs_zone, "authority": made_up.AUTHORITY}
    args.update(changed)
    return args


def read(d, reg=None, **changed):
    return layout.read_layout(d, reg if reg is not None else read_register(d), **arguments(**changed))


def table(d, name, changes=None, add=()):
    """Write the register's table `name` with the cells of `changes` (row number -> cells) and the rows `add`."""
    rows = [dict(r) for r in made_up.TABLES[name]]
    for n, cells in (changes or {}).items():
        rows[n].update(cells)
    made_up.write(d, name, rows + [dict(dict.fromkeys(rows[0], ""), **r) for r in add])


def door(**cells):
    """A second door of STORE, to the corridor."""
    return dict({"id": "D3", "room_a": "STORE", "room_b": "outside", "x1": "44", "y1": "6", "x2": "44", "y2": "10",
                 "clear_width_ft": "4", "kind": "door", "exit": "yes", "basis": "measured", "source": "tape",
                 "height_ft": "8", "height_basis": "measured", "height_source": "tape"}, **cells)


def high(**cells):
    """Cells that fill a door's height."""
    return dict({"height_ft": "8", "height_basis": "measured", "height_source": "tape"}, **cells)


def fixed(**cells):
    """A row of fixed.csv: an eyewash on STORE's floor, changed by `cells`."""
    return dict({"id": "E1", "kind": "eyewash", "room": "STORE", "shape": "box", "x_ft": "37", "y_ft": "8",
                 "w_ft": "1", "d_ft": "1", "h_ft": "4", "z_ft": "0", "position_basis": "measured",
                 "position_source": "tape"}, **cells)
