"""The register: rooms, openings, equipment and fixed items of a facility, read from CSV files.

Every dimension is a Dim: its value, its basis (measured, spec or estimated) and its source. Plan positions are
feet in the facility's frame: x east, y north, from its origin.
Equipment and fixed items are placed by their centre, with rotation 0 or 90 degrees; at 0 the width W runs
along x and the depth D along y. A malformed row stops the read with its file, row and column named. So does a CSV
file that `_table` finds damaged; a fault the CSV parser finds has no column. One room, equipment number or fixed id
has one row, no fixed id begins with "#", the mark of equipment, and no room outline or opening is without a size.

Every number is finite, every size is at least MIN_SIZE and no body is below the floor, so no zero, negative or
non-finite value empties a zone or a body; an electrical panel has a clear zone at least as deep and as wide as the
panel rules ask, and the safety authority's width is read from ehs.csv, where its source says it is the authority's.

The rooms, the panel rules, the test of which items need a clear zone, the authority and the head-height check's
citation are the caller's: `read_register` takes them, and none has a default.

CORRIDOR and EXTERIOR are the ids openings.csv gives the corridor and the exterior.
"""
import csv
import datetime
import math
import os
import re
import sys
from dataclasses import dataclass, field

BASES = ("measured", "spec", "estimated")
SHAPES = ("box", "round")
SIDES = ("N", "S", "E", "W", "")
CORRIDOR, EXTERIOR = "outside", "exterior"    # the ids openings.csv gives the corridor and the exterior
COLUMNS = {
    "rooms.csv": ["room", "outline", "outline_basis", "outline_source", "height_ft", "height_basis",
                  "height_source", "ceiling"],
    "openings.csv": ["id", "room_a", "room_b", "x1", "y1", "x2", "y2", "clear_width_ft", "kind", "exit", "basis",
                     "source"],
    "equipment.csv": ["number", "name", "room", "shape", "x_ft", "y_ft", "rot_deg", "w_ft", "d_ft", "h_ft",
                      "footprint_basis", "footprint_source", "position_basis", "position_source", "height_basis",
                      "height_source", "utilities"],
    "fixed.csv": ["id", "kind", "label", "room", "shape", "x_ft", "y_ft", "w_ft", "d_ft", "h_ft", "z_ft",
                  "position_basis", "position_source", "clear_side", "clear_depth_ft", "clear_basis", "clear_source",
                  "clear_width_ft", "clear_width_basis", "clear_width_source"],
}
EHS_COLUMNS = ["figure", "value_ft", "source", "por_ref", "note"]
PANEL_WIDTH_FIGURE = "panel_working_width"
# The free depth in front of an exit.
EXIT_DEPTH_FIGURE = "exit_front_depth"
EHS_FIGURES = ("egress_lane_width", PANEL_WIDTH_FIGURE, EXIT_DEPTH_FIGURE)    # one row each in ehs.csv
FULL_DATE = re.compile(r"(?<!\d)\d{4}-\d{2}-\d{2}(?!\d)")
PLACEHOLDER_WORDS = ("tbd", "assumption", "estimate")    # words of a placeholder or a seat's own figure
# A "source" that may be the tail of a number split at a decimal comma: it begins with a digit and not a full date.
SPLIT_TAIL = re.compile(r"(?!\d{4}-\d{2}-\d{2}(?!\d))\d")
# Optional columns: a file may lack them (read as blank), and a blank is "not measured yet".
OPTIONAL = {
    "rooms.csv": ["head_height_ft", "head_basis", "head_source"],
    "openings.csv": ["height_ft", "height_basis", "height_source"],
    "equipment.csv": ["install_w_ft", "install_d_ft", "install_basis", "install_source"],
}
# The smallest size read, ft (0.6 in.). The gates ignore an overlap of 0.01 ft or less, so "above 0" would not do.
MIN_SIZE = 0.05
# The cells of a clear zone besides its side: none may be filled while the side is blank.
WIDTH_CELLS = ("clear_width_ft", "clear_width_basis", "clear_width_source")
ZONE_CELLS = ("clear_depth_ft", "clear_basis", "clear_source") + WIDTH_CELLS
OPENING_KINDS = ("door", "double door", "accordion door", "cased opening", "wide opening")


