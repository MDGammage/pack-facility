"""The fit check: equipment outside its room, overlaps and clear zones, from a register.

The check returns records and builds no sentence; the product words them, and decides what fails its build.

An equipment footprint, at its placement and rotation, that lies outside its room's outline is a failure, with the item,
the room and how far it extends past the wall in feet. The other records are:
- overlaps: pairs of footprints that overlap in plan (equipment with equipment, and with floor-standing fixed items),
  with the overlap in feet (the smaller of the two axis overlaps);
- encroachments: equipment inside a fixed item's clear zone, in inches; a panel's zone at its confirmed width;
- undetermined: equipment in a panel's zone only at the stated width, which the authority has not confirmed: neither
  clear nor an encroachment;
- to_measure: every estimated dimension that takes part in one of the three, most conflicts first;
- assumed_heights: the ceilings that are estimates, and the cranes' heights;
- tbd: criteria the authority has not given: each panel's working-space width while the register has none from it, and
  the approach to each shower and eyewash.
Overlaps, encroachments and undetermined cases are reported, not failed: what exists is drawn from approximate
positions.

A register that repeats a room, an equipment number or a fixed id, or has a fixed id beginning "#", is refused with
the register's RegisterError, which names the file and the id: the results are keyed by these ids.
"""
import collections

from . import zones
from .register import RegisterError

TOL = 0.01
_EDGE = TOL + 1e-9    # the inside test's TOL, with float roundoff: 31.01 - 31 is 0.010000000000001563
STATION_WORDS = ("shower", "eyewash")   # as the layout gates recognise a station


def footprint(e):
    """(x0, y0, x1, y1) of an equipment or fixed item in plan (a round item by its bounding square)."""
    ex, ey = e.extent() if hasattr(e, "extent") else (e.w, e.d)
    return (e.x - ex / 2, e.y - ey / 2, e.x + ex / 2, e.y + ey / 2)


def _dist_to_poly(pt, poly):
    best = None
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        dx, dy = x2 - x1, y2 - y1
        t = max(0.0, min(1.0, ((pt[0] - x1) * dx + (pt[1] - y1) * dy) / (dx * dx + dy * dy or 1)))
        px, py = x1 + t * dx, y1 + t * dy
        d = ((pt[0] - px) ** 2 + (pt[1] - py) ** 2) ** 0.5
        best = d if best is None else min(best, d)
    return best


def _corner_excess(box, poly):
    """How far (ft) the box's corners, and the polygon's corners strictly inside it, show it to reach past `poly`. It
    misses a wall that runs through the box between them, so inside() adds to it."""
    x0, y0, x1, y1 = box
    worst = 0.0
    for c in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        if not zones._inside(c, poly):
            d = _dist_to_poly(c, poly)
            if d > _EDGE:
                worst = max(worst, d)
    for vx, vy in poly:
        if x0 + _EDGE < vx < x1 - _EDGE and y0 + _EDGE < vy < y1 - _EDGE:
            worst = max(worst, min(vx - x0, x1 - vx, vy - y0, y1 - vy))
    return worst


def _wall_crosses(box, poly):
    """Whether a wall of `poly` runs through the inside of `box` (shrunk by the tolerance). A notch whose vertices lie
    on the box's edges puts no corner outside, so each wall is cut at the box's sides and every piece's midpoint is
    tried."""
    x0, y0, x1, y1 = box[0] + _EDGE, box[1] + _EDGE, box[2] - _EDGE, box[3] - _EDGE
    for (ax, ay), (bx, by) in zip(poly, poly[1:] + poly[:1]):
        cuts = {0.0, 1.0}
        for c, a, b in ((x0, ax, bx), (x1, ax, bx), (y0, ay, by), (y1, ay, by)):
            if a != b and min(a, b) < c < max(a, b):
                cuts.add((c - a) / (b - a))
        ts = sorted(cuts)
        for u, v in zip(ts, ts[1:]):
            m = (u + v) / 2
            mx, my = ax + m * (bx - ax), ay + m * (by - ay)
            if x0 < mx < x1 and y0 < my < y1:
                return True
    return False


def inside(box, poly):
    """Whether the rectangle lies inside the polygon, to within TOL: its corners are inside and no polygon corner is
    strictly inside it, no wall runs through it, and its centre is inside (a box filling a notch has its corners on
    the walls and its centre outside)."""
    x0, y0, x1, y1 = box
    return (_corner_excess(box, poly) <= _EDGE and not _wall_crosses(box, poly)
            and zones._inside(((x0 + x1) / 2, (y0 + y1) / 2), poly))


def outside_by(box, poly):
    """How far (ft) a rectangle reaches past a polygon's wall: 0 exactly when inside() is true, else above 0.

    The figure is the largest of _corner_excess, TOL, and the greatest distance to the walls among sample points of
    the box that lie outside (its edges, the polygon's vertex coordinates within it, and the midpoints between
    neighbours, in x and y). The sample can understate the deepest point of an unusual shape."""
    if inside(box, poly):
        return 0.0
    x0, y0, x1, y1 = box
    samples = []
    for lo, hi, axis in ((x0, x1, 0), (y0, y1, 1)):
        at = sorted({lo, hi} | {v[axis] for v in poly if lo < v[axis] < hi})
        samples.append(at + [(a + b) / 2 for a, b in zip(at, at[1:])])
    deepest = [_dist_to_poly((x, y), poly) for x in samples[0] for y in samples[1]
               if not zones._inside((x, y), poly)]
    return max([_corner_excess(box, poly), TOL] + deepest)


