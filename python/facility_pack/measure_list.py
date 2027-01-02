"""The values of a site that decide a result, their ranking and what to measure first.

collect() gives the estimated and unmeasured values the fit check and the phase reports list behind their results, and
the blank head height behind a sprinkler result; rank_key() orders them. select_first() picks, from the values a
product asks for, those that decide a result and those the product's own priorities name. _walls() gives a plan
rectangle's distance from the nearer west or east and the nearer south or north wall it faces, slanted walls not
counted. The list holds no position of a built item or partition unless its id has a space in it (such an id is split,
and one beginning "the " is taken for the corridor clear width, with no position listed), is an opening's, or is
"#<number>" of an item of equipment. Today's values are looked up by id (equipment as "#<number>", a fixed item by its
own), and the fit check, which collect() runs first, refuses a register in which an id would name two of them. A value
it does not name is not thereby right.
"""
from dataclasses import dataclass

from . import check_fit, check_layout

WALL = {"W": "west", "E": "east", "S": "south", "N": "north"}


def _walls(poly, box):
    """The distances from a plan box (x0, y0, x1, y1) inside a room: {side: ft} for the nearer of the west and east
    walls measured to, and of the south and north, each square to a north-south or east-west wall segment the box
    faces. A slanted wall, or one the box crosses by more than 0.01 ft, is not measured to, so the side given may not
    be the nearest wall."""
    x0, y0, x1, y1 = box
    segs = list(zip(poly, poly[1:] + poly[:1]))
    gaps = {}
    for (ax, ay), (bx, by) in segs:
        if ax == bx and min(ay, by) < y1 and max(ay, by) > y0:        # a north-south wall beside the box
            if ax <= x0 + 0.01:
                gaps["W"] = min(gaps.get("W", 1e9), x0 - ax)
            if ax >= x1 - 0.01:
                gaps["E"] = min(gaps.get("E", 1e9), ax - x1)
        if ay == by and min(ax, bx) < x1 and max(ax, bx) > x0:        # an east-west wall above or below the box
            if ay <= y0 + 0.01:
                gaps["S"] = min(gaps.get("S", 1e9), y0 - ay)
            if ay >= y1 - 0.01:
                gaps["N"] = min(gaps.get("N", 1e9), ay - y1)
    out = {}
    for a, b in (("W", "E"), ("S", "N")):
        sides = [s for s in (a, b) if s in gaps]
        if sides:
            s = min(sides, key=lambda k: gaps[k])
            out[s] = max(gaps[s], 0.0)
    return out


def _phases(ns):
    ns = sorted(ns)
    return ("Phase %d" % ns[0]) if len(ns) == 1 else "Phases " + ", ".join(str(n) for n in ns)


TODAY = "today"                 # the phase of a fit-check result: the site as it is, a state of its own


@dataclass
class Deciding:
    """A value that decides results."""
    results: list               # check_layout.Result: today's fit findings first, then each phase's
    blank: bool = False         # not measured and not estimated either