class RegisterError(ValueError):
    pass


@dataclass
class Dim:
    value: object
    basis: str
    source: str


@dataclass
class Room:
    room: str
    outline: list          # [(x, y), ...] in ft, closed implicitly
    outline_dim: Dim
    height: Dim
    ceiling: str
    head_height: Dim = None    # sprinkler heads above the floor, ft; None while unmeasured


@dataclass
class Opening:
    id: str
    room_a: str
    room_b: str
    p1: tuple
    p2: tuple
    clear_width: Dim
    kind: str
    exit: bool
    height: Dim = None         # clear door height, ft; None while unmeasured


@dataclass
class Equipment:
    number: int
    name: str
    room: str
    shape: str
    x: float
    y: float
    rot: int
    w: float
    d: float
    h: float
    footprint: Dim
    position: Dim
    height: Dim
    utilities: str
    install: Dim = None        # installation space the maker asks for: Dim((w, d) ft); None when none is known

    def extent(self):
        """(along x, along y) in ft at this rotation."""
        return (self.w, self.d) if self.rot == 0 else (self.d, self.w)


@dataclass
class Fixed:
    id: str
    kind: str
    label: str
    room: str
    shape: str
    x: float
    y: float
    w: float
    d: float
    h: float
    z: float
    position: Dim
    clear_side: str
    clear_depth: Dim = None
    clear_width: Dim = None    # an electrical panel's working-space width; None on every other item


@dataclass
class Register:
    rooms: list = field(default_factory=list)
    openings: list = field(default_factory=list)
    equipment: list = field(default_factory=list)
    fixed: list = field(default_factory=list)
    corridor_width: Dim = None  # corridor.csv row corridor_width, ft; None while unmeasured
    panel_working_width: Dim = None  # ehs.csv row panel_working_width, ft; None while the authority gives none

    def room(self, name):
        return next(r for r in self.rooms if r.room == name)


# A caller's argument that would switch a check off is a fault of the product, not of the register: a plain ValueError.
def _check_panel(panel):
    for name in ("depth_ft", "width_ft"):
        value = getattr(panel, name, None)
        number = isinstance(value, (int, float)) and not isinstance(value, bool)
        if not (number and 0 < value <= sys.float_info.max):    # no NaN, infinity or integer too large for a float
            raise ValueError("panel.%s must be a finite number above 0" % name)


def _is_name(value):
    return isinstance(value, str) and bool(value.strip())


def _check_rooms(rooms):
    # a string would make the room test a substring test, which accepts a blank room
    if not (isinstance(rooms, (list, tuple)) and rooms and all(_is_name(x) for x in rooms)):
        raise ValueError("rooms must be a non-empty list or tuple of room ids, not %r" % (rooms,))


def _check_authority(authority):
    name = getattr(authority, "name", None)
    if not _is_name(name):
        raise ValueError("authority.name must be a non-blank text, not %r" % (name,))


