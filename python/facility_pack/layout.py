"""The proposed layout: moves and construction items, read from moves.csv and construction.csv, and the facility after
each phase formed from them. ehs.csv holds the figures only the authority can give; each is blank (TBD) until it
gives it.

A phase state is the existing register with every move and construction item of the first phase up to phase N
applied. It holds no number of its own: footprints, heights and the rooms' outlines come from the existing register,
so a measurement made there reaches every phase. A move changes only where an item is.

From the phase its partition comes in, the partitioned room is two rooms, "<room> N" and "<room> S", cut at the
partition's centre line. Items, fixed items and openings of the room go to the half holding their centre; one
whose footprint (or door span) reaches into the wall is also listed as a conflict with the partition. For an opening
the wall counts as running on along its centre line to the room's walls, so a wall drawn short loses no cut that a
wall ending where that line meets them would list. A move made in a phase before the partition's may name the room by
its unsplit name; the item then goes to its half in the same way.

The reader refuses a row that fills a cell its kind or action does not use, a second move of an item in one phase,
a repeated construction id, a built item or partition with the id of a fixed item of the register, a built item's id
that begins with "#", a second partition of a room, a partition that does not stand in its room, and one that would
leave a side of its room in separate pieces.

The phases, the undecided items, the gates' figures, the panel rules, the test of which items need a clear zone and
the authority are the caller's: `read_layout` takes them, and none has a default.
"""
import copy
import math
import sys
from dataclasses import dataclass, field, replace

from . import register
from .check_fit import TOL
from .register import CORRIDOR, EXTERIOR, Dim, RegisterError

ACTIONS = ("move", "out")
KINDS = ("partition", "fixed", "utility")
# The cells a construction row of each kind, and an "out" move, leave blank: nothing reads them, so a filled one says
# the row is not what its kind or action makes it. A partition's and a utility's clear-zone cells are refused apart.
_BOX_CELLS = ("x_ft", "y_ft", "w_ft", "d_ft", "h_ft", "z_ft")
_LINE_CELLS = ("x1", "y1", "x2", "y2", "thickness_ft")
_POSITION_CELLS = ("position_basis", "position_source")
UNUSED_CELLS = {"partition": _BOX_CELLS, "fixed": _LINE_CELLS,
                "utility": _BOX_CELLS + _LINE_CELLS + _POSITION_CELLS}
UNUSED_OUT_CELLS = ("to_room", "x_ft", "y_ft", "rot_deg") + _POSITION_CELLS
COLUMNS = {
    "moves.csv": ["number", "phase", "action", "to_room", "x_ft", "y_ft", "rot_deg", "position_basis",
                  "position_source", "por_ref", "note"],
    "construction.csv": ["id", "kind", "label", "phase", "room", "x1", "y1", "x2", "y2", "thickness_ft", "x_ft",
                         "y_ft", "w_ft", "d_ft", "h_ft", "z_ft", "position_basis", "position_source", "clear_side",
                         "clear_depth_ft", "clear_basis", "clear_source", "por_ref", "until_phase", "clear_width_ft",
                         "clear_width_basis", "clear_width_source"],
    "ehs.csv": register.EHS_COLUMNS,
}
# The figures the authority gives, one row each in ehs.csv. A blank value is TBD and the gate that uses it runs on
# its stated stand-in; a value given needs its source (who said it, when, where).
EHS_FIGURES = register.EHS_FIGURES


_NOISE = 1e-9            # ft: float noise, no figure of a room


class LayoutError(RegisterError):
    pass


@dataclass
class Move:
    number: int
    phase: int
    action: str
    to_room: str
    x: float
    y: float
    rot: int
    position: Dim          # None for an item leaving the suite
    por_ref: str
    note: str


@dataclass
class Construction:
    id: str
    kind: str
    label: str
    phase: int
    room: str
    line: tuple            # ((x1, y1), (x2, y2)) for a partition, else None
    thickness: float
    box: tuple             # (x, y, w, d, h, z) for a fixed item, else None
    position: Dim          # None for an unplaced utility
    clear_side: str
    clear_depth: Dim
    por_ref: str
    until_phase: int = None   # the last phase an interim item stands in; None for an item that stays
    clear_width: Dim = None   # a built panel's working-space width