def overlap(a, b):
    ox = min(a[2], b[2]) - max(a[0], b[0])
    oy = min(a[3], b[3]) - max(a[1], b[1])
    return min(ox, oy) if ox > TOL and oy > TOL else 0.0


def _check_ids(reg):
    """Refuse a register, however it was made, in which an id names two rows or a fixed item takes an item's mark."""
    for fname, what, ids in (("rooms.csv", "room %s", [str(r.room).strip() for r in reg.rooms]),
                             ("equipment.csv", "item #%s", [e.number for e in reg.equipment]),
                             ("fixed.csv", "id %s", [str(f.id).strip() for f in reg.fixed])):
        twice = [i for i, n in collections.Counter(ids).items() if n > 1]
        if twice:
            raise RegisterError("%s: %s is given twice" % (fname, what % twice[0]))
    marked = [f.id for f in reg.fixed if str(f.id).strip().startswith("#")]
    if marked:
        raise RegisterError("fixed.csv: id %s begins with #, the mark of equipment" % marked[0])


def check(reg):
    _check_ids(reg)
    failures = []
    outlines = {r.room: r.outline for r in reg.rooms}
    for e in sorted(reg.equipment, key=lambda e: e.number):
        past = outside_by(footprint(e), outlines[e.room])
        if past > 0:
            failures.append({"case": "outside_room", "number": e.number, "name": e.name, "room": e.room,
                             "past_ft": past})
    tag = {}
    bodies = []
    for e in reg.equipment:
        bodies.append(("#%d" % e.number, e, footprint(e)))
        tag["#%d" % e.number] = ("#%d %s" % (e.number, e.name), e)
    for f in reg.fixed:
        if f.z == 0 and f.h > 0.1:           # floor-standing: a wall drop or a drain does not block a footprint
            bodies.append((f.id, f, footprint(f)))
            tag[f.id] = ("%s %s" % (f.id, f.kind), f)
    overlaps = []
    for i, (na, a, ba) in enumerate(bodies):
        for nb, b, bb in bodies[i + 1:]:
            if not na.startswith("#") and not nb.startswith("#"):
                continue
            o = overlap(ba, bb)
            if o > 0:
                overlaps.append({"a": na, "b": nb, "overlap_ft": round(o, 3)})
    overlaps.sort(key=lambda o: (-o["overlap_ft"], o["a"], o["b"]))
    encroachments, undetermined = [], []
    for f in reg.fixed:
        if not f.clear_side:
            continue
        confirmed, stated = zone_boxes(f, reg.panel_working_width)
        for e in reg.equipment:
            o = overlap(footprint(e), confirmed)
            found = encroachments
            if not o:
                o, found = overlap(footprint(e), stated), undetermined
            if o > 0:
                found.append({"item": "#%d" % e.number, "fixed": f.id, "inches": round(o * 12, 1)})
    for found in (encroachments, undetermined):
        found.sort(key=lambda x: (-x["inches"], x["item"]))
    counts = collections.Counter()
    for conflict in [(o["a"], o["b"]) for o in overlaps] + [(x["item"], x["fixed"])
                                                           for x in encroachments + undetermined]:
        for name in conflict:
            obj = tag.get(name, (None, None))[1] or next((f for f in reg.fixed if f.id == name), None)
            if hasattr(obj, "footprint") and obj.footprint.basis == "estimated":
                counts[name + " footprint"] += 1
            if obj is not None and obj.position.basis == "estimated":
                counts[name + " position"] += 1
    to_measure = [{"what": w, "conflicts": n} for w, n in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))]
    assumed = [{"case": "ceiling_height", "room": r.room, "height_ft": r.height.value, "source": r.height.source,
                "head_height_given": r.head_height is not None}
               for r in reg.rooms if r.height.basis == "estimated"]
    assumed += [{"case": "crane_height", "id": f.id, "kind": f.kind, "z_ft": f.z, "source": f.position.source}
                for f in reg.fixed if "crane" in f.kind]
    tbd = []
    if reg.panel_working_width is None:
        for f in (f for f in reg.fixed if f.clear_width is not None):
            width = zones.stated_width(f, None)
            tbd.append({"case": "working_space_width", "id": f.id, "kind": f.kind, "room": f.room,
                        "width_ft": width.value, "basis": width.basis})
    tbd += [{"case": "station_approach", "id": f.id, "kind": f.kind, "room": f.room} for f in reg.fixed
            if any(w in ("%s %s" % (f.kind, f.label)).lower() for w in STATION_WORDS)]
    return failures, {"overlaps": overlaps, "encroachments": encroachments, "undetermined": undetermined,
                      "to_measure": to_measure, "assumed_heights": assumed, "tbd": tbd,
                      "names": {k: v[0] for k, v in tag.items()}}


def zone_boxes(f, figure):
    """A fixed item's clear zone in plan at its confirmed and at its stated width, each (x0, y0, x1, y1)."""
    boxes = []
    for width in (zones.confirmed_width(f, figure), zones.stated_width(f, figure)):
        boxes.append(zones.zone_rect(f, width))
    return boxes