class _Row:
    error = RegisterError

    def __init__(self, fname, n, row):
        self.fname, self.n, self.row = fname, n, row

    def bad(self, col, msg):
        raise self.error("%s row %d column %s: %s" % (self.fname, self.n, col, msg))

    def text(self, col, required=True):
        v = (self.row.get(col) or "").strip()
        if required and not v:
            self.bad(col, "empty")
        return v

    def num(self, col):
        v = self.text(col)
        try:
            num = float(v)
        except ValueError:
            self.bad(col, "not a number: %r" % v)
        if not math.isfinite(num):
            self.bad(col, "not a finite number: %r" % v)
        return num

    def size(self, col):
        """A size, width, depth, thickness or height of a room or body, ft."""
        num = self.num(col)
        if num < MIN_SIZE:
            self.bad(col, "must be at least %g ft (0.6 in.), not %s" % (MIN_SIZE, self.text(col)))
        return num

    def above_floor(self, col):
        num = self.num(col)
        if num < 0:
            self.bad(col, "a height above the floor must be 0 or above, not %s" % self.text(col))
        return num

    def zone(self, kind, label, panel, needs_zone):
        """(clear_side, the clear depth as a Dim or None, a panel's width as a Dim or None) of a fixed item. An item
        `needs_zone(kind, label)` accepts must have a zone, and is held to the panel rules."""
        side = self.choice("clear_side", SIDES)
        needed = needs_zone(kind, label)
        if needed is not True and needed is not False:
            raise ValueError("needs_zone(%r, %r) must answer True or False, not %r" % (kind, label, needed))
        if side:
            depth = self.dim(self.size("clear_depth_ft"), "clear_basis", "clear_source")
            if not needed:
                for col in WIDTH_CELLS:
                    if self.text(col, required=False):
                        self.bad(col, "filled, but only an electrical panel has a working-space width")
                return side, depth, None
            if depth.value < panel.depth_ft:
                self.bad("clear_depth_ft", "a panel's clear depth must be at least %g ft (%g in., %s), not %s"
                         % (panel.depth_ft, panel.depth_ft * 12, panel.section, self.text("clear_depth_ft")))
            width = self.dim(self.size("clear_width_ft"), "clear_width_basis", "clear_width_source")
            if width.value < panel.width_ft:
                self.bad("clear_width_ft", "a panel's working-space width must be at least %g ft (%g in.), not %s"
                         % (panel.width_ft, panel.width_ft * 12, self.text("clear_width_ft")))
            return side, depth, width
        for col in ZONE_CELLS:
            if self.text(col, required=False):
                self.bad("clear_side", "empty, but %s is filled" % col)
        if needed:
            self.bad("clear_side", "empty, but an electrical panel needs a clear zone (%s)" % panel.section)
        return side, None, None

    def ehs_figure(self, authority):
        """The authority's figure of an ehs.csv row: Dim(value in ft, its name, source), or None while it is TBD. A
        source that begins with a number other than a full date (a decimal comma reads 3,5 as 3 ft with a source that
        begins "5"), or a source with no value, is refused, so a figure the authority gave is not narrowed or dropped
        unsaid. So is a value whose source does not say it is the authority's (`_from_authority`), so that no unattributed
        value of ehs.csv stands for the register's width or decides a gate."""
        if not self.text("value_ft", required=False):
            if self.text("source", required=False):
                self.bad("value_ft", "empty, but source is filled")
            return None
        source = self.text("source")
        if SPLIT_TAIL.match(source):
            self.bad("source", "%r begins with a number: is value_ft written with a decimal comma? If not, begin the "
                     "source with %s and give the full date, e.g. %s; a code such as %s goes after them"
                     % (source, authority.name, authority.attribution_example, authority.code_example))
        if not _from_authority(source, authority.name):
            self.bad("source", "%r does not attribute %s to %s: begin it with %s, give the full date and leave out %s, "
                     "e.g. %s" % (source, self.text("figure"), authority.name, authority.name,
                                  ", ".join(PLACEHOLDER_WORDS), authority.attribution_example))
        return Dim(self.size("value_ft"), authority.name, source)

    def choice(self, col, allowed):
        v = self.text(col, required="" not in allowed)
        if v not in allowed:
            self.bad(col, "%r is not one of %s" % (v, ", ".join(a for a in allowed if a)))
        return v

    def dim(self, value, basis_col, source_col):
        return Dim(value, self.choice(basis_col, BASES), self.text(source_col))

    def optional_dim(self, value_col, basis_col, source_col):
        """A value that is blank until measured: None when value, basis and source are all blank; otherwise a Dim
        that needs all three (a value with no basis or source, or a basis or source with no value, is refused)."""
        value = self.text(value_col, required=False)
        if not value:
            for col in (basis_col, source_col):
                if self.text(col, required=False):
                    self.bad(value_col, "empty, but %s is filled" % col)
            return None
        return self.dim(self.size(value_col), basis_col, source_col)