@dataclass(frozen=True)
class GateRules:
    """The figures the layout gates are given; none has a default."""
    lane_doors: tuple           # the egress lane's two door ids, in route order
    passage_room: str           # the room of the lane's first leg
    lane_room: str              # the room of its second leg, which ends at the exit
    passage_walls: tuple        # the rooms north and south of the passage
    headroom_ft: float          # a body with any part below it can stand in a way out
    scale: float                # the uncertainty of a dimension scaled from a drawing, as a fraction
    sprinkler_clear_ft: float   # the clear depth below the sprinkler heads


@dataclass
class Layout:
    phases: tuple          # the phases it was read with; the gates report on each
    undecided: dict        # item number -> the question it waits on, as the gates say it
    rules: GateRules
    moves: list = field(default_factory=list)
    construction: list = field(default_factory=list)
    ehs: dict = field(default_factory=dict)   # figure -> Dim(value_ft, the authority, source), or None while TBD


@dataclass
class Conflict:
    what: str              # an item ("#" and its number), a fixed item or an opening
    partition: str         # the construction id
    room: str              # the half it was given
    opening: bool = False  # `what` is an opening: an item or a fixed item may be spelled the same


@dataclass
class State:
    phase: int
    register: register.Register
    construction: list     # the construction items in by this phase, in file order
    out: list              # numbers that have left the suite by this phase
    split: dict            # partitioned room -> (north half, south half)
    partition_conflicts: list


class _Row(register._Row):
    error = LayoutError

    def unused(self, cols, what):
        for col in cols:
            if self.text(col, required=False):
                self.bad(col, "%s does not use this cell: leave it blank, or correct the row's %s"
                         % (what, "action" if self.fname == "moves.csv" else "kind"))

    def phase(self, phases):
        v = self.text("phase")
        if v not in tuple(str(p) for p in phases):
            self.bad("phase", "%r is not a phase %d-%d" % (v, phases[0], phases[-1]))
        return int(v)

    def until_phase(self, kind, phases):
        """The last phase an interim item stands in, or None for an item that stays (blank). A partition may not
        have one: taking the wall down would have to rejoin the room's halves."""
        v = self.text("until_phase", required=False)
        if not v:
            return None
        if v not in tuple(str(p) for p in phases):
            self.bad("until_phase", "%r is not a phase %d-%d" % (v, phases[0], phases[-1]))
        item, first, last = self.text("id"), self.phase(phases), int(v)
        if kind == "partition":
            self.bad("until_phase", "%s is a partition and stays once it is in; it cannot have a last phase "
                                    "(Phase %d)" % (item, last))
        if last < first:
            self.bad("until_phase", "%s comes in in Phase %d, so its last phase cannot be Phase %d"
                     % (item, first, last))
        return last


def _rows(folder, fname):
    return register._read(folder, fname, _Row, COLUMNS[fname])[1]


# A caller's argument that would switch a check off is a fault of the product, not of the layout's files: a plain
# ValueError.
def _is_number(value):
    # no NaN, infinity or integer too large for a float
    return isinstance(value, (int, float)) and not isinstance(value, bool) and 0 < value <= sys.float_info.max


def _check_phases(phases):
    # `type`, not ==: False, True and 1.0 compare equal to the integers they stand beside
    if not (isinstance(phases, (list, tuple)) and phases
            and all(type(p) is int and p == i for i, p in enumerate(phases))):
        raise ValueError("phases must be a non-empty list or tuple of integers 0, 1, 2, ..., not %r" % (phases,))


def _check_undecided(undecided):
    if not (isinstance(undecided, dict)
            and all(type(n) is int and register._is_name(q) for n, q in undecided.items())):
        raise ValueError("undecided must be a dict of item numbers to non-blank questions, not %r" % (undecided,))


