"""The layout gates, run on a phase state of a layout (layout.state), the shower and eyewash lists and the report of
each phase.

A gate returns what it found and builds no report; phases() runs every gate and both lists on every phase and gives a
PhaseReport for each, with the estimates it lists for its results (not every estimate a result rests on), ranked. The
site figures a gate judges with are the caller's (lay.rules) and the authority's, which reach the gates through the
register and the layout; the tolerances are the pack's own.
- placement: an item the layout places lies inside its new room, including either half of a split room;
- conflicts: overlaps, clear-zone encroachments and partition conflicts, each classed by its cause: "fail" when the
  layout placed one of the bodies, "wait" when an undecided item takes part (it waits on that item's open question),
  and "report" when the layout has placed none of the bodies by that phase and no undecided item takes part. Whoever
  placed it, what meets a panel's zone only at the stated width, which the authority has not confirmed, is
  "undetermined". An overlap with an emergency shower or eyewash is looked for against every item of equipment, every
  station and every fixed item whose top is more than 0.1 ft above the floor, mounted or not, where their heights
  overlap; in the last phase it fails whoever placed either;
- door paths: each move between rooms is routed through the openings and compared with the item's narrowest plan
  dimension and its height. Of the routes that admit it (failing those, those not ruled out by measured or spec
  figures; failing those, all), the one whose narrowest clear width is widest is taken;
- egress: the lane, one leg for each of the two rooms it crosses (the passage room to its first door, then from that
  door to its last), is checked for bodies with any part below the headroom, a fixed item flush with the floor
  excepted, at the authority's width or, until it is given, the narrowest exit door on the route as a stand-in;
- exits: every room reaches the corridor or the exterior, and each half of a split room has its own door. Rooms are
  told apart by id alone;
- doorways: nothing stands in an exit or an only way out, the free depth there is measured on each side that is a
  room and judged against the authority's figure, and a room keeps a way out past what stands in its openings;
- sprinkler: equipment and built fixed items whose top is too close under their room's sprinkler heads; a fixed item
  of the register is checked only while a construction item of its id stands;
- installation space: a rectangle of the item's installation size, its sides along the x and y axes (either way
  round), lies inside its room's outline to within 0.01 ft at a place the search tries; where the item stands and what
  else stands in the room are not considered.
The station lists give, for each shower and eyewash, up to three items of equipment of its own room (or half of a split
room), nearest first by their rounded distances, and the rooms that lack a shower or an eyewash. They set no figure and
gate nothing.

A clean result is not proof that a layout is safe: the specs in openspec/specs state what the gates do not look at.
"""
from dataclasses import dataclass

from . import check_fit, layout, register, zones
from .register import CORRIDOR, EXTERIOR

FLOOR_STANDING_FT = 0.1      # as check_fit: a wall drop or a floor drain does not block a footprint


@dataclass
class Finding:
    cls: str                 # "fail", "report", "wait" or "undetermined"
    kind: str                # "overlap", "encroachment", "partition", "opening" or the gate: "egress", "doorway", ...
    a: str                   # the first body's id; for a partition conflict, what it crosses
    b: str                   # the second body, the clear zone's owner or the partition
    amount_ft: float         # the overlap or encroachment in ft; 0 for an opening the partition cuts
    question: str = ""       # the open question a "wait" waits on
    case: str = ""           # which case, for the product to word
    facts: dict = None       # what the case's words need besides `a` and `b`


def placed(state, lay):
    """The bodies this layout places in `state`: moved items that have not left, and the construction items in."""
    present = {e.number for e in state.register.equipment}
    names = {"#%d" % m.number for m in lay.moves
             if m.action == "move" and m.phase <= state.phase and m.number in present}
    return names | {c.id for c in state.construction}


def _fixed_name(f):
    return "%s %s" % (f.id, f.label if f.kind == "fixed" else f.kind)


def _names(reg):
    names = {"#%d" % e.number: "#%d %s" % (e.number, e.name) for e in reg.equipment}
    names.update({f.id: _fixed_name(f) for f in reg.fixed})
    return names


def placement(state, lay):
    """Each item the layout places lies inside its room: a record for each that does not, with its id (an item's
    number or a construction item's id), its name, the room and the excess in ft."""
    reg = state.register
    outlines = {r.room: r.outline for r in reg.rooms}
    mine = placed(state, lay)
    failures = []
    bodies = [("#%d" % e.number, "#%d %s" % (e.number, e.name), e)
              for e in sorted(reg.equipment, key=lambda e: e.number) if "#%d" % e.number in mine]
    bodies += [(f.id, _fixed_name(f), f) for f in reg.fixed if f.id in mine]
    for key, name, body in bodies:
        past = check_fit.outside_by(check_fit.footprint(body), outlines[body.room])
        if past > 0:
            failures.append({"case": "past_wall", "key": key, "name": name, "room": body.room, "past_ft": past})
    return failures


def _wall(part):
    """The partition's wall body in plan, (x0, y0, x1, y1)."""
    (x1, y), (x2, _) = part.line
    return (min(x1, x2), y - part.thickness / 2, max(x1, x2), y + part.thickness / 2)


def conflicts(state, lay):
    """The conflicts of a phase state, each a Finding classed by its cause."""
    reg = state.register
    mine = placed(state, lay)
    undecided = {"#%d" % n: q for n, q in lay.undecided.items()}
    cons = {c.id: c for c in state.construction}
    found = []

    def add(kind, a, b, amount, case, facts, strip=False, obstructs=False, items=True):
        # items=False: neither name is an item, so an id spelled like an undecided item's key waits on nothing
        waits = [] if strip or obstructs or not items else [undecided[x] for x in (a, b) if x in undecided]
        if strip:
            cls = "undetermined"
        elif obstructs:                      # a station obstructed in the last phase: whoever placed either body
            cls = "fail"
        elif waits:
            cls = "wait"
        elif a in mine or b in mine:
            cls = "fail"
        else:
            cls = "report"
        found.append(Finding(cls, kind, a, b, round(amount, 3), question="; ".join(waits), case=case, facts=facts))

    # Each body with its plan box, its height span (z0, z1) in ft, whether it is a station, and whether it is a body
    # against everything. Equipment stands on the floor. A fixed item is a body if it stands on the floor, or if the
    # layout builds it at any height (a mounted eyewash): an item under it or reaching into it is caught by the
    # height spans. Existing mounted items are the building's and are left out,
    # as check_fit does, except against an emergency shower or eyewash: every station, and every fixed item that does
    # not lie flush with the floor, is checked against it.
    bodies = [("#%d" % e.number, check_fit.footprint(e), (0.0, e.h), False, True) for e in reg.equipment]
    bodies += [(f.id, check_fit.footprint(f), (f.z, f.z + f.h), bool(_serves(f)), f.z == 0 or f.id in cons)
               for f in reg.fixed if f.z + f.h > FLOOR_STANDING_FT or _serves(f)]
    for i, (na, ba, za, sa, wa) in enumerate(bodies):
        for nb, bb, zb, sb, wb in bodies[i + 1:]:
            station = sa or sb
            placeable = na.startswith("#") or nb.startswith("#") or na in cons or nb in cons
            if not (station or (wa and wb and placeable)):
                continue
            if min(za[1], zb[1]) - max(za[0], zb[0]) <= check_fit.TOL:
                continue
            o = check_fit.overlap(ba, bb)
            if o > 0:
                obstructs = station and state.phase == lay.phases[-1]
                add("overlap", na, nb, o, "station_overlap" if obstructs else "overlap", {"overlap_ft": o},
                    obstructs=obstructs)

    walls = [(c.id, _wall(c)) for c in state.construction if c.kind == "partition"]
    for f in (f for f in reg.fixed if f.clear_side):
        confirmed, stated = check_fit.zone_boxes(f, reg.panel_working_width)

        def meet(box):
            """(how far `box` is into the zone in ft, whether only the unconfirmed width reaches it)."""
            o = check_fit.overlap(box, confirmed)
            return (o, False) if o else (check_fit.overlap(box, stated), True)

        intruders = [("#%d" % e.number, check_fit.footprint(e)) for e in reg.equipment]
        intruders += [(g.id, check_fit.footprint(g)) for g in reg.fixed if g.id in cons and g.id != f.id]
        intruders = [(key, False, box) for key, box in intruders]
        intruders += [(pid, True, wall) for pid, wall in walls]
        for key, partition, box in intruders:
            o, strip = meet(box)
            if o > 0:
                add("encroachment", key, f.id, o, "zone_strip" if strip else "zone",
                    {"overlap_ft": o, "partition": partition}, strip)

    openings = {o.id: o for o in reg.openings}
    for c in state.partition_conflicts:
        if c.what in openings:
            o = openings[c.what]
            add("opening", c.what, c.partition, 0.0, "opening_cut", {"opening_kind": o.kind, "room": c.room},
                items=False)                    # a door and a wall
            continue
        body = next((e for e in reg.equipment if "#%d" % e.number == c.what), None) \
            or next(f for f in reg.fixed if f.id == c.what)
        o = check_fit.overlap(check_fit.footprint(body), _wall(cons[c.partition]))
        add("partition", c.what, c.partition, o, "partition", {"overlap_ft": o})
    return found


FITS, AT_ESTIMATES, NO_FIT = "fits", "does not fit at the estimates (measure)", "does not fit"


