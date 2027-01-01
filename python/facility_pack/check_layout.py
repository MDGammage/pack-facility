"""The placement, conflict and door-path gates, run on a phase state of a layout (layout.state).

Each gate takes a phase state and the layout it was formed from, and returns what it found; it builds no report. The
figures a gate judges with are the layout's (lay.rules) and the authority's, which reach the gates through the
register and the layout.
- placement: an item the layout places lies inside its new room, including either half of a split room;
- conflicts: overlaps, clear-zone encroachments and partition conflicts, each classed by its cause: "fail" when the
  layout placed one of the bodies, "wait" when an undecided item takes part (it waits on that item's open question),
  and "report" when only items that never move take part. Whoever placed it, what meets a panel's zone only at the
  stated width, which the authority has not confirmed, is "undetermined". An overlap with an emergency shower or
  eyewash is looked for against every body, mounted or not, and in the last phase it fails whoever placed either one;
- door paths: each move between rooms is routed through the openings by the route whose narrowest opening is
  widest, and compared with the item's narrowest plan dimension and its height.
"""
from dataclasses import dataclass

from . import check_fit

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

    def add(kind, a, b, amount, case, facts, strip=False, obstructs=False):
        waits = [] if strip or obstructs else [undecided[x] for x in (a, b) if x in undecided]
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
            add("opening", c.what, c.partition, 0.0, "opening_cut", {"opening_kind": o.kind, "room": c.room})
            continue
        body = next((e for e in reg.equipment if "#%d" % e.number == c.what), None) \
            or next(f for f in reg.fixed if f.id == c.what)
        o = check_fit.overlap(check_fit.footprint(body), _wall(cons[c.partition]))
        add("partition", c.what, c.partition, o, "partition", {"overlap_ft": o})
    return found


CORRIDOR, EXTERIOR = "outside", "exterior"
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


STATION_WORDS = ("shower", "eyewash")


def _serves(f):
    """What a fixed item serves as a station: ["shower"], ["eyewash"], both or neither."""
    text = ("%s %s" % (f.kind, f.label)).lower()
    return [w for w in STATION_WORDS if w in text]