def _check_rules(rules):
    scale = getattr(rules, "scale", None)
    if not (_is_number(scale) and scale < 1):
        raise ValueError("rules.scale must be a finite number above 0 and below 1, not %r" % (scale,))
    for name in ("headroom_ft", "sprinkler_clear_ft"):
        value = getattr(rules, name, None)
        if not _is_number(value):
            raise ValueError("rules.%s must be a finite number above 0, not %r" % (name, value))
    for name in ("lane_doors", "passage_walls"):
        value = getattr(rules, name, None)
        if not (isinstance(value, (list, tuple)) and len(value) == 2 and all(register._is_name(v) for v in value)
                and value[0] != value[1]):
            raise ValueError("rules.%s must be a list or tuple of two different non-blank texts, not %r"
                             % (name, value))
    for name in ("passage_room", "lane_room"):
        value = getattr(rules, name, None)
        if not register._is_name(value):
            raise ValueError("rules.%s must be a non-blank text, not %r" % (name, value))
    # One room for both legs would give the passage leg the lane room's bodies and never look in the passage.
    if rules.passage_room == rules.lane_room:
        raise ValueError("rules.passage_room and rules.lane_room must be two different rooms, not %r for both"
                         % (rules.lane_room,))


def halves(room):
    return room + " N", room + " S"