@dataclass
class Step:
    id: str                  # the opening, or "corridor"
    kind: str
    a: str                   # from
    b: str                   # to
    width: float             # clear width in ft; None for the corridor (TBD)
    basis: str               # measured, spec, estimated or TBD
    source: str
    blank_height: bool = False   # an opening whose door height is still blank


@dataclass
class DoorPath:
    number: int
    name: str
    phase: int
    from_room: str
    to_room: str
    narrowest: float         # the item's narrowest plan dimension, ft
    narrowest_basis: str
    route: list              # Steps, opening by opening; [] when no route
    width: float             # the route's narrowest opening, ft; None when no route
    deciding: list           # the openings at that width on any widest route
    verdict: str             # FITS, AT_ESTIMATES or NO_FIT
    cls: str                 # "pass", "report" or "fail"
    rests_on: list           # what an "at the estimates" or TBD result rests on: records, each with a "case"
    measure: list            # (what, value in ft or None, basis, source) for each estimate or TBD deciding it
    case: str                # "no_route" or "widest_route", for the product to word
    facts: dict = None       # what the case's words need besides the fields above


def graph(reg):
    """The openings as edges between the rooms, the corridor and the exterior: {place: [(opening, other)]}."""
    g = {}
    for o in reg.openings:
        g.setdefault(o.room_a, []).append((o, o.room_b))
        g.setdefault(o.room_b, []).append((o, o.room_a))
    return g


def _routes(g, src, dst):
    """Every simple route from src to dst, as [(opening, from, to)]. The corridor is one passage joining every
    corridor door; a route does not pass through the exterior (a move does not go round the building)."""
    out = []

    def walk(here, seen, path):
        if here == dst:
            out.append(list(path))
            return
        if here == EXTERIOR and path:
            return
        for o, other in g.get(here, []):
            if other not in seen:
                path.append((o, here, other))
                walk(other, seen | {other}, path)
                path.pop()

    walk(src, {src}, [])
    return out


@dataclass
class Gap:
    """A clear width on a route: an opening's, or the corridor's once it is in the register."""
    id: str
    value: float
    basis: str
    source: str


def _gaps(route, corridor=None):
    """The clear widths along `route`: each opening's, and the corridor's (a Dim, or None while unmeasured) where
    the route passes through it. A blank corridor width has no Gap: it is TBD, not a number."""
    out = [Gap(o.id, o.clear_width.value, o.clear_width.basis, o.clear_width.source) for o, _, _ in route]
    if corridor is not None and any(b == CORRIDOR for _, _, b in route[:-1]):
        out.append(Gap("corridor", corridor.value, corridor.basis, corridor.source))
    return out


def _bottleneck(route, corridor=None):
    return min(g.value for g in _gaps(route, corridor))


def _steps(route, corridor=None):
    steps = []
    for o, a, b in route:
        steps.append(Step(o.id, o.kind, a, b, o.clear_width.value, o.clear_width.basis, o.clear_width.source,
                          o.height is None))
        if b == CORRIDOR:
            if corridor is None:
                steps.append(Step("corridor", "corridor", CORRIDOR, CORRIDOR, None, "TBD", "not measured"))
            else:
                steps.append(Step("corridor", "corridor", CORRIDOR, CORRIDOR, corridor.value, corridor.basis,
                                  corridor.source))
    return steps


def _from_room(item, after):
    """The room `item` (as it stood before this phase) is in, in this phase's rooms: a room the phase split is
    replaced by the half holding the item's centre."""
    if item.room in after.split:
        part = next(c for c in after.construction if c.kind == "partition" and c.room == item.room)
        north, south = after.split[item.room]
        return north if item.y >= part.line[0][1] else south
    return item.room


def _ft(v):
    return "%.2f ft" % v


def _gap_name(i):
    return "the corridor clear width" if i == "corridor" else "%s clear width" % i


def door_paths(before, after, lay):
    """The door path of each move between rooms in `after`'s phase. `before` is the state of the phase before
    (layout.state(reg, lay, -1) for the first phase). Routes are found in `after`'s rooms and openings: a partition of
    the phase is up before its moves."""
    g = graph(after.register)
    cw = after.register.corridor_width      # the corridor's clear width, or None while unmeasured
    old = {e.number: e for e in before.register.equipment}
    out = []
    for m in (m for m in lay.moves if m.phase == after.phase and m.action == "move"):
        item = old[m.number]
        src, dst = _from_room(item, after), m.to_room
        if src == dst:
            continue
        narrowest = min(item.w, item.d)
        fp = item.footprint
        routes = _routes(g, src, dst)
        if not routes:
            out.append(DoorPath(item.number, item.name, after.phase, src, dst, narrowest, fp.basis, [], None, [],
                                NO_FIT, "fail", [], [], "no_route"))
            continue
        lift = item.h                      # the item stands upright: its height is its h_ft
        lift_est = item.height.basis == "estimated"

        def low(o):                        # a door with a filled height below the item's
            return o.height is not None and o.height.value < lift

        def clean(r):
            return _bottleneck(r, cw) >= narrowest and not any(low(o) for o, _, _ in r)

        def ruled_out(r):
            """A route is ruled out only by a measured or spec opening narrower, or lower, than a measured or spec
            item. Any route not ruled out may still admit the item (and is the one to describe if none fits)."""
            return fp.basis != "estimated" and any(
                x.basis != "estimated" and x.value < narrowest for x in _gaps(r, cw)) or (
                not lift_est and any(low(o) and o.height.basis != "estimated" for o, _, _ in r))

        fitting = [r for r in routes if clean(r)]
        left = [] if fitting else [r for r in routes if not ruled_out(r)]
        pool = fitting or left or routes
        width = max(_bottleneck(r, cw) for r in pool)
        widest = [r for r in pool if _bottleneck(r, cw) == width]
        # among the widest, a route with no blank door height is preferred, then the shortest
        best = min(widest, key=lambda r: (sum(o.height is None for o, _, _ in r), len(r), [o.id for o, _, _ in r]))
        openings = {x.id: x for r in widest for x in _gaps(r, cw) if x.value == width}
        deciding = sorted(openings)
        estimated = [openings[i] for i in deciding if openings[i].basis == "estimated"]
        via_corridor = any(b == CORRIDOR for _, _, b in best[:-1])
        rests_on, measure, shorts = [], [], {}

        def measure_estimates(footprint=True):
            for o in estimated:
                measure.append((_gap_name(o.id), o.value, o.basis, o.source))
            if footprint and fp.basis == "estimated":
                measure.append(("#%d footprint" % item.number, narrowest, fp.basis, fp.source))

        def height_rests(route, blank_only=False):
            """What the heights of the doors on `route` leave open: a blank height, or an estimated one (or an
            estimated item) within the scale uncertainty of the item's height. `blank_only` keeps the blank ones."""
            seen, tight = set(), False
            for o, _, _ in route:
                if o.id in seen:
                    continue
                seen.add(o.id)
                if o.height is None:
                    rests_on.append({"case": "blank_door_height", "door": o.id})
                    measure.append(("%s door height" % o.id, None, "TBD", "not measured"))
                elif blank_only:
                    continue
                elif (o.height.basis == "estimated" or lift_est) and o.height.value - lift < lay.rules.scale * o.height.value:
                    rests_on.append({"case": "tight_door_height", "door": o.id, "margin_ft": o.height.value - lift,
                                     "height_ft": o.height.value, "basis": o.height.basis})
                    tight = True
                    if o.height.basis == "estimated":      # a measured or spec door height is not to be measured again
                        measure.append(("%s door height" % o.id, o.height.value, o.height.basis, o.height.source))
            if tight and lift_est:
                measure.append(("#%d height" % item.number, lift, item.height.basis, item.height.source))

        def via_corridor_rests():
            """The corridor's width still open on the displayed route, whatever the verdict."""
            if via_corridor and cw is None:
                rests_on.append({"case": "corridor_tbd"})
                measure.append(("the corridor clear width", None, "TBD", "not measured"))
            elif via_corridor and cw.basis == "estimated" and _gap_name("corridor") not in [m[0] for m in measure]:
                rests_on.append({"case": "corridor_estimated"})
                measure.append((_gap_name("corridor"), cw.value, cw.basis, cw.source))

        if not fitting:
            # Any route not ruled out may still admit the item, so its narrowest estimated openings and lowest
            # estimated doors are the ones to measure, and the misfit stays "at the estimates" until every route
            # is ruled out.
            if left:
                verdict, cls = AT_ESTIMATES, "report"
                unsure = {x.id: x for r in left for x in _gaps(r, cw)
                          if x.value == _bottleneck(r, cw) and x.basis == "estimated" and x.value < narrowest}
                estimated = [unsure[i] for i in sorted(unsure)]
                # the footprint matters only if a surviving route is width-blocked
                measure_estimates(footprint=any(_bottleneck(r, cw) < narrowest for r in left))
                shorts = {o.id: o for r in left for o, _, _ in r if low(o)}
                for i in sorted(shorts):
                    if shorts[i].height.basis == "estimated":
                        measure.append(("%s door height" % i, shorts[i].height.value, shorts[i].height.basis,
                                        shorts[i].height.source))
                if lift_est and shorts:
                    measure.append(("#%d height" % item.number, lift, item.height.basis, item.height.source))
                rests_on = [{"case": "estimated", "what": m[0]} for m in measure]
                height_rests(best, blank_only=True)     # a blank height on the route is still open
            else:
                verdict, cls = NO_FIT, "fail"
                shorts = {o.id: o for r in routes for o, _, _ in r if low(o)}
                height_rests(best, blank_only=True)     # blank heights are listed whatever the verdict
            via_corridor_rests()
        else:
            verdict, cls = FITS, "pass"
            if (estimated or fp.basis == "estimated") and width - narrowest < lay.rules.scale * width:
                rests_on.append({"case": "tight_width", "margin_ft": width - narrowest, "width_ft": width})
                measure_estimates()
            height_rests(best)
            via_corridor_rests()
            if rests_on:
                cls = "report"
        facts = {"bases": sorted({openings[i].basis for i in deciding}), "height_ft": lift,
                 "height_basis": item.height.basis,
                 "low_doors": [(i, shorts[i].height.value, shorts[i].height.basis) for i in sorted(shorts)]}
        out.append(DoorPath(item.number, item.name, after.phase, src, dst, narrowest, fp.basis, _steps(best, cw), width,
                            deciding, verdict, cls, rests_on, measure, "widest_route", facts))
    return out