def _is_date(text):
    try:
        datetime.date.fromisoformat(text)
    except ValueError:
        return False
    return True


def _from_authority(source, name):
    """Whether `source` says the figure is the authority's: it begins with `name`, holds a full date and has none of
    the words of a placeholder or an estimate. Naming the authority is not enough: a placeholder names it too, as TBD."""
    return (re.match(re.escape(name) + r"(?!\w)", source) is not None
            and any(_is_date(d) for d in FULL_DATE.findall(source))
            and not any(w in source.lower() for w in PLACEHOLDER_WORDS))


def _line_break(text):
    return "\n" in text or "\r" in text


def _table(lines, fname, row_class, columns):
    """(header, rows) of one CSV file, each row a `row_class` numbered from 2. The first line is the header, blank or not,
    and blank lines after it are skipped. A file that
    lacks one of `columns` is refused, and so is one with these signs of damage, which could otherwise read with rows or
    cells lost: a quoted cell left open or with text after its closing quote, a header cell with a line break, a row
    whose cell count is not the header's, and a cell with both a line break and as many commas as a whole row has
    between its cells (a quote closed in a later row, in the same column, keeps the count)."""
    records = []
    try:
        for cells in csv.reader(lines, strict=True):
            if cells or not records:    # the first record is the header, blank or not
                records.append(cells)
    except csv.Error as e:
        raise row_class.error("%s row %d: damaged CSV (%s): is a quote left open, or text after a closing one?"
                              % (fname, len(records) + 1, e)) from None
    header = records[0] if records else []
    for i, name in enumerate(header):
        if _line_break(name):
            raise row_class.error("%s row 1 column %d: the column name %r holds a line break: is a quote left open?"
                                  % (fname, i + 1, name[:40]))
    missing = [c for c in columns if c not in header]
    if missing:
        raise row_class.error("%s: missing column %s" % (fname, missing[0]))
    names = [name or str(i + 1) for i, name in enumerate(header)]    # a column with no name goes by its number
    rows = []
    for n, cells in enumerate(records[1:], 2):
        row = row_class(fname, n, dict(zip(header, cells)))
        if len(cells) > len(header):
            row.bad(names[-1], "more cells than the header: a comma too many, or a text with a comma not quoted")
        if len(cells) < len(header):
            row.bad(names[len(cells)], "the row ends before this column: it has %d cells, the header %d"
                    % (len(cells), len(header)))
        for name, value in zip(names, cells):
            if _line_break(value) and value.count(",") >= len(header) - 1:
                row.bad(name, "a line break and %d commas in one cell, as when a quote runs on into a later row: "
                        "remove the line break" % value.count(","))
        rows.append(row)
    return header, rows


def _read(folder, fname, row_class, columns):
    with open(os.path.join(folder, fname), newline="", encoding="utf-8") as f:
        return _table(f, fname, row_class, columns)


def _rows(folder, fname):
    header, rows = _read(folder, fname, _Row, COLUMNS[fname])
    present = [c for c in OPTIONAL.get(fname, []) if c in header]
    if present and len(present) != len(OPTIONAL[fname]):
        raise RegisterError("%s: missing column %s" % (fname, next(c for c in OPTIONAL[fname] if c not in present)))
    return rows


def _outline(r):
    text = r.text("outline")
    try:
        pts = [tuple(float(v) for v in p.split()) for p in text.split(";")]
    except ValueError:
        r.bad("outline", "points must be 'x y; x y; ...'")
    if len(pts) < 3 or any(len(p) != 2 for p in pts):
        r.bad("outline", "a closed outline needs at least three 'x y' points")
    if not all(math.isfinite(v) for p in pts for v in p):
        r.bad("outline", "every point must be finite")
    if _no_size(pts):
        r.bad("outline", "the outline has no size: its area divided by its longest distance is below %g ft"
              % MIN_SIZE)
    return pts