def read_layout(folder, reg, phases, undecided, rules, panel, needs_zone, authority):
    """Read moves.csv, construction.csv and ehs.csv beside the register in `folder`, checked against `reg`.

    `phases` are the phases a row may name: 0, 1, 2 and so on, the last the one by which a layout must be done.
    `undecided` maps an item's number to the question it waits on. `rules` are the gates' figures (GateRules).
    The layout carries all three, as given, to the gates.
    `panel` and `needs_zone` say which built items need a clear zone and hold it to its limits; `authority` is who
    gives the figures of ehs.csv. An argument that would switch a check off raises ValueError, before any file is
    read.

    Two things are not checked, and are the caller's to hold:
    - `needs_zone` is asked about a built item with the kind "fixed", so it must know a panel by its label. One that
      reads only the kind accepts a built panel with no clear zone;
    - `reg` must be read from the same folder, with the same authority. The conflict gate takes the panel's working
      width from `reg`, so a register read before that figure was entered does not use it."""
    _check_phases(phases)
    _check_undecided(undecided)
    _check_rules(rules)
    register._check_panel(panel)
    register._check_authority(authority)
    lay = Layout(phases, undecided, rules)
    # The door paths know a place by its id alone: two under one id would let a move between them go unjudged.
    rooms = set()
    for x in reg.rooms:
        if x.room in (CORRIDOR, EXTERIOR):
            raise LayoutError("rooms.csv: room %s has the id openings.csv gives the corridor or the exterior" % x.room)
        if x.room in rooms:
            raise LayoutError("rooms.csv: room %s is given twice, so the room meant is not known" % x.room)
        rooms.add(x.room)
    # The door paths list the corridor's width beside the openings' by id, and would take one for the other.
    if any(o.id == "corridor" for o in reg.openings):
        raise LayoutError("openings.csv: opening corridor has the id the door paths give the corridor")
    # An opening from a room to itself leads nowhere, yet would pass as that room's exit.
    for o in reg.openings:
        if o.room_a == o.room_b:
            raise LayoutError("openings.csv: opening %s has room %s on both its sides, so it leads nowhere"
                              % (o.id, o.room_a))
    taken = {str(f.id).strip() for f in reg.fixed}    # the ids of fixed.csv
    ids, partitioned = set(), set()
    crows = _rows(folder, "construction.csv")
    split = {r.text("room") for r in crows if r.text("kind") == "partition"}
    places = tuple(sorted(rooms | {h for s in split for h in halves(s)}))
    for r in crows:
        kind = r.choice("kind", KINDS)
        line = box = position = clear = width = None
        thickness = 0.0
        side = ""
        # Only a built item has a zone, and only it must have a label: the label is what says it is a panel.
        label = r.text("label", required=kind == "fixed")
        r.unused(UNUSED_CELLS[kind], "a %s row" % kind)
        # The conflicts, the measure list and a report's lookups go by id, and would take one item for another.
        ident = r.text("id")
        if ident in ids:
            r.bad("id", "%s is given twice" % ident)
        ids.add(ident)
        if kind != "utility" and ident in taken:
            r.bad("id", "%s is the id of an item of fixed.csv" % ident)
        if kind == "fixed" and ident.startswith("#"):
            r.bad("id", "%s begins with #, the mark of equipment" % ident)
        if kind != "fixed":
            for col in ("clear_side",) + register.ZONE_CELLS:
                if r.text(col, required=False):
                    r.bad("clear_side", "a %s row has no clear zone, but %s is filled" % (kind, col))
        if kind == "partition":
            room = r.choice("room", tuple(sorted(rooms)))
            if room in partitioned:
                r.bad("room", "%s has a partition already, and a room takes one" % room)
            partitioned.add(room)
            # Two rooms under one id would let a move between them pass for a move within one.
            for half in halves(room):
                if half in rooms:
                    r.bad("room", "partitioning %s would make a room %s, which rooms.csv already has" % (room, half))
            line = ((r.num("x1"), r.num("y1")), (r.num("x2"), r.num("y2")))
            if line[0][1] != line[1][1]:
                r.bad("y2", "a partition must run east-west (y1 = y2)")
            if round(abs(line[1][0] - line[0][0]), 6) < register.MIN_SIZE:
                r.bad("x2", "a partition must be at least %g ft (0.6 in.) long" % register.MIN_SIZE)
            if not _stands_in(line, reg.room(room).outline):
                r.bad("room", "the partition does not stand in %s: no piece of it longer than %g ft is inside the "
                      "room and more than %g ft from every wall" % (room, TOL, TOL))
            thickness = r.size("thickness_ft")
            if not _sides_in_one_piece(line[0][1], thickness, reg.room(room).outline):
                r.bad("room", "the partition would leave a side of %s in separate pieces: its centre line runs through "
                      "the room in more than one piece, or the floor beyond a face of the wall is in more than one. A "
                      "partial wall meant this way is refused too: draw the wall where each side of the room stays in "
                      "one piece" % room)
            position = r.dim(line, "position_basis", "position_source")
        else:
            room = r.choice("room", places)
        if kind == "fixed":
            box = (r.num("x_ft"), r.num("y_ft"), r.size("w_ft"), r.size("d_ft"), r.size("h_ft"),
                   r.above_floor("z_ft"))
            position = r.dim(box[:2], "position_basis", "position_source")
            side, clear, width = r.zone(kind, label, panel, needs_zone)
        lay.construction.append(Construction(
            ident, kind, label, r.phase(phases), room, line, thickness, box, position,
            side, clear, r.text("por_ref"), r.until_phase(kind, phases), width))
    numbers = {e.number for e in reg.equipment}
    moved = set()
    for r in _rows(folder, "moves.csv"):
        num = r.text("number")
        if not num.isdecimal() or int(num) not in numbers:    # isdigit() passes digits int() cannot read
            r.bad("number", "no item #%s in equipment.csv" % num)
        # The state moves the first item of a number and the door path measures the last.
        if sum(e.number == int(num) for e in reg.equipment) > 1:
            r.bad("number", "equipment.csv gives #%d more than once, so the item meant is not known" % int(num))
        phase, action = r.phase(phases), r.choice("action", ACTIONS)
        to_room, x, y, rot, position = "", None, None, None, None
        if action == "out":
            r.unused(UNUSED_OUT_CELLS, "an out move")
        else:
            if (int(num), phase) in moved:
                r.bad("number", "#%d is moved twice in Phase %d, so where it goes is not known" % (int(num), phase))
            moved.add((int(num), phase))
            to_room = r.choice("to_room", places)
            x, y = r.num("x_ft"), r.num("y_ft")
            rot = r.num("rot_deg")
            if rot not in (0, 90):
                r.bad("rot_deg", "rotation must be 0 or 90, not %g" % rot)
            rot = int(rot)
            position = r.dim((x, y), "position_basis", "position_source")
        lay.moves.append(Move(int(num), phase, action, to_room, x, y, rot, position, r.text("por_ref"),
                              r.text("note", required=False)))
    lay.ehs = read_ehs_figures(folder, authority)
    return lay