# The lane runs from the passage room through its first door, across the lane room, to its last door. It has one leg
# for each of the two rooms. The lane room's leg is the straight segment between the two doors' centres. The passage
# leg follows the middle of the passage, between the rooms north and south of it, from the west edge of the north
# room to the east edge of the south room, and goes on to the first door. That line is this model's choice; it moves
# with the outlines of rooms.csv.
# The lane's doors, the rooms of its two legs and the passage's walls are lay.rules.
# A body with its underside below the headroom narrows the lane, mounted or not.
# The lane's clear width is the authority's figure, ehs.csv row egress_lane_width. It is blank (TBD) until
# the authority gives one, and the stand-in is the narrowest exit door on the route.


@dataclass
class Leg:
    rooms: tuple             # the room the leg crosses, or its two halves once a partition splits it
    points: tuple            # the line, ((x, y), ...); () when it cannot be drawn
    checked: bool


@dataclass
class LaneFailure:
    """A failure of the lane itself, which names no body."""
    about: str               # "passage", the lane room (a leg not checked), "exit" (last door) or "partition"
    case: str                # which case, for the writer to word
    facts: dict              # what the case's words need
    part: str = ""           # the partition in the lane
    estimated: bool = True   # an estimate decides it; False for a register row to add or correct
    walls: tuple = ()        # the rooms whose wall the lane room's leg runs into


@dataclass
class Egress:
    openings: tuple          # the lane's doors, in route order
    legs: tuple              # the passage leg, then the lane room's leg
    required: float          # the authority's width in ft; None while TBD
    width: float             # the width checked: the authority's, or the stand-in; None when there is neither
    stand_in: str            # the opening giving the stand-in width; None with an authority's width or no exit
    basis: dict              # what gives the width, a record with its case
    findings: list           # Findings of kind "egress", classed as conflicts are
    failures: list           # LaneFailures


def _centre(o):
    return ((o.p1[0] + o.p2[0]) / 2, (o.p1[1] + o.p2[1]) / 2)


def _seg_dist(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy or 1)))
    return ((p[0] - a[0] - t * dx) ** 2 + (p[1] - a[1] - t * dy) ** 2) ** 0.5


def _crosses(box, a, b):
    """Whether the segment a-b passes through the rectangle (x0, y0, x1, y1) (Liang-Barsky clipping)."""
    x0, y0, x1, y1 = box
    dx, dy = b[0] - a[0], b[1] - a[1]
    lo, hi = 0.0, 1.0
    for p, q in ((-dx, a[0] - x0), (dx, x1 - a[0]), (-dy, a[1] - y0), (dy, y1 - a[1])):
        if p == 0:
            if q < 0:
                return False
        else:
            t = q / p
            if p < 0:
                lo = max(lo, t)
            else:
                hi = min(hi, t)
    return lo <= hi


def _box_dist(box, a, b):
    """The plan distance (ft) from the segment a-b to the rectangle box; 0 when the segment passes through it."""
    if _crosses(box, a, b):
        return 0.0
    x0, y0, x1, y1 = box
    corners = ((x0, y0), (x1, y0), (x1, y1), (x0, y1))
    d = min(_seg_dist(c, a, b) for c in corners)
    for p in (a, b):
        cx, cy = min(max(p[0], x0), x1), min(max(p[1], y0), y1)
        d = min(d, ((p[0] - cx) ** 2 + (p[1] - cy) ** 2) ** 0.5)
    return d


def _seg_seg(a, b, c, d):
    """The plan distance (ft) between the segments a-b and c-d."""
    def side(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])

    if side(a, b, c) * side(a, b, d) < 0 and side(c, d, a) * side(c, d, b) < 0:
        return 0.0
    return min(_seg_dist(c, a, b), _seg_dist(d, a, b), _seg_dist(a, c, d), _seg_dist(b, c, d))


def _segments(points):
    return list(zip(points, points[1:]))


def _beside(reg, name, split):
    """The room `name` beside the passage as the register has it, or the halves a partition split it into."""
    names = split.get(name, (name,))
    return [r for r in reg.rooms if r.room in names]


def _passage(reg, door, walls, door_id, split={}):
    """The passage leg's line, ((x, y), ...), taken from the outlines of the rooms beside the passage; or why it cannot
    be drawn, as a record."""
    beside = {n: [p for r in _beside(reg, n, split) for p in r.outline] for n in walls}
    missing = [n for n in walls if not beside[n]]
    if door is None:
        missing.append(door_id)
    if missing:
        return {"case": "register_lacks", "missing": missing}
    north, south = (beside[n] for n in walls)
    top, bottom = min(y for _, y in north), max(y for _, y in south)
    if top <= bottom:
        return {"case": "no_passage", "walls": walls}
    y = round((top + bottom) / 2, 4)
    return ((min(x for x, _ in north), y), (max(x for x, _ in south), y), _centre(door))


def _without_outline(reg, walls, split={}):
    """The rooms beside the passage, or the halves of a split one, that the register has no outline for."""
    return [n for room in walls for n in split.get(room, (room,))
            if not any(r.room == n and r.outline for r in reg.rooms)]


def _walls_met(reg, points, half, walls, split={}):
    """The rooms beside the passage whose outline the line with its half-width runs into."""
    met = []
    for n in walls:
        edges = [e for r in _beside(reg, n, split) for e in zip(r.outline, r.outline[1:] + r.outline[:1])]
        if any(half - _seg_seg(a, b, c, d) > check_fit.TOL for c, d in edges for a, b in _segments(points)):
            met.append(n)
    return met


def _leg_rooms(state, room):
    """The names `room`'s bodies go by in `state`: its own, or its halves' once a partition splits it."""
    return tuple(state.split.get(room, (room,)))


def _sides(state, door):
    """The rooms an opening joins, as the register names them: a half of a split room counts as its room."""
    return set() if door is None else {_parent(state, door.room_a), _parent(state, door.room_b)}


def _standing(reg, headroom_ft):
    """(key, body) of each body that can stand in a way out, equipment by number and then the fixed items: any part
    below the headroom, a fixed item that lies flush with the floor excepted. The egress lane and the doorway gate
    share it."""
    out = [("#%d" % e.number, e) for e in sorted(reg.equipment, key=lambda e: e.number)]     # on the floor
    # only float noise is allowed at the headroom: check_fit.TOL would drop a body just below it
    out += [(f.id, f) for f in reg.fixed if f.z < headroom_ft - 1e-9 and f.z + f.h > FLOOR_STANDING_FT]
    return out