def _no_size(pts):
    """Whether the closed outline's net (signed) area, divided by the greatest distance between two of its points, is below
    MIN_SIZE. Points on one line enclose nothing, and an outline that crosses itself counts its net area."""
    longest = max(math.dist(a, b) for a in pts for b in pts)
    if not longest:
        return True
    ax, ay = pts[0]                           # measured from the first point, so a far origin loses no digits
    rel = [(x - ax, y - ay) for x, y in pts]
    twice = sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(rel, rel[1:] + rel[:1]))
    # the margin is for float noise; `not >=` also refuses the NaN that an overflowing product gives
    return not abs(twice) / 2 / longest >= MIN_SIZE - 1e-9


def _install(r):
    """The installation space of an equipment row: Dim((w, d), ...) or None; half a space is refused."""
    w, d = r.text("install_w_ft", required=False), r.text("install_d_ft", required=False)
    if bool(w) != bool(d):
        r.bad("install_d_ft" if w else "install_w_ft", "empty, but %s is filled (an installation space needs both)"
              % ("install_w_ft" if w else "install_d_ft"))
    if not w:
        for col in ("install_basis", "install_source"):
            if r.text(col, required=False):
                r.bad("install_w_ft", "empty, but %s is filled" % col)
        return None
    wd = r.optional_dim("install_w_ft", "install_basis", "install_source")
    dd = r.optional_dim("install_d_ft", "install_basis", "install_source")
    return Dim((wd.value, dd.value), wd.basis, wd.source)


def read_corridor(folder):
    """corridor.csv row corridor_width: Dim(value in ft, basis, source), or None while unmeasured. The file
    may be absent (read as blank); a row of any other figure is refused."""
    if not os.path.exists(os.path.join(folder, "corridor.csv")):
        return None
    rows = _read(folder, "corridor.csv", _Row, ["figure", "value_ft", "basis", "source", "note"])[1]
    found = None
    for n, r in enumerate(rows):
        if r.text("figure") != "corridor_width":
            r.bad("figure", "%r is not a figure of the corridor (corridor_width)" % r.text("figure"))
        if n:
            r.bad("figure", "a second row for corridor_width (one figure, one row)")
        found = r.optional_dim("value_ft", "basis", "source")
    if not rows:
        raise RegisterError("corridor.csv: no row for corridor_width (leave its value blank while it is unmeasured)")
    return found


def read_panel_width(folder, authority):
    """ehs.csv row panel_working_width, or None while the authority gives none (TBD). A missing file or row
    reads as blank here, so the fit check reads a register without the layout's files; a layout read has to require
    each figure's row and check the other figures' values."""
    _check_authority(authority)
    if not os.path.exists(os.path.join(folder, "ehs.csv")):
        return None
    rows = _read(folder, "ehs.csv", _Row, EHS_COLUMNS)[1]
    for r in rows:    # a misspelled figure that carries something is not read past as TBD
        if r.text("figure", required=False) not in EHS_FIGURES and \
                (r.text("value_ft", required=False) or r.text("source", required=False)):
            r.bad("figure", "%r is not one of %s" % (r.text("figure", required=False), ", ".join(EHS_FIGURES)))
    found = [r for r in rows if r.text("figure", required=False) == PANEL_WIDTH_FIGURE]
    if len(found) > 1:
        found[1].bad("figure", "%s is given twice" % PANEL_WIDTH_FIGURE)
    return found[0].ehs_figure(authority) if found else None