def read_ehs_figures(folder, authority):
    """The figures of ehs.csv: figure -> Dim(value in ft, the authority's name, source), or None while it is TBD."""
    register._check_authority(authority)
    figures = {}
    for r in _rows(folder, "ehs.csv"):
        name = r.choice("figure", EHS_FIGURES)
        if name in figures:
            r.bad("figure", "%s is given twice" % name)
        figures[name] = r.ehs_figure(authority)
    for name in EHS_FIGURES:
        if name not in figures:
            raise LayoutError("ehs.csv: no row for %s (leave its value blank while it is TBD, %s)"
                              % (name, authority.name))
    return figures


def _near(a, b, y):
    """The (low, high) x of the line at `y` that lies within TOL of the wall from a to b, or None."""
    reach = TOL + 1e-9                  # so that float noise does not put a point drawn TOL away beyond it
    spans = []
    for px, py in (a, b):
        if abs(y - py) <= reach:
            half = math.sqrt(reach * reach - (y - py) ** 2)
            spans.append((px - half, px + half))
    length = math.dist(a, b)
    if length:
        ux, uy = (b[0] - a[0]) / length, (b[1] - a[1]) / length
        low, high = -math.inf, math.inf
        # alongside the wall: the point's projection is on it, and its distance off the wall's line is within reach
        for k, c, lo, hi in ((ux, (y - a[1]) * uy, 0.0, length), (-uy, (y - a[1]) * ux, -reach, reach)):
            if k:
                t = sorted(((lo - c) / k, (hi - c) / k))
                low, high = max(low, a[0] + t[0]), min(high, a[0] + t[1])
            elif not lo <= c <= hi:
                low, high = math.inf, -math.inf
        if low <= high:
            spans.append((low, high))
    # what is within reach of a segment is convex, so its pieces on one line join into one span
    return (min(s[0] for s in spans), max(s[1] for s in spans)) if spans else None


def _stands_in(line, outline):
    """True when a piece of the partition's centre line `line` (east-west) longer than TOL is inside `outline` and more
    than TOL from every wall."""
    y = line[0][1]
    start, end = sorted((line[0][0], line[1][0]))
    walls = list(zip(outline, outline[1:] + outline[:1]))
    clear, x = [], start                # the pieces of the line away from every wall
    for low, high in sorted(s for s in (_near(a, b, y) for a, b in walls) if s):
        clear.append((x, min(low, end)))
        x = max(x, high)
    clear.append((x, end))
    for low, high in clear:
        if high - low > TOL:            # no wall is crossed within a piece, so its middle speaks for it
            mid = (low + high) / 2
            crossed = sum(1 for a, b in walls
                          if (a[1] > y) != (b[1] > y) and mid < a[0] + (y - a[1]) / (b[1] - a[1]) * (b[0] - a[0]))
            if crossed % 2:
                return True
    return False


def _levels(outline):
    """The heights at which the walls can change their west-to-east order: each vertex's, and each height where two walls
    of an outline that crosses itself meet."""
    walls = list(zip(outline, outline[1:] + outline[:1]))
    levels = [y for _, y in outline]
    for i, ((ax, ay), (bx, by)) in enumerate(walls):
        for (cx, cy), (dx, dy) in walls[i + 1:]:
            turn = (bx - ax) * (dy - cy) - (by - ay) * (dx - cx)
            if turn:                            # parallel walls keep their order
                t = ((cx - ax) * (dy - cy) - (cy - ay) * (dx - cx)) / turn
                u = ((cx - ax) * (by - ay) - (cy - ay) * (bx - ax)) / turn
                if 0 <= t <= 1 and 0 <= u <= 1:
                    levels.append(ay + t * (by - ay))
    return levels


def _spans(outline, level, north):
    """The (low, high) x of the floor just north (or south) of y = `level`, each end read on the level."""
    beyond = [y for y in _levels(outline) if (y > level + _NOISE if north else y < level - _NOISE)]
    if not beyond:
        return []
    mid = (level + (min(beyond) if north else max(beyond))) / 2     # the walls keep their order up to here
    return [(_x_at(a, level), _x_at(b, level)) for a, b in _walls_across(outline, mid)]


def _x_at(wall, y):
    (ax, ay), (bx, by) = wall
    return ax + (y - ay) / (by - ay) * (bx - ax)