def egress(state, lay):
    """The egress lane of a phase state, leg by leg, with the bodies it finds in it, each a Finding classed as a
    conflict is: an item the layout places in the lane fails, an undecided one waits on its open question, and one
    that never moves is reported. A lane without its exit, or a leg that cannot be checked, is a failure of its own:
    each leg needs its doors to open from the room it crosses, and the lane's doors to join the passage room, the
    lane room and the exterior."""
    reg = state.register
    openings = {o.id: o for o in reg.openings}
    rules = lay.rules
    doors, walls = tuple(rules.lane_doors), rules.passage_walls
    passage_room, lane_room = rules.passage_room, rules.lane_room
    first, last = (openings.get(i) for i in doors)
    last_id = doors[1]
    given = lay.ehs.get("egress_lane_width")
    required = given.value if given else None
    lost = None                                  # why the lane does not end at an exit
    if last is None:
        lost = {"case": "last_absent", "opening": last_id}
    elif not last.exit:
        lost = {"case": "last_not_exit", "opening": last_id}
    elif _sides(state, last) != {lane_room, EXTERIOR}:
        lost = {"case": "last_not_joined", "opening": last_id, "room": lane_room}
    linked = _sides(state, first) == {passage_room, lane_room}      # the first door leads from leg to leg
    # a leg is drawn to a door only when that door opens from the leg's room
    opens = first is not None and lane_room in _sides(state, first)
    reaches = last is not None and lane_room in _sides(state, last)
    stand_in = None
    if given is not None:
        width, basis = given.value, {"case": "ehs_width", "source": given.source}
    elif lost:
        width, basis = None, {"case": "no_stand_in", "lost": lost}
    else:
        narrowest = min((o for o in (first if linked else None, last) if o is not None and o.exit),
                        key=lambda o: o.clear_width.value)
        width, stand_in = narrowest.clear_width.value, narrowest.id
        basis = {"case": "stand_in", "opening": narrowest.id, "width_ft": width,
                 "basis": narrowest.clear_width.basis}

    failures = []
    if lost:
        unchecked = "every_leg" if width is None else "main_leg" if not reaches else ""
        failures.append(LaneFailure("exit", "lane_no_exit", {"lost": lost, "unchecked": unchecked,
                                                             "lane": doors}))

    half = None if width is None else width / 2
    line = _passage(reg, first, walls, doors[0], state.split)
    drawn = () if isinstance(line, dict) else line
    why = line if isinstance(line, dict) else None
    # half a split room missing still leaves a line to draw, taken from the other half: it cannot be trusted
    absent = _without_outline(reg, walls, state.split)
    if why is None and absent:
        drawn, why = (), {"case": "no_outline", "rooms": absent}
    miswired = why is None and not linked      # a register row to correct: no tape reading of a size changes it
    if miswired:
        why = {"case": "not_joined", "opening": doors[0], "from_room": passage_room, "to_room": lane_room}
    if why is None and half is not None:
        met = _walls_met(reg, drawn, half, walls, state.split)
        if met:
            why = {"case": "runs_into_wall", "width_ft": width, "basis": basis, "walls": met}
    if why:
        failures.append(LaneFailure("passage", "lane_passage_unchecked", {"why": why, "lane": doors},
                                    estimated=first is not None and not miswired and not absent))    # no reading adds a row
    passage = Leg(_leg_rooms(state, passage_room), drawn, why is None and half is not None)
    ends = (_centre(first), _centre(last)) if opens and reaches else ()
    # the walls beside the passage stand beside the lane room's leg too; the first door's own wall is not one of them
    met = _walls_met(reg, ends, half, walls, state.split) if ends and half is not None else []
    # a wall with no outline has no edges to run into, so the wall test alone would pass it
    unwalled = absent if ends else []
    main = Leg(_leg_rooms(state, lane_room), ends, bool(ends) and half is not None and not met and not unwalled)
    why_main = [{"case": "no_outline", "rooms": unwalled}] if unwalled else []
    if met:
        why_main.append({"case": "runs_into_wall", "width_ft": width, "basis": basis, "walls": met})
    if why_main:
        failures.append(LaneFailure(lane_room, "lane_main_unchecked", {"why": why_main, "lane": doors},
                                    estimated=not unwalled, walls=tuple(met)))  # no reading adds a row
    if not opens:
        short = ({"case": "register_lacks", "missing": [doors[0]]} if first is None
                 else {"case": "not_from", "opening": doors[0], "room": lane_room})
        failures.append(LaneFailure(lane_room, "lane_main_no_door", {"why": short, "lane": doors},
                                    estimated=False))     # a register row to add or correct

    mine = placed(state, lay)
    undecided = {"#%d" % n: q for n, q in lay.undecided.items()}
    bodies = _standing(reg, rules.headroom_ft)
    found = []
    for leg, called in ((passage, "passage"), (main, "main")):
        # a lane room's leg that runs into a wall is not checked, and what stands in it is still said
        if half is None or not (leg.checked or (leg is main and leg.points)):
            continue
        # a partition wall of a room the leg crosses, standing in the lane
        for c in state.construction:
            if c.kind != "partition" or c.room not in (passage_room, lane_room):
                continue
            if _leg_rooms(state, c.room) == leg.rooms and any(
                    half - _box_dist(_wall(c), a, b) > check_fit.TOL for a, b in _segments(leg.points)):
                failures.append(LaneFailure("partition", "lane_partition",
                                            {"leg": called, "width_ft": width, "basis": basis,
                                             "lane": doors}, part=c.id))
        for name, body in bodies:
            if body.room not in leg.rooms:
                continue
            d = min(_box_dist(check_fit.footprint(body), a, b) for a, b in _segments(leg.points))
            into = half - d
            if into <= check_fit.TOL:
                continue
            facts = {"leg": called, "into_ft": into, "width_ft": width, "basis": basis,
                     "lane": doors}
            if name in undecided:
                cls, question = "wait", undecided[name]
            else:
                cls, question = ("fail" if name in mine else "report"), ""
            found.append(Finding(cls, "egress", name, "lane", round(into, 3), question=question,
                                 case="lane_across" if d == 0 else "lane_into", facts=facts))
    return Egress(doors, (passage, main), required, width, stand_in, basis, found, failures)


def exits(state):
    """Failures for each room of a phase state with no way out: a room must reach the corridor or the exterior
    through the openings, and each half of a split room must have its own opening to one. Each is a record of its case
    and room."""
    reg = state.register
    g = graph(reg)
    halves = {h for pair in state.split.values() for h in pair}
    failures = []
    for r in (r.room for r in reg.rooms):
        if r in halves:
            if not any(other in (CORRIDOR, EXTERIOR) for _, other in g.get(r, [])):
                failures.append({"case": "half_without_opening", "room": r})
            continue
        seen, todo = {r}, [r]
        while todo:
            here = todo.pop()
            for _, other in g.get(here, []):
                if other not in seen:
                    seen.add(other)
                    todo.append(other)
        if not seen & {CORRIDOR, EXTERIOR}:
            failures.append({"case": "room_without_route", "room": r})
    return failures


# -- doorways: the exits and the only ways out (spec egress-exits, "Nothing stands in an exit or an only way out";
# a critical area: the authority decides the depth in front of a door)

UNMODELLED = (CORRIDOR, EXTERIOR)
NOT_CHECKED = "not checked"
# The verdict of an opening is the worst of its sides': "not checked" is a side the register does not model.
DOOR_ORDER = ("fail", "wait", "undetermined", "report", "pass")
@dataclass
class DoorSide:
    room: str                # the room on this side, or "outside" or "exterior"
    depth: float = None      # the free depth in ft; None when the side is not checked
    limiter: dict = None     # what ends it: {"case": "wall", "room"}, {"case": "partition" or "body", "key"}
    limiter_key: str = None  # the body or partition that ends it; None for the room's wall
    limiter_basis: str = ""  # its position's basis, or the outline's for a wall
    footprint_basis: str = None  # an item of equipment's footprint basis; None for anything else
    cls: str = NOT_CHECKED   # one of DOOR_ORDER, or NOT_CHECKED


@dataclass
class Door:
    opening: str
    why: dict                # {"case": "exit"}, or {"case": "only_way_out", "rooms"} for a door that is no exit
    basis: str               # the opening's
    sides: list
    cls: str = "undetermined"


@dataclass
class DoorFailure:
    """A failure of the doorway gate that is not about one body."""
    about: str               # "unchecked" (an opening off its room's outline) or "room" (a room with no way out left)
    case: str                # "door_unchecked" or "door_room_shut", for the writer to word
    facts: dict              # what the case's words need
    room: str
    openings: tuple
    bodies: tuple = ()       # what closes the openings: a body, a partition or "<room> wall"
    rooms: tuple = ()        # "unchecked": every room whose side cannot be measured
    tapeable: bool = True    # "unchecked": False where a register row is to add or correct, which no tape reading does


@dataclass
class DoorGate:
    doors: list              # the exits and only ways out of the phase state, in register order
    findings: list           # Findings of kind "doorway": a body, partition or wall in a door or short of the depth
    failures: list           # DoorFailures
    unchecked: list          # the ids of the openings the gate does not check
    required: float          # the authority's depth in ft; None while TBD
    spare: float             # lay.rules.scale, the margin over that depth that `cls` was judged with
    source: str = ""         # that depth's source


def _no_length(o):
    return max(abs(o.p1[0] - o.p2[0]), abs(o.p1[1] - o.p2[1])) <= check_fit.TOL


def _axis(o):
    """(the axis the wall runs along, its place on the other axis, the opening's span along it), with 0 for x and 1
    for y; None for an opening with no length, or one that runs neither east-west nor north-south."""
    if _no_length(o):
        return None
    for along in (0, 1):
        across = 1 - along
        if abs(o.p1[across] - o.p2[across]) <= check_fit.TOL:
            return along, (o.p1[across] + o.p2[across]) / 2, tuple(sorted((o.p1[along], o.p2[along])))
    return None


def _ahead(box, axis, into):
    """(near, far) of the box from the opening's line, measured towards `into` (+1 or -1), or None when it does not
    reach into the opening's width."""
    along, line, (lo, hi) = axis
    if min(box[along + 2], hi) - max(box[along], lo) <= check_fit.TOL:
        return None
    return tuple(sorted((into * (box[1 - along] - line), into * (box[3 - along] - line))))


def _in_opening(box, axis):
    """Whether the box leaves no free depth at the opening."""
    ends = None if axis is None else _ahead(box, axis, 1)
    return ends is not None and ends[0] <= check_fit.TOL and ends[1] >= -check_fit.TOL


def _into(outline, axis):
    """The way (+1 or -1) into the room from the opening, or None when the opening does not lie on the outline."""
    along, line, (lo, hi) = axis
    across = 1 - along
    on_line = []                  # the stretches of the door's width where an edge lies on its line
    for a, b in zip(outline, outline[1:] + outline[:1]):
        if a[along] == b[along]:
            continue
        start, end = max(lo, min(a[along], b[along])), min(hi, max(a[along], b[along]))
        off = [abs(a[across] + (u - a[along]) / (b[along] - a[along]) * (b[across] - a[across]) - line)
               for u in (start, end)]
        if start < end and max(off) <= check_fit.TOL:
            on_line.append((start, end))
    on_line.sort()
    reached = lo
    for start, end in on_line:
        if start <= reached + check_fit.TOL:
            reached = max(reached, end)
    if reached < hi - check_fit.TOL:
        return None
    ways = []
    for way in (1, -1):
        point = [0.0, 0.0]
        point[along], point[across] = (lo + hi) / 2, line + way * 2 * check_fit.TOL
        if zones._inside(tuple(point), outline):
            ways.append(way)
    return ways[0] if len(ways) == 1 else None