def read_register(folder, rooms, panel, needs_zone, authority, head_rule):
    """The register in `folder`. `rooms` are the room ids it may name; `panel` gives the least clear depth_ft and
    width_ft of an electrical panel's zone and the section that asks for them; `needs_zone(kind, label)` says whether a
    fixed item is one that must have that zone; `authority` gives the safety authority's name and the example texts of
    its messages; `head_rule` cites the rule behind the head-height check, at the end of its message. An argument that
    would switch a check off raises ValueError."""
    _check_rooms(rooms)
    _check_panel(panel)
    _check_authority(authority)
    reg = Register()
    for r in _rows(folder, "rooms.csv"):
        name = r.choice("room", rooms)
        if any(x.room == name for x in reg.rooms):
            r.bad("room", "%s is given twice" % name)
        outline = _outline(r)
        reg.rooms.append(Room(name, outline, r.dim(outline, "outline_basis", "outline_source"),
                              r.dim(r.size("height_ft"), "height_basis", "height_source"), r.text("ceiling"),
                              r.optional_dim("head_height_ft", "head_basis", "head_source")))
    for x in reg.rooms:
        if x.head_height is not None and x.head_height.value > x.height.value:
            raise RegisterError("rooms.csv: %s head_height_ft %g is above its ceiling height %g; a head height can "
                                "only tighten the sprinkler gate (%s), so measure the ceiling too and enter "
                                "both" % (x.room, x.head_height.value, x.height.value, head_rule))
    known = {x.room for x in reg.rooms}
    places = known | {"outside", "exterior"}
    for r in _rows(folder, "openings.csv"):
        if any(o.id == r.text("id") for o in reg.openings):
            r.bad("id", "%s is given twice" % r.text("id"))
        oid, room_a = r.text("id"), r.choice("room_a", tuple(sorted(known)))
        room_b = r.choice("room_b", tuple(sorted(places)))
        p1, p2 = (r.num("x1"), r.num("y1")), (r.num("x2"), r.num("y2"))
        if round(math.dist(p1, p2), 6) < MIN_SIZE:
            r.bad("x2", "the opening has no size: its ends must be at least %g ft (0.6 in.) apart" % MIN_SIZE)
        reg.openings.append(Opening(
            oid, room_a, room_b, p1, p2,
            r.dim(r.size("clear_width_ft"), "basis", "source"), r.choice("kind", OPENING_KINDS),
            r.choice("exit", ("yes", "no")) == "yes", r.optional_dim("height_ft", "height_basis", "height_source")))
    for r in _rows(folder, "equipment.csv"):
        num = r.text("number")
        if not num.isdecimal():    # isdigit() also passes a superscript or circled digit, which int() cannot read
            r.bad("number", "not a whole number: %r" % num)
        if any(e.number == int(num) for e in reg.equipment):
            r.bad("number", "item #%d is given twice" % int(num))
        rot = r.num("rot_deg")
        if rot not in (0, 90):
            r.bad("rot_deg", "rotation must be 0 or 90, not %g" % rot)
        w, d, h = r.size("w_ft"), r.size("d_ft"), r.size("h_ft")
        reg.equipment.append(Equipment(
            int(num), r.text("name"), r.choice("room", tuple(sorted(known))), r.choice("shape", SHAPES),
            r.num("x_ft"), r.num("y_ft"), int(rot), w, d, h, r.dim((w, d), "footprint_basis", "footprint_source"),
            r.dim((r.num("x_ft"), r.num("y_ft")), "position_basis", "position_source"),
            r.dim(h, "height_basis", "height_source"), r.text("utilities", required=False), _install(r)))
    for r in _rows(folder, "fixed.csv"):
        kind, label = r.text("kind"), r.text("label", required=False)
        side, clear, width = r.zone(kind, label, panel, needs_zone)
        fid = r.text("id")
        if fid.startswith("#"):
            r.bad("id", "%s begins with #, the mark of equipment" % fid)
        if any(f.id == fid for f in reg.fixed):
            r.bad("id", "%s is given twice" % fid)
        reg.fixed.append(Fixed(
            fid, kind, label, r.choice("room", tuple(sorted(known))),
            r.choice("shape", SHAPES), r.num("x_ft"), r.num("y_ft"), r.size("w_ft"), r.size("d_ft"), r.size("h_ft"),
            r.above_floor("z_ft"), r.dim((r.num("x_ft"), r.num("y_ft")), "position_basis", "position_source"), side,
            clear, width))
    reg.corridor_width = read_corridor(folder)
    reg.panel_working_width = read_panel_width(folder, authority)
    return reg