def _walls_across(outline, y):
    """The walls that cross y, which is none of _levels, in (west, east) pairs with floor between them."""
    walls = sorted((w for w in zip(outline, outline[1:] + outline[:1]) if (w[0][1] > y) != (w[1][1] > y)),
                   key=lambda w: _x_at(w, y))
    return zip(walls[::2], walls[1::2])


def _line_pieces(outline, y0):
    """The (low, high) x of each piece of the line y = y0 that runs through the inside of the room, with floor on both
    sides."""
    return [(max(a, c), min(b, d)) for a, b in _spans(outline, y0, True) for c, d in _spans(outline, y0, False)
            if min(b, d) - max(a, c) > _NOISE]


def _floor_pieces(outline, level, north):
    """How many separate pieces of floor lie north (or south) of y = `level`. Pieces that touch at a point are two."""
    if not north:
        outline, level = [(x, -y) for x, y in outline], -level
    # Cut the floor into slabs at the heights of _levels, and join the spans of neighbouring slabs that share an edge.
    levels = [level]
    for y in sorted(_levels(outline)):
        if y > levels[-1] + _NOISE:
            levels.append(y)
    pieces, under = [], []          # each piece a set of span numbers; under: (west, east, number) on the slab's top
    count = 0
    for low, high in zip(levels, levels[1:]):
        here = []
        mid = (low + high) / 2
        for a, b in _walls_across(outline, mid):
            if _x_at(b, mid) - _x_at(a, mid) <= _NOISE:
                continue                    # two walls drawn over each other have no floor between them
            joined = {count}
            west, east = _x_at(a, low), _x_at(b, low)
            for c, d, n in under:
                if min(d, east) - max(c, west) > _NOISE:
                    for piece in [p for p in pieces if n in p]:
                        pieces.remove(piece)
                        joined |= piece
            pieces.append(joined)
            here.append((_x_at(a, high), _x_at(b, high), count))
            count += 1
        under = here
    return len(pieces)


def _sides_in_one_piece(y0, thickness, outline):
    """False when a partition at y = y0 would leave a side of the room in separate pieces: its centre line runs through
    the room in more than one piece, or the floor beyond a face of the wall is in more than one."""
    return (len(_line_pieces(outline, y0)) <= 1
            and _floor_pieces(outline, y0 + thickness / 2, True) <= 1
            and _floor_pieces(outline, y0 - thickness / 2, False) <= 1)


def area(outline):
    """Plan area in SF of a closed outline (shoelace)."""
    n = len(outline)
    return abs(sum(outline[i][0] * outline[(i + 1) % n][1] - outline[(i + 1) % n][0] * outline[i][1]
                   for i in range(n))) / 2


def _clip(outline, y0, keep_north):
    """The part of `outline` north (or south) of the line y = y0 (Sutherland-Hodgman, one half-plane)."""
    def inside(p):
        return p[1] >= y0 if keep_north else p[1] <= y0

    out = []
    n = len(outline)
    for i in range(n):
        a, b = outline[i], outline[(i + 1) % n]
        if inside(a):
            out.append(a)
        if inside(a) != inside(b):
            t = (y0 - a[1]) / (b[1] - a[1])
            out.append((round(a[0] + t * (b[0] - a[0]), 6), y0))
    return out


def _reaches_wall(xs, ys, part):
    """True when the span xs x ys reaches into the partition's wall body. A door in a side wall has no extent
    along x, so the x test includes the partition's ends."""
    (x1, y0), (x2, _) = part.line
    lo, hi = y0 - part.thickness / 2, y0 + part.thickness / 2
    return xs[0] <= max(x1, x2) and xs[1] >= min(x1, x2) and ys[0] < hi and ys[1] > lo


def _run_on(part, outline):
    """The partition with its wall also run on along its centre line to the room's walls, TOL beyond them: to both
    ends of the stretch of that line, through or along the floor of `outline` (the room before the split), that holds
    the line's way through the room."""
    (x1, y), (x2, _) = part.line
    stretches = []                  # of the line with floor north or south of it, touching ones joined
    for low, high in sorted(_spans(outline, y, True) + _spans(outline, y, False)):
        if stretches and low <= stretches[-1][1] + _NOISE:
            stretches[-1][1] = max(stretches[-1][1], high)
        else:
            stretches.append([low, high])
    reach = TOL + _NOISE
    ends = [x1, x2]
    for low, high in stretches:
        if any(low <= a and b <= high for a, b in _line_pieces(outline, y)):
            ends += [low - reach, high + reach]
    return replace(part, line=((min(ends), y), (max(ends), y)))