def _wall_depth(outline, axis, into):
    """The distance from the opening to the first wall of the outline across its width. Any wall that is inside the
    jambs counts, by however little, and is measured over the whole width, up to the jambs. A tolerance on the width
    would be applied edge by edge, so a point added along a wall could move the depth further in. Along the depth,
    an edge that keeps within TOL of the opening's line, or behind it, is the opening's own wall."""
    along, line, (lo, hi) = axis
    noise = 1e-9                                                    # float noise only
    depths = []
    for a, b in zip(outline, outline[1:] + outline[:1]):
        u0, u1 = a[along], b[along]
        v0, v1 = (into * (p[1 - along] - line) for p in (a, b))
        start, end = max(lo, min(u0, u1)), min(hi, max(u0, u1))     # the part of the edge across the width
        if start > end or end <= lo + noise or start >= hi - noise:
            continue
        if u0 != u1:                                  # cut the edge down to the width
            t = sorted((u - u0) / (u1 - u0) for u in (start, end))
            v0, v1 = (v0 + k * (v1 - v0) for k in t)
        if max(v0, v1) > check_fit.TOL:
            depths.append(max(min(v0, v1), 0.0))
    return min(depths) if depths else None


def _reaches_out(g, room, closed):
    """(whether `room` reaches the corridor or the exterior with the `closed` openings shut, the closed openings met
    on the way)."""
    seen, todo, met = {room}, [room], set()
    while todo:
        here = todo.pop()
        for o, other in g.get(here, []):
            if o.id in closed:
                met.add(o.id)
            elif other not in seen:
                seen.add(other)
                todo.append(other)
    return bool(seen & set(UNMODELLED)), met


def doorways(state, lay):
    """The doorway gate of a phase state: nothing stands in an exit or an only way out, the free depth there is
    measured on each side the register models, and a room keeps a way out past what stands in its openings. A body or
    partition in an opening fails whoever placed it; the authority's depth, once given, classes what is short of it."""
    reg = state.register
    rooms = {r.room: r for r in reg.rooms}
    undecided = {"#%d" % n: q for n, q in lay.undecided.items()}
    spare = lay.rules.scale      # a side that meets the depth with less than this share of it to spare is tight
    given = lay.ehs.get(register.EXIT_DEPTH_FIGURE)
    required = given.value if given else None
    g = graph(reg)

    # everything that can stand in a doorway: (key, what it is, plan box, bases: position or outline, then an item of
    # equipment's footprint). Taken by where it is, not by its room.
    bodies = []
    for key, b in _standing(reg, lay.rules.headroom_ft):
        bases = (b.position.basis, b.footprint.basis if key.startswith("#") else None)
        bodies.append((key, {"case": "body", "key": key}, check_fit.footprint(b), bases))
    partitions = [(c.id, {"case": "partition", "key": c.id}, _wall(c), (c.position.basis, None))
                  for c in state.construction if c.kind == "partition"]
    blockers = {o.id: [x for x in bodies + partitions if _in_opening(x[2], _axis(o))] for o in reg.openings}
    blocked = {i for i, x in blockers.items() if x}

    def measure(o):
        """The sides of an opening, and for each modelled side what stands inside the depth: (key, what, ft)."""
        axis = _axis(o)
        sides, inside, crossed = [], [], []      # crossed: rooms whose own wall leaves no depth at the opening
        for room in (o.room_a, o.room_b):
            side, short = DoorSide(room), []
            sides.append(side)
            inside.append(short)
            # a room with no row has no outline: its side cannot be measured
            into = None if room in UNMODELLED or axis is None or room not in rooms else _into(rooms[room].outline, axis)
            wall = None if into is None else _wall_depth(rooms[room].outline, axis, into)
            if wall is None:
                continue
            if wall <= check_fit.TOL:
                crossed.append(room)
                continue
            ends = [(wall, {"case": "wall", "room": room}, None, (rooms[room].outline_dim.basis, None))]
            for key, what, box, bases in partitions:
                ahead = _ahead(box, axis, into)
                if ahead is not None and ahead[1] >= -check_fit.TOL and ahead[0] < ends[0][0]:
                    ends[0] = (max(ahead[0], 0.0), what, key, bases)
            stop = ends[0][0]
            for key, what, box, bases in bodies:
                ahead = _ahead(box, axis, into)
                if ahead is not None and ahead[1] >= -check_fit.TOL and ahead[0] < stop - 1e-9:   # float noise only
                    ends.append((max(ahead[0], 0.0), what, key, bases))
            side.depth, side.limiter, side.limiter_key, (side.limiter_basis, side.footprint_basis) = min(
                ends, key=lambda e: (e[0], e[2] is None))
            if side.depth <= check_fit.TOL:
                side.depth, side.cls = 0.0, "fail"
            elif required is None:
                side.cls = "undetermined"
            if required is not None:
                # the first wall or partition face, then each body before it, that leaves less than the depth
                short.extend((key, what, depth) for depth, what, key, _ in ends
                             if check_fit.TOL < depth and short_of(depth))
        return sides, inside, crossed

    def short_of(depth):
        return depth < required - 1e-9              # float noise only: less than the authority's depth fails

    doors, findings, failures, shut = [], [], [], set(blocked)
    short_by, unmeasured = {}, {}        # opening id: [(body or wall, what, depth, room)], [rooms]
    for o in reg.openings:
        only = []
        others = blocked - {o.id}
        for r in reg.rooms:
            # alone with every door open, and alone among the doors nothing stands in
            if any(_reaches_out(g, r.room, x)[0] and not _reaches_out(g, r.room, x | {o.id})[0]
                   for x in (set(), others)):
                only.append(r.room)
        in_scope = o.exit or bool(only)
        sides, inside, crossed = measure(o)
        # an opening that cannot be measured is never passed over, in scope or not: whether a body stands in it
        # cannot be told
        off = [x.room for x in sides if x.room not in UNMODELLED and x.depth is None]
        if off:
            absent = [x for x in off if x not in rooms]
            why = ({"case": "no_length"} if _no_length(o) else
                   {"case": "slanted"} if _axis(o) is None else
                   {"case": "no_outline", "rooms": tuple(absent)} if absent else
                   {"case": "off_outline", "off": tuple(x for x in off if x not in crossed), "crossed": tuple(crossed)})
            failures.append(DoorFailure("unchecked", "door_unchecked", {"why": why}, off[0], (o.id,),
                                        rooms=tuple(off), tapeable=_axis(o) is not None and not absent))
        unmeasured[o.id] = off
        short_by[o.id] = [(key or "%s wall" % x.room, what, depth, x.room)
                          for x, short in zip(sides, inside) for key, what, depth in short]
        # once the authority gives a depth, a door short of it, or one it cannot be measured at, keeps no room open
        if required is not None and any(
                x.room not in UNMODELLED and (x.depth is None or short_of(x.depth)) for x in sides):
            shut.add(o.id)
        if not in_scope:
            continue
        why = {"case": "exit"} if o.exit else {"case": "only_way_out", "rooms": tuple(only)}
        door = Door(o.id, why, o.clear_width.basis, sides)
        doors.append(door)

        for key, what, _, _ in blockers[o.id]:
            findings.append(Finding("fail", "doorway", key, o.id, 0.0, case="door_blocked",
                                    facts={"what": what, "why": door.why}))
        stood = {x[0] for x in blockers[o.id]}
        for side, short in zip(door.sides, inside):
            if side.room in UNMODELLED:
                continue
            if side.depth is None:
                side.cls = "fail"                        # said above
                continue
            if required is None:
                continue
            short = [x for x in short if x[0] not in stood]
            # a body in the opening fails, so no answer about an item behind it would clear the door
            waits = not stood and bool(short) and all(key in undecided for key, _, _ in short)
            for key, what, depth in short:
                cls = "wait" if waits else "fail"
                findings.append(Finding(
                    cls, "doorway", key or "%s wall" % side.room, o.id, round(required - depth, 3),
                    question=undecided[key] if waits else "", case="door_short",
                    facts={"what": what, "depth_ft": depth, "room": side.room, "required_ft": required,
                           "source": given.source}))
            if side.depth <= check_fit.TOL:
                side.cls = "fail"
            elif short:
                side.cls = "wait" if waits else "fail"
            elif side.depth - required < spare * required:
                side.cls = "report"
                findings.append(Finding(
                    "report", "doorway", side.limiter_key or "%s wall" % side.room, o.id, 0.0, case="door_tight",
                    facts={"what": side.limiter, "depth_ft": side.depth, "room": side.room, "required_ft": required,
                           "spare": spare}))
            else:
                side.cls = "pass"
        worst = [s.cls for s in door.sides if s.cls != NOT_CHECKED] + ["fail"] * bool(stood)
        door.cls = min(worst, key=DOOR_ORDER.index)

    by_id = {o.id: o for o in reg.openings}

    def closed_by(i):
        """Why an opening keeps no room open: what stands in it, or what leaves less than the authority's depth."""
        if blockers[i]:
            return {"opening": i, "stands": tuple(x[1] for x in blockers[i])}
        waits = [undecided.get(key) for key, _, _, _ in short_by[i]]
        waiting = bool(waits) and all(waits) and not unmeasured[i]
        return {"opening": i, "stands": (), "short": tuple((what, depth, room) for _, what, depth, room in short_by[i]),
                "waits": tuple(dict.fromkeys(waits)) if waiting else (), "unmeasured": tuple(unmeasured[i])}

    for r in (r.room for r in reg.rooms):
        out, met = _reaches_out(g, r, shut)
        if out or not _reaches_out(g, r, set())[0]:          # no route at all is the room-exit check's (exits)
            continue
        openings = tuple(o.id for o in reg.openings if o.id in met)
        stands = tuple(dict.fromkeys(key for i in openings for key in
                                     [x[0] for x in blockers[i]] + ([] if blockers[i] else
                                     [x[0] for x in short_by[i]] + ["%s wall" % x for x in unmeasured[i]
                                                                    if x in rooms and _axis(by_id[i]) is not None])))
        failures.append(DoorFailure("room", "door_room_shut", {"required_ft": required,
                                    "openings": tuple(closed_by(i) for i in openings)}, r, openings, stands))
    checked = {d.opening for d in doors}
    return DoorGate(doors, findings, failures, [o.id for o in reg.openings if o.id not in checked], required,
                    spare, given.source if given else "")