def collect(reg, lay):
    """{(key, what): Deciding} for the values of today's fit findings, those the phase reports list behind their
    results (except a position a move gives, any position under the "#<number>" of an item from the phase it moves, or
    one of a built item or partition that the module docstring says is not held), and the blank head height of a room with a sprinkler result. A report does not list every estimate
    a result turns on. key is an item's, fixed item's, opening's or construction item's id, a room, or "corridor";
    what is the dimension as the gates name it (footprint, position, height, clear width, clear zone depth, outline,
    ceiling height, ...). Today's values are looked up by id, as the module docstring says. In the values taken from a
    phase report, an id with a space is split at its first space (what then begins with the rest of the id), and an id
    beginning "the " is taken for the corridor clear width. A product words these records itself."""
    out = {}

    def add(key, what, result, blank=False):
        out.setdefault((key, what), Deciding([], blank)).results.append(result)

    _, rep = check_fit.check(reg)
    est = {}
    for e in reg.equipment:
        est["#%d" % e.number] = e
    for f in reg.fixed:
        est[f.id] = f

    def body(name, result):
        obj = est.get(name)
        if obj is None:
            return
        if hasattr(obj, "footprint") and obj.footprint.basis == "estimated":
            add(name, "footprint", result)
        if obj.position.basis == "estimated":
            add(name, "position", result)

    outlines = {r.room: r for r in reg.rooms}
    for name, obj in est.items():             # equipment past its room's wall, which the fit check fails
        room = outlines[obj.room]
        past = check_fit.outside_by(check_fit.footprint(obj), room.outline) if name.startswith("#") else 0.0
        if past > 0:
            result = check_layout.Result("placement", (name,), TODAY, "fail", amount=past)
            body(name, result)
            if room.outline_dim.basis == "estimated":
                add(room.room, "outline", result)

    for o in rep["overlaps"]:
        result = check_layout.Result("overlap", (o["a"], o["b"]), TODAY, "report", amount=o["overlap_ft"])
        body(o["a"], result)
        body(o["b"], result)
    # an undetermined result is the same check as an encroachment and is given the same estimates: the stated width
    # it also rests on, which may be an estimate, is never given
    for found, cls in (("encroachments", "report"), ("undetermined", "undetermined")):
        for x in rep[found]:
            result = check_layout.Result("encroachment", (x["item"], x["fixed"]), TODAY, cls, amount=x["inches"])
            body(x["item"], result)
            body(x["fixed"], result)
            owner = est.get(x["fixed"])
            if owner is not None and owner.clear_depth is not None and owner.clear_depth.basis == "estimated":
                add(x["fixed"], "clear zone depth", result)

    standing = set(est) | {o.id for o in reg.openings}          # what has a place in the site as it is
    reports = check_layout.phases(reg, lay)
    for r in reports:
        moved = {"#%d" % m.number for m in lay.moves if m.action == "move" and m.phase <= r.phase}
        for m in r.measure:
            key, _, what = m.what.partition(" ")
            if key == "the":                       # "the corridor clear width": the corridor.csv figure
                key, what = "corridor", "clear width"
            if what == "position" and (key not in standing or key in moved):
                continue                           # the place a move gives it: a plan, not a thing to measure
            for result in m.results:
                add(key, what, result, m.value == "TBD")
    for r in reports:
        for f in r.sprinkler:                      # a gate that took the heads at the ceiling: heads decide it
            room = _base_room(reg, f.b)            # a half of a split room is its parent's
            if room is not None and room.head_height is None:
                add(room.room, "head height", check_layout._finding_result(f, r.phase), True)
    return out


def rank_key(what, results, blank):
    """The order of what to measure: more results first, a result being one check, item or pair, and phase; then the
    gravest; then an estimate before a blank; then the name. A value that decides nothing comes last."""
    return (-len({(r.check, r.items, r.phase) for r in results}),
            min((check_layout.SEVERITY.index(r.cls) for r in results), default=len(check_layout.SEVERITY)),
            blank, check_layout._natural(what))


def select_first(asked, found, priorities):
    """What to measure first: [((key, what), reason or None)] for each value of `asked` that decides a result under
    that same key in `found` (collect() splits some ids with a space) or that `priorities` names. `asked` holds the
    (key, what) values the product still asks for, each a tuple of two non-blank strings (anything else raises
    ValueError, so that a name in place of a pair does not read as nothing to measure), `found` is what collect() gave, and `priorities` is the product's
    {(key, what): reason}. Values that decide a result come first, ranked by rank_key; the named ones that decide none
    follow, by name. Names that tie keep the order of `asked`.

    A priority for a value not asked for is ignored, since a value leaves the asked list once it is measured. A
    misspelt key looks the same: to catch one, compare set(priorities) with what the product asks."""
    asked = list(asked)
    for value in asked:
        if not _pair(value):
            raise ValueError("a value asked for is a (key, what) pair, not %r" % (value,))
    for value, reason in priorities.items():
        if not _pair(value):
            raise ValueError("a priority is for a (key, what) pair, not %r" % (value,))
        if not _text(reason):
            raise ValueError("the priority for %s %s gives no reason" % value)

    def rank(value):
        name, decides = "%s %s" % value, found.get(value)
        if decides is None or not decides.results:
            return rank_key(name, [], False)
        return rank_key(name, decides.results, decides.blank)

    picked = [v for v in asked if v in priorities or (v in found and found[v].results)]
    return [(v, priorities.get(v)) for v in sorted(picked, key=rank)]


def _pair(x):
    return isinstance(x, tuple) and len(x) == 2 and all(_text(part) for part in x)


def _text(x):
    return isinstance(x, str) and bool(x.strip())


def _base_room(reg, name):
    """The register's room for a name, or the one a half of a split room (its name, then a suffix) was cut from."""
    found = [r for r in reg.rooms if name == r.room or name.startswith(r.room)]
    return max(found, key=lambda r: len(r.room), default=None)