def _span(x, y, ex, ey):
    return (x - ex / 2, x + ex / 2), (y - ey / 2, y + ey / 2)


def state(reg, lay, phase):
    """The facility after `phase`: the register with every move and construction item of phases 0 to `phase` applied.
    An interim construction item is held only up to its last phase (`until_phase`)."""
    reg = copy.deepcopy(reg)
    cons = [c for c in lay.construction
            if c.phase <= phase and (c.until_phase is None or phase <= c.until_phase)]
    split, conflicts, opening_conflicts = {}, [], []

    for part in (c for c in cons if c.kind == "partition"):
        old = reg.room(part.room)
        north, south = halves(part.room)
        y0 = part.line[0][1]
        i = reg.rooms.index(old)
        reg.rooms[i:i + 1] = [register.Room(north, _clip(old.outline, y0, True), old.outline_dim, old.height,
                                            old.ceiling, old.head_height),
                              register.Room(south, _clip(old.outline, y0, False), old.outline_dim, old.height,
                                            old.ceiling, old.head_height)]
        split[part.room] = (north, south)
        across = _run_on(part, old.outline)
        for o in reg.openings:
            mid_y = (o.p1[1] + o.p2[1]) / 2
            half = north if mid_y >= y0 else south
            touched = False
            if o.room_a == part.room:
                o.room_a, touched = half, True
            if o.room_b == part.room:
                o.room_b, touched = half, True
            xs = tuple(sorted((o.p1[0], o.p2[0])))
            ys = tuple(sorted((o.p1[1], o.p2[1])))
            if touched and _reaches_wall(xs, ys, across):
                opening_conflicts.append(Conflict(o.id, part.id, half, opening=True))

    rooms = {r.room for r in reg.rooms}
    came = {c.room: c.phase for c in cons if c.kind == "partition"}   # split room -> its partition's phase
    out = []
    for m in sorted((m for m in lay.moves if m.phase <= phase), key=lambda m: m.phase):
        e = next((x for x in reg.equipment if x.number == m.number), None)
        if e is None:
            raise LayoutError("#%d moves in Phase %d after it has left the suite" % (m.number, m.phase))
        if m.action == "out":
            reg.equipment.remove(e)
            out.append(m.number)
            continue
        # A move made before the split may name the room that is split later; the partition loop below halves it.
        if m.to_room not in rooms and not (m.to_room in came and m.phase < came[m.to_room]):
            raise LayoutError("#%d moves to %s in Phase %d, which has no room %s"
                              % (m.number, m.to_room, m.phase, m.to_room))
        e.room, e.x, e.y, e.rot, e.position = m.to_room, m.x, m.y, m.rot, m.position

    for c in (c for c in cons if c.kind == "fixed"):
        if c.room not in rooms:
            raise LayoutError("%s is in %s in Phase %d, which has no room %s" % (c.id, c.room, phase, c.room))
        x, y, w, d, h, z = c.box
        reg.fixed.append(register.Fixed(c.id, c.kind, c.label, c.room, "box", x, y, w, d, h, z, c.position,
                                        c.clear_side, c.clear_depth, c.clear_width))

    for part in (c for c in cons if c.kind == "partition"):
        north, south = split[part.room]
        y0 = part.line[0][1]
        items = [("#%d" % e.number, e, e.extent()) for e in reg.equipment]
        items += [(f.id, f, (f.w, f.d)) for f in reg.fixed]
        for what, item, (ex, ey) in items:
            if item.room == part.room:
                item.room = north if item.y >= y0 else south
            if item.room in (north, south) and _reaches_wall(*_span(item.x, item.y, ex, ey), part):
                conflicts.append(Conflict(what, part.id, item.room))

    return State(phase, reg, cons, out, split, conflicts + opening_conflicts)