# -- sprinkler clearance

# The clear depth below every sprinkler head is lay.rules.sprinkler_clear_ft.
# A room with no head height in the register has its heads taken at its ceiling height.


def sprinkler(state, lay):
    """Each item of equipment or built fixed item whose top falls short of the sprinkler clearance below its room's
    sprinkler heads by more than 0.01 ft, as a Finding of kind "sprinkler": an undecided item waits on its open
    question; otherwise a body the layout placed by this phase fails and any other item is reported. A fixed item of
    the register is not checked, unless a construction item of its id stands: then it is checked and classed as
    placed. Each result's facts hold the heights that decide it, and the bases of the top and of the height above
    it."""
    reg = state.register
    rooms = {r.room: r for r in reg.rooms}
    mine = placed(state, lay)
    undecided = {"#%d" % n: q for n, q in lay.undecided.items()}
    cons = {c.id for c in state.construction}
    bodies = [("#%d" % e.number, e.room, e.h, e.height.basis, None)
              for e in sorted(reg.equipment, key=lambda e: e.number)]
    bodies += [(f.id, f.room, f.z + f.h, f.position.basis, f.z) for f in reg.fixed if f.id in cons]
    found = []
    for name, room, top, basis, z in bodies:
        heads = rooms[room].head_height
        ceiling = rooms[room].height
        clear = (heads or ceiling).value - top
        short = lay.rules.sprinkler_clear_ft - clear
        if short <= check_fit.TOL:
            continue
        if name in undecided:
            cls, question = "wait", undecided[name]
        else:
            cls, question = ("fail" if name in mine else "report"), ""
        under = heads or ceiling
        found.append(Finding(cls, "sprinkler", name, room, round(short, 3), question=question, case="sprinkler_short",
                             facts={"top_ft": top, "top_basis": basis, "raised": bool(z), "heads": bool(heads),
                                    "under_ft": under.value, "under_basis": under.basis, "clear_ft": clear,
                                    "required_ft": lay.rules.sprinkler_clear_ft}))
    return found


# -- installation space

def _bbox(poly):
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    return min(xs), min(ys), max(xs), max(ys)


def _space_fits(w, d, poly):
    """Whether a w x d ft rectangle with its sides along the x and y axes, either way round, lies inside the outline
    `poly` to within 0.01 ft, at a place the search tries. Its edges are tried against every vertex coordinate (the
    largest empty rectangle of a rectilinear room touches the walls)."""
    xs = sorted({v[0] for v in poly})
    ys = sorted({v[1] for v in poly})
    for rw, rd in ((w, d), (d, w)):
        for x in {c for v in xs for c in (v, v - rw)}:
            for y in {c for v in ys for c in (v, v - rd)}:
                if _box_inside(x, y, rw, rd, poly):
                    return True
    if _diagonal(poly):
        # A diagonal wall pushes the best place off every vertex coordinate. The places a box can rest are the
        # crossings of two constraint lines in (x, y): a side on a vertex coordinate, or a corner on a diagonal wall.
        for rw, rd in ((w, d), (d, w)):
            lines = [(1.0, 0.0, c) for v in xs for c in (v, v - rw)] + [(0.0, 1.0, c) for v in ys for c in (v, v - rd)]
            for (ax, ay), (bx, by) in zip(poly, poly[1:] + poly[:1]):
                if ax != bx and ay != by:
                    na, nb = by - ay, ax - bx
                    k = na * ax + nb * ay
                    lines += [(na, nb, k - na * cx - nb * cy) for cx in (0, rw) for cy in (0, rd)]
            for i, (a1, b1, c1) in enumerate(lines):
                for a2, b2, c2 in lines[i + 1:]:
                    det = a1 * b2 - a2 * b1
                    if abs(det) < 1e-9:
                        continue
                    x, y = (c1 * b2 - c2 * b1) / det, (a1 * c2 - a2 * c1) / det
                    if _box_inside(x, y, rw, rd, poly):
                        return True
    return False


def _diagonal(poly):
    return any(a[0] != b[0] and a[1] != b[1] for a, b in zip(poly, poly[1:] + poly[:1]))


def _box_inside(x, y, rw, rd, poly):
    """Whether the box at (x, y), rw x rd ft, lies inside `poly` (check_fit.inside)."""
    return check_fit.inside((x, y, x + rw, y + rd), poly)


def _scaled(poly, k):
    x0, y0, x1, y1 = _bbox(poly)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    return [(cx + (x - cx) * k, cy + (y - cy) * k) for x, y in poly]


def clearance(state, lay, fits_out=None):
    """Each machine whose installation space does not fit its room's outline, as a Finding of kind "clearance" classed
    as the sprinkler gate classes its results. Only the outline is tried: nothing standing in the room is considered.
    A space that fits an estimated outline but not that outline scaled down by the scale uncertainty is reported,
    whoever placed the machine. Each result's facts hold the space and the room's overall size, with the bases of the
    space and the outline. A list given as `fits_out` is filled with a record for each machine whose space fits and
    gives no finding."""
    reg = state.register
    rooms = {r.room: r for r in reg.rooms}
    mine = placed(state, lay)
    undecided = {"#%d" % n: q for n, q in lay.undecided.items()}
    found = []
    for e in sorted(reg.equipment, key=lambda e: e.number):
        if e.install is None:
            continue
        name, room = "#%d" % e.number, rooms[e.room]
        (w, d), size = e.install.value, _bbox(room.outline)
        fits = _space_fits(w, d, room.outline)
        tight = fits and _est(room.outline_dim) and not _space_fits(w, d, _scaled(room.outline, 1 - lay.rules.scale))
        facts = {"w_ft": w, "d_ft": d, "basis": e.install.basis, "room_w_ft": size[2] - size[0],
                 "room_d_ft": size[3] - size[1], "outline_basis": room.outline_dim.basis}
        if fits and not tight:
            if fits_out is not None:
                fits_out.append({"case": "install_fits", "key": name, "room": e.room, **facts})
            continue
        if tight:
            cls, question, case = "report", "", "install_tight"
            facts["parent"] = _parent(state, e.room)
        else:
            case = "install_no_fit"
            if name in undecided:
                cls, question = "wait", undecided[name]
            else:
                cls, question = ("fail" if name in mine else "report"), ""
        found.append(Finding(cls, "clearance", name, e.room, 0.0, question=question, case=case, facts=facts))
    return found


def no_installation_space(state):
    """The numbers of the equipment with no installation space in the register: listed, neither passed nor failed."""
    return sorted(e.number for e in state.register.equipment if e.install is None)


# -- the shower and eyewash lists: no figure is set and they gate nothing (conflicts() fails an overlap with a
# station in the last phase)

STATION_WORDS = ("shower", "eyewash")
STATION_NEAREST = 3


@dataclass
class Station:
    id: str
    name: str
    room: str
    nearest: list            # [(item, distance in in.)], by the rounded distance, then the item's text


def _gap(a, b):
    """The plan distance (ft) between two rectangles (x0, y0, x1, y1); 0 when they touch or overlap."""
    dx = max(0.0, a[0] - b[2], b[0] - a[2])
    dy = max(0.0, a[1] - b[3], b[1] - a[3])
    return (dx * dx + dy * dy) ** 0.5


def stations(state, n=STATION_NEAREST):
    """Each fixed item of a phase state, existing or built by the layout, whose kind or label holds a word of
    STATION_WORDS, with the `n` items of equipment in its own room nearest it in plan and their distance in inches,
    measured between bounding rectangles: a round body is taken by its width and depth, so its distance can be
    understated and the order can differ from the true one. Distances are rounded to 3 places before they are ordered,
    and a tie goes by "#<number> <name>" as text, which also decides which items are listed. It is a list for a
    person to look at: it sets no figure and does not gate."""
    reg = state.register
    out = []
    for f in sorted(reg.fixed, key=lambda f: f.id):
        if not any(w in ("%s %s" % (f.kind, f.label)).lower() for w in STATION_WORDS):
            continue
        box = check_fit.footprint(f)
        near = sorted((round(_gap(box, check_fit.footprint(e)) * 12, 3), "#%d %s" % (e.number, e.name))
                      for e in reg.equipment if e.room == f.room)[:n]
        nearest = [(name, d) for d, name in near]
        out.append(Station(f.id, _fixed_name(f), f.room, nearest))
    return out


@dataclass
class Cover:
    room: str
    lacks: list              # "shower", "eyewash": what the room has no station of its own for
    served: list             # [(kinds, station id, its room, route step ids)]: the station chosen for each lack reached


def coverage(state):
    """Each room of a phase state with no shower or no eyewash of its own, with, for each lack that a route through
    the openings reaches, one station and that route's step ids. A route that does not use the corridor (a step of
    its own) comes first, then the fewest openings, then the shortest plan distance rounded to 3 places; a tie goes by
    the step ids, then the station's id, as text. Like stations(), a list for a
    person to look at: it sets no figure and does not gate."""
    reg = state.register
    g = graph(reg)
    fixed = sorted(reg.fixed, key=lambda f: f.id)
    out = []
    for room in (r.room for r in reg.rooms):
        have = {k for f in fixed if f.room == room for k in _serves(f)}
        lacks = [k for k in STATION_WORDS if k not in have]
        if not lacks:
            continue
        best = {}
        for k in lacks:
            options = []
            for f in (f for f in fixed if k in _serves(f)):
                for r in _routes(g, room, f.room):
                    ids = [s.id for s in _steps(r, reg.corridor_width)]
                    # a route that does not use the corridor first, then the fewest openings, then the shortest plan
                    # distance, rounded, from the first door through the doors to the station; ties go by ids
                    pts = [_centre(o) for o, _, _ in r] + [(f.x, f.y)]
                    length = sum(((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** 0.5 for a, b in zip(pts, pts[1:]))
                    options.append(("corridor" in ids, len(r), round(length, 3), ids, f.id, f.room))
            if options:
                *_, ids, fid, froom = min(options)
                best[k] = (fid, froom, ids)
        served = []
        for k in lacks:
            if k not in best:
                continue
            same = [j for j in lacks if best.get(j) == best[k]]
            if same[0] != k:
                continue
            served.append((same, *best[k]))
        out.append(Cover(room, lacks, served))
    return out


def _serves(f):
    """What a fixed item serves as a station: ["shower"], ["eyewash"], both or neither."""
    text = ("%s %s" % (f.kind, f.label)).lower()
    return [w for w in STATION_WORDS if w in text]


def _parent(state, room):
    """The room a half of a split room was cut from; any other room is itself."""
    return next((r for r, pair in state.split.items() if room in pair), room)


def _est(dim):
    return dim is not None and dim.basis == "estimated"


# -- one report per phase

# The list to measure is ranked by the number of results each estimate decides (spec phase-reports); a tie goes to
# the gravest result it decides: a failure, any other non-passing door path, a wait on an open question, an undetermined
# result, then a report.
SEVERITY = ("fail", "estimates", "wait", "undetermined", "report")


@dataclass(frozen=True)
class Result:
    """One result a value decides. One result is one (check, items, phase); a writer words its label from its check,
    items, class and case."""
    check: str               # a Finding's kind, "placement", "door path", "exit", "way out" or "doorway unchecked"
    items: tuple             # ids (item, pair, room, partition, openings), "<room> wall" or an unchecked leg's name
    phase: object            # a phase of lay.phases, or measure_list.TODAY for the fit check of today
    cls: str                 # one of SEVERITY
    case: str = ""           # what the label tells apart beyond those: a door path's verdict, "leg_not_checked"
    amount: float = None     # today's fit findings only: past the wall or overlap in ft, encroachment in inches


@dataclass
class Measure:
    what: str                # what to measure: an id or a room, and the dimension
    value: str               # with its unit, or "as drawn" for an outline; "TBD" when unmeasured
    basis: str
    source: str
    results: list            # the Results it decides


@dataclass
class PhaseReport:
    phase: int
    changes: list            # records of a case: what the phase moves, moves out, builds and takes out
    failures: list           # in gate order: each gate's records, from placement to installation space
    waiting: list            # Findings waiting on an open question, of any gate that gives one
    reported: list           # Findings: conflicts between bodies the layout has not placed by this phase
    door_paths: list
    egress: Egress
    doorway: DoorGate
    exits: list              # room-exit records, of a case and a room (also in `failures`)
    sprinkler: list          # Findings
    sprinkler_required: float  # the clear depth below the heads in ft that the sprinkler gate judged with
    clearance: list          # Findings: a space that does not fit, or fits an estimated outline only within scale
    fits: list               # records: an installation space that fits its room and gives no Finding
    no_space: list           # numbers of the equipment with no installation space in the register
    stations: list
    coverage: list           # Covers: rooms with no shower or eyewash of their own
    measure: list            # Measures, most results decided first
    undetermined: list       # Findings only a panel's unconfirmed working-space width decides
    panel_width: object      # the authority's working-space width (a Dim), or None while TBD
    state: object            # the phase state the gates judged, for the writer


def _body_estimates(state, key):
    """The estimated plan dimensions of a body (an item, fixed item, construction or opening id): footprint, position,
    or an opening's clear width and position, as (what, value, basis, source). Heights are not included."""
    reg = state.register
    out = []
    e = next((x for x in reg.equipment if "#%d" % x.number == key), None)
    if e is not None:
        if _est(e.footprint):
            out.append(("%s footprint" % key, "%g × %g ft" % (e.w, e.d), e.footprint.basis, e.footprint.source))
        if _est(e.position):
            out.append(("%s position" % key, "(%g, %g) ft" % (e.x, e.y), e.position.basis, e.position.source))
        return out
    part = next((c for c in state.construction if c.id == key and c.kind == "partition"), None)
    if part is not None:
        if _est(part.position):
            out.append(("%s position" % key, "y = %g ft" % part.line[0][1], part.position.basis,
                        part.position.source))
        return out
    f = next((x for x in reg.fixed if x.id == key), None)
    if f is not None:
        if _est(f.position):
            out.append(("%s position" % key, "(%g, %g) ft" % (f.x, f.y), f.position.basis, f.position.source))
        return out
    o = next((x for x in reg.openings if x.id == key), None)
    if o is not None and _est(o.clear_width):        # one basis covers the opening's width and its place
        out.append(("%s clear width" % key, _ft(o.clear_width.value), o.clear_width.basis, o.clear_width.source))
        out.append(("%s position" % key, "(%g, %g) to (%g, %g) ft" % (o.p1 + o.p2), o.clear_width.basis,
                    o.clear_width.source))
    return out


def _height_estimates(state, key, room):
    reg = state.register
    out = []
    e = next((x for x in reg.equipment if "#%d" % x.number == key), None)
    if e is not None and _est(e.height):
        out.append(("%s height" % key, "%g ft" % e.h, e.height.basis, e.height.source))
    f = next((x for x in reg.fixed if x.id == key), None)
    if f is not None and _est(f.position):
        out.append(("%s height" % key, "%g ft to its top" % (f.z + f.h), f.position.basis, f.position.source))
    r = reg.room(room)
    if r.head_height is not None:                   # the heads the gate used, in place of the ceiling
        if _est(r.head_height):
            out.append(("%s head height" % _parent(state, room), "%g ft" % r.head_height.value,
                        r.head_height.basis, r.head_height.source))
    elif _est(r.height):
        out.append(("%s ceiling height" % _parent(state, room), "%g ft" % r.height.value, r.height.basis,
                    r.height.source))
    return out


def _span_estimates(state, a, b):
    """The estimated heights that make two bodies' spans meet where one of them is mounted: a mounted body's row
    holds both its mounting height and its height, and the other body must reach it. Two bodies on the floor meet
    whatever their heights, and no ceiling or sprinkler head decides an overlap."""
    reg = state.register
    if not any(f.id in (a, b) and f.z > 0 for f in reg.fixed):
        return []
    out = []
    for key in (a, b):
        e = next((x for x in reg.equipment if "#%d" % x.number == key), None)
        if e is not None and _est(e.height):
            out.append(("%s height" % key, "%g ft" % e.h, e.height.basis, e.height.source))
        f = next((x for x in reg.fixed if x.id == key), None)
        if f is not None and _est(f.position):
            value = "%g to %g ft" % (f.z, f.z + f.h) if f.z else "%g ft to its top" % f.h
            out.append(("%s height" % key, value, f.position.basis, f.position.source))
    return out


def _at_station(state, f):
    """Whether a Finding is an overlap with an emergency shower or eyewash."""
    return f.kind == "overlap" and any(x.id in (f.a, f.b) and _serves(x) for x in state.register.fixed)


def _opening_estimates(state, rooms):
    return [m for o in state.register.openings if {o.room_a, o.room_b} & set(rooms)
            for m in _body_estimates(state, o.id)]


def _outline_estimates(state, room):
    r = state.register.room(room)
    if not _est(r.outline_dim):
        return []
    return [("%s outline" % _parent(state, room), "as drawn", r.outline_dim.basis, r.outline_dim.source)]


def _closer_estimates(state, key, openings):
    """The estimates of what closes or shortens one of `openings` (ids): a body, a partition or "<room> wall"."""
    if not key.endswith(" wall"):
        return _body_estimates(state, key)
    room = key[:-len(" wall")]
    out = _outline_estimates(state, room)
    parent = _parent(state, room)
    # a half's depth north or south may end at the partition's cut line, beside the partition itself
    axes = [_axis(o) for o in state.register.openings if o.id in openings]
    if parent != room and any(a is not None and a[0] == 0 for a in axes):
        out += [m for c in state.construction if c.kind == "partition" and c.room == parent
                for m in _body_estimates(state, c.id)]
    return out


def _natural(what):
    """A sort key that puts the names of items in the order of their numbers."""
    head, _, rest = what.partition(" ")
    return (0, int(head[1:]), rest) if head[1:].isdecimal() else (1, 0, what)


def _changes(state, lay):
    """A record for each kind of change the phase makes, with what takes part; none for a kind it has none of."""
    moves = [(m.number, m.to_room) for m in lay.moves if m.phase == state.phase and m.action == "move"]
    outs = [m.number for m in lay.moves if m.phase == state.phase and m.action == "out"]
    built = [(c.id, c.label, c.room) for c in state.construction if c.phase == state.phase]
    out = []
    if moves:
        out.append({"case": "moves", "moves": moves})
    if outs:
        out.append({"case": "outs", "numbers": outs})
    if built:
        out.append({"case": "built", "items": built})
    # an interim item leaves in the phase after its last (until_phase)
    taken = [(c.id, c.label, c.room) for c in lay.construction
             if c.until_phase is not None and c.until_phase + 1 == state.phase]
    if taken:
        out.append({"case": "taken_out", "items": taken})
    return out


def _finding_result(f, phase):
    """A Finding as a Result: a conflict is about its pair; an egress, sprinkler or clearance result about its item
    (its second body is the lane or the room)."""
    items = (f.a,) if f.kind in ("egress", "sprinkler", "clearance") else (f.a, f.b)
    return Result(f.kind, items, phase, f.cls)


def _ranked_results(results):
    """What the list to measure counts of a value's results: as many as they have labels."""
    return {(r.check, r.items, r.cls, r.case) for r in results}


def phase_report(before, state, lay):
    """Every gate on one phase state, and the estimates it lists for its results. That is not every estimate a result
    rests on: for an overlap, heights are listed only at a shower or eyewash, and a "report" conflict lists nothing
    unless it is such an overlap."""
    reg = state.register
    measure = {}

    def decide(estimates, result):
        for what, value, basis, source in estimates:
            m = measure.setdefault(what, Measure(what, value, basis, source, []))
            if result not in m.results:
                m.results.append(result)

    failures, waiting, reported, undetermined = [], [], [], []
    for x in placement(state, lay):
        key = x["key"]
        failures.append(x)
        room = next(x for x in reg.equipment + reg.fixed
                    if ("#%d" % x.number if hasattr(x, "number") else x.id) == key).room
        r = reg.room(room)
        est = _body_estimates(state, key)
        if _est(r.outline_dim):
            est.append(("%s outline" % _parent(state, room), "as drawn", r.outline_dim.basis, r.outline_dim.source))
        decide(est, Result("placement", (key,), state.phase, "fail"))

    for f in conflicts(state, lay):
        station = _at_station(state, f)
        if f.cls == "report":
            reported.append(f)
            # the fit report lists what its own pairs rest on, and it takes no mounted item into an overlap (it does
            # test a mounted item's clear zone): a station's overlap lists its estimates here
            if not station:
                continue
        elif f.cls == "fail":
            failures.append(f)
        elif f.cls == "wait":
            waiting.append(f)
        else:
            undetermined.append(f)
        est = _body_estimates(state, f.a) + _body_estimates(state, f.b)
        if station:
            est += _span_estimates(state, f.a, f.b)
        if f.kind == "encroachment":
            owner = next(x for x in reg.fixed if x.id == f.b)
            if _est(owner.clear_depth):
                est.append(("%s clear zone depth" % f.b, "%g ft" % owner.clear_depth.value, owner.clear_depth.basis,
                            owner.clear_depth.source))
        decide(est, _finding_result(f, state.phase))

    paths = door_paths(before, state, lay)
    for d in paths:
        if d.cls == "fail":
            failures.append(d)
        if d.cls != "pass":
            decide([(w, "TBD" if v is None else _ft(v), b, s) for w, v, b, s in d.measure],
                   Result("door path", ("#%d" % d.number,), state.phase, "fail" if d.cls == "fail" else "estimates",
                          d.verdict))

    lane = egress(state, lay)
    door = next((o for o in reg.openings if o.id == lane.stand_in), None)
    door_width = []
    if door is not None and _est(door.clear_width):
        door_width = [("%s clear width" % door.id, _ft(door.clear_width.value), door.clear_width.basis,
                       door.clear_width.source)]
    # the outlines that set the passage leg's line
    outlines = [("%s outline" % n, "as drawn", r.outline_dim.basis, r.outline_dim.source)
                for n in lay.rules.passage_walls for r in _beside(reg, n, state.split)[:1] if _est(r.outline_dim)]
    # the doors that set each leg's line: the passage leg ends at the first, the lane room's runs from it to the last
    first_door, last_door = ([m for m in _body_estimates(state, i) if m[0].endswith(" position")]
                             for i in lay.rules.lane_doors)
    passage_line, main_line = outlines + first_door, first_door + last_door
    passage_rooms = lane.legs[0].rooms
    in_passage = {"#%d" % e.number for e in reg.equipment if e.room in passage_rooms}
    in_passage |= {x.id for x in reg.fixed if x.room in passage_rooms}
    in_passage_walls = {c.id for c in state.construction if c.kind == "partition" and c.room == lay.rules.passage_room}
    for x in lane.failures:
        failures.append(x)
        if x.about == "passage" and x.estimated:
            decide(passage_line + door_width,
                   Result("egress", ("the passage leg",), state.phase, "fail", "leg_not_checked"))
        elif x.about == lay.rules.lane_room and x.estimated:
            walls = [m for m in outlines if m[0] in {"%s outline" % n for n in x.walls}]
            decide(main_line + walls + door_width,
                   Result("egress", ("the %s leg" % lay.rules.lane_room,), state.phase, "fail", "leg_not_checked"))
        elif x.about == "partition":
            line = passage_line if x.part in in_passage_walls else main_line
            decide(_body_estimates(state, x.part) + line + door_width,
                   Result("egress", (x.part,), state.phase, "fail"))
    for f in lane.findings:
        if f.cls == "fail":
            failures.append(f)
        elif f.cls == "wait":
            waiting.append(f)
        est = _body_estimates(state, f.a) + door_width + (passage_line if f.a in in_passage else main_line)
        decide(est, _finding_result(f, state.phase))

    exit_failures = []
    for x in exits(state):
        failures.append(x)
        exit_failures.append(x)
        room = x["room"]
        parent = _parent(state, room)
        rooms = state.split.get(parent, (room,))
        est = _opening_estimates(state, rooms)
        part = next((c for c in state.construction if c.kind == "partition" and c.room == parent), None)
        if part is not None:
            est = _body_estimates(state, part.id) + est
        decide(est, Result("exit", (room,), state.phase, "fail"))

    gate = doorways(state, lay)
    for f in gate.findings:
        if f.cls == "fail":
            failures.append(f)
        elif f.cls == "wait":
            waiting.append(f)
        decide(_closer_estimates(state, f.a, (f.b,)) + _body_estimates(state, f.b), _finding_result(f, state.phase))
    # no estimate is listed for a verdict that waits only on the authority: no tape reading gives the depth
    to_correct = {i for x in gate.failures if x.about == "unchecked" and not x.tapeable for i in x.openings}
    for x in gate.failures:
        failures.append(x)
        if x.about == "room":
            est = [m for key in x.bodies for m in _closer_estimates(state, key, x.openings)]
            est += [m for i in x.openings if i not in to_correct for m in _body_estimates(state, i)]
            decide(est, Result("way out", (x.room,), state.phase, "fail"))
        elif x.tapeable:
            est = [m for i in x.openings for m in _body_estimates(state, i)]
            est += [m for room in x.rooms for m in _outline_estimates(state, room)]
            decide(est, Result("doorway unchecked", x.openings, state.phase, "fail"))

    sprinkled = sprinkler(state, lay)
    for f in sprinkled:
        if f.cls == "fail":
            failures.append(f)
        elif f.cls == "wait":
            waiting.append(f)
        decide(_height_estimates(state, f.a, f.b), _finding_result(f, state.phase))

    fitting = []
    spaced = clearance(state, lay, fitting)
    for f in spaced:
        if f.cls == "fail":
            failures.append(f)
        elif f.cls == "wait":
            waiting.append(f)
        room = reg.room(f.b)
        est = []
        if _est(room.outline_dim):
            est.append(("%s outline" % _parent(state, f.b), "as drawn", room.outline_dim.basis, room.outline_dim.source))
        e = next(x for x in reg.equipment if "#%d" % x.number == f.a)
        if _est(e.install):
            est.append(("%s installation space" % f.a, "%g × %g ft" % e.install.value, e.install.basis,
                        e.install.source))
        decide(est, _finding_result(f, state.phase))

    ranked = sorted(measure.values(), key=lambda m: (
        -len(_ranked_results(m.results)), min(SEVERITY.index(r.cls) for r in m.results), m.value == "TBD",
        _natural(m.what)))
    return PhaseReport(state.phase, _changes(state, lay), failures, waiting, reported, paths, lane, gate, exit_failures,
                       sprinkled, lay.rules.sprinkler_clear_ft, spaced, fitting, no_installation_space(state), stations(state), coverage(state),
                       ranked, undetermined, reg.panel_working_width,
                       state)


def phases(reg, lay):
    """The PhaseReport of each phase of the layout."""
    out = []
    before = layout.state(reg, lay, -1)
    for n in lay.phases:
        state = layout.state(reg, lay, n)
        out.append(phase_report(before, state, lay))
        before = state
    return out
