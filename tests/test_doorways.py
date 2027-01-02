"""Nothing stands in an exit or an only way out (spec egress-exits), on the made-up rooms of tests/lanes.py.

Every opening of the fixture is checked: D2 is the exit, and D1, D3 and D4 are each some room's only way out. D2 is on
LAB's east wall, x = 50, so an item 2 ft square centred at x = 49 - d leaves d ft free in front of it.
"""
import unittest

from facility_pack import check_layout, layout

from tests import lanes

GIVEN = "Safety Office letter 2030-01-15"


def depth(ft):
    return lanes.ehs(exit_front_depth=(str(ft), GIVEN))


def at_exit(free, number=1):
    """Item `number` moved to leave `free` ft in front of D2."""
    return lanes.move(number, "LAB", 49 - free, 16)


def before_d3(y):
    """A partition, 0.4 ft thick, across NORTH in front of D3; it splits the room, whose south half D3 opens from."""
    return lanes.partition("NORTH", y, 5, 20)


def second_door(**cells):
    """D5, a second door between NORTH and HALL."""
    return dict(lanes.door("D5", "NORTH", "HALL", (20, 20, 24, 20)), **cells)


# an item in each of NORTH's two doors
IN_D3 = lanes.move(1, "NORTH", 12, 20)
IN_D5 = lanes.move(2, "NORTH", 22, 20)


class Doorways(unittest.TestCase):
    def gate(self, rules=None, **files):
        d = lanes.folder(self, **files)
        reg = lanes.read_register(d)
        lay = lanes.read(d, reg, layout.GateRules(**dict(lanes.RULES, **(rules or {}))))
        return check_layout.doorways(layout.state(reg, lay, 1), lay)

    def door(self, result, opening):
        (door,) = [d for d in result.doors if d.opening == opening]
        return door

    def side(self, result, opening, room):
        (side,) = [s for s in self.door(result, opening).sides if s.room == room]
        return side

    def found(self, result, opening):
        """{key: (class, case, ft)} of what was found at an opening."""
        return {f.a: (f.cls, f.case, f.amount_ft) for f in result.findings if f.b == opening}

    def shut(self, result):
        """{room: failure} of the rooms with no way out left."""
        return {f.room: f for f in result.failures if f.about == "room"}

    def unmeasurable(self, result):
        """{opening: failure} of the openings that cannot be measured."""
        return {f.openings[0]: f for f in result.failures if f.about == "unchecked"}


class Scope(Doorways):
    def test_the_exit_and_the_only_ways_out_are_checked(self):
        r = self.gate()
        self.assertEqual([(d.opening, d.why) for d in r.doors], [
            ("D1", {"case": "only_way_out", "rooms": ("NORTH", "SOUTH", "HALL")}),
            ("D2", {"case": "exit"}),
            ("D3", {"case": "only_way_out", "rooms": ("NORTH",)}),
            ("D4", {"case": "only_way_out", "rooms": ("SOUTH",)})])
        self.assertEqual((r.findings, r.failures, r.unchecked), ([], [], []))

    def test_a_spare_door_is_not_checked(self):
        r = self.gate(openings=lanes.doors() + [second_door()])
        self.assertEqual(r.unchecked, ["D3", "D5"])
        self.assertEqual([d.opening for d in r.doors], ["D1", "D2", "D4"])

    def test_a_door_is_the_only_way_out_once_the_other_is_blocked(self):
        r = self.gate(openings=lanes.doors() + [second_door()], moves=[IN_D5])
        self.assertEqual(self.door(r, "D3").why, {"case": "only_way_out", "rooms": ("NORTH",)})
        self.assertEqual(r.unchecked, ["D5"])        # D3 is open, so D5 is nobody's only way out


class Blocked(Doorways):
    def test_an_existing_item_in_the_exit(self):
        r = self.gate(equipment=[lanes.item(1, "press", "LAB", 49, 16), lanes.ITEMS[1]])
        (f,) = r.findings
        self.assertEqual((f.cls, f.kind, f.a, f.b, f.amount_ft, f.case), ("fail", "doorway", "#1", "D2", 0.0,
                                                                          "door_blocked"))
        self.assertEqual(f.facts, {"what": {"case": "body", "key": "#1"}, "why": {"case": "exit"}})
        self.assertEqual(self.door(r, "D2").cls, "fail")
        self.assertEqual((self.side(r, "D2", "LAB").depth, self.side(r, "D2", "LAB").cls), (0.0, "fail"))

    def test_whoever_placed_it(self):
        for number in (1, 2):                        # item 2 is undecided, and still fails
            r = self.gate(moves=[at_exit(0, number)])
            self.assertEqual(self.found(r, "D2"), {"#%d" % number: ("fail", "door_blocked", 0.0)})
            self.assertEqual(r.findings[0].question, "")

    def test_a_partition_in_the_exit(self):
        r = self.gate(construction=[lanes.partition("LAB", 16, 45, 50)])     # it ends in D2
        self.assertEqual(self.found(r, "D2"), {"K-1": ("fail", "door_blocked", 0.0)})
        self.assertEqual(r.findings[0].facts, {"what": {"case": "partition", "key": "K-1"}, "why": {"case": "exit"}})

    def test_a_partition_in_an_only_way_out(self):
        r = self.gate(construction=[before_d3(20.1)])
        self.assertEqual(self.found(r, "D3"), {"K-1": ("fail", "door_blocked", 0.0)})
        self.assertEqual(r.findings[0].facts["what"], {"case": "partition", "key": "K-1"})

    def test_the_only_door_of_a_split_half(self):
        construction = [lanes.partition("NORTH", 25, 0, 30)]
        r = self.gate(construction=construction, moves=[lanes.move(1, "NORTH S", 12, 20)])
        self.assertEqual(self.door(r, "D3").why, {"case": "only_way_out", "rooms": ("NORTH S",)})
        self.assertEqual(self.found(r, "D3"), {"#1": ("fail", "door_blocked", 0.0)})
        self.assertEqual(self.shut(r)["NORTH S"].openings, ("D3",))

    def test_what_stands_in_a_doorway(self):
        for z, h, found in ((5, 1, True), (6.24, 1, True), (6.25, 1, False), (7, 1, False), (0, 0.1, False),
                            (0, 0.2, True)):
            with self.subTest(z=z, h=h):
                r = self.gate(fixed=[lanes.mounted(49.5, 16, z, h, room_name="LAB")])
                self.assertEqual(list(self.found(r, "D2")), ["M1"] if found else [])

    def test_a_body_is_taken_by_where_it_is(self):
        # recorded in SOUTH, standing in LAB's exit
        r = self.gate(equipment=[lanes.ITEMS[0], lanes.item(2, "kiln", "SOUTH", 49, 16)])
        self.assertEqual(self.found(r, "D2"), {"#2": ("fail", "door_blocked", 0.0)})


    def test_a_north_south_exit(self):
        west = lanes.door("D9", "NORTH", "exterior", (0, 24, 0, 28), exit="yes")
        r = self.gate(openings=lanes.doors() + [west], figures=depth(3.5), moves=[lanes.move(1, "NORTH", 1, 26)])
        self.assertEqual(self.found(r, "D9"), {"#1": ("fail", "door_blocked", 0.0)})

    def test_a_small_overlap_of_the_span(self):
        r = self.gate(figures=depth(3.5), moves=[lanes.move(1, "LAB", 49, 13.2)])       # 0.2 ft into D2's span
        self.assertEqual(self.found(r, "D2"), {"#1": ("fail", "door_blocked", 0.0)})

    def test_a_body_at_a_jamb(self):
        # a stated limit: an overlap of 0.01 ft or less counts as beside the opening
        r = self.gate(figures=depth(3.5), moves=[lanes.move(1, "LAB", 49, 18.995)])
        self.assertEqual((self.found(r, "D2"), self.door(r, "D2").cls), ({}, "pass"))
        r = self.gate(figures=depth(3.5), moves=[lanes.move(1, "LAB", 49, 18.98)])
        self.assertEqual(self.found(r, "D2"), {"#1": ("fail", "door_blocked", 0.0)})

    def test_a_body_just_short_of_the_line(self):
        r = self.gate(figures=depth(3.5), moves=[at_exit(0.005)])
        self.assertEqual(self.found(r, "D2"), {"#1": ("fail", "door_blocked", 0.0)})
        r = self.gate(figures=depth(3.5), moves=[at_exit(0.02)])
        self.assertEqual(self.found(r, "D2"), {"#1": ("fail", "door_short", 3.48)})

    def test_both_blocked_doors_of_a_room_are_recorded(self):
        r = self.gate(openings=lanes.doors() + [second_door()], moves=[IN_D3, IN_D5])
        for opening, number in (("D3", "#1"), ("D5", "#2")):
            self.assertEqual(self.found(r, opening), {number: ("fail", "door_blocked", 0.0)})
            self.assertEqual(self.door(r, opening).cls, "fail")


class Depth(Doorways):
    def test_no_depth_from_the_authority(self):
        r = self.gate()
        self.assertEqual((r.required, r.source), (None, ""))
        self.assertEqual([d.cls for d in r.doors], ["undetermined"] * 4)
        lab, outside = self.door(r, "D2").sides
        self.assertEqual((lab.depth, lab.limiter, lab.limiter_key, lab.cls),
                         (20.0, {"case": "wall", "room": "LAB"}, None, "undetermined"))
        self.assertEqual((outside.room, outside.depth, outside.cls), ("exterior", None, check_layout.NOT_CHECKED))

    def test_a_blank_depth_passes_no_side_however_much_is_free(self):
        r = self.gate(moves=[at_exit(15)])
        self.assertEqual((self.side(r, "D2", "LAB").depth, self.side(r, "D2", "LAB").cls), (15.0, "undetermined"))
        self.assertEqual(r.findings, [])

    def test_clear_of_the_depth(self):
        r = self.gate(figures=depth(3.5), moves=[at_exit(3.8)])
        self.assertEqual((r.required, r.spare, r.source), (3.5, 0.07, GIVEN))
        self.assertEqual([d.cls for d in r.doors], ["pass"] * 4)
        self.assertEqual((r.findings, r.failures), ([], []))

    def test_a_short_side(self):
        r = self.gate(figures=depth(3.5), moves=[at_exit(2)])
        self.assertEqual(self.found(r, "D2"), {"#1": ("fail", "door_short", 1.5)})
        self.assertEqual(r.findings[0].facts, {"what": {"case": "body", "key": "#1"}, "depth_ft": 2.0, "room": "LAB",
                                               "required_ft": 3.5, "source": GIVEN})
        side = self.side(r, "D2", "LAB")
        self.assertEqual((side.depth, side.limiter_key, side.limiter_basis, side.footprint_basis, side.cls),
                         (2.0, "#1", "estimated", "measured", "fail"))
        self.assertEqual(self.door(r, "D2").cls, "fail")

    def test_the_depth_and_the_margin_over_it(self):
        for free, cls in ((3.49, "fail"), (3.5, "report"), (3.7, "report"), (3.8, "pass")):
            with self.subTest(free=free):
                r = self.gate(figures=depth(3.5), moves=[at_exit(free)])
                self.assertEqual((self.side(r, "D2", "LAB").cls, self.door(r, "D2").cls), (cls, cls))

    def test_a_tight_side(self):
        r = self.gate(figures=depth(3.5), moves=[at_exit(3.5)])
        self.assertEqual(self.found(r, "D2"), {"#1": ("report", "door_tight", 0.0)})
        self.assertEqual(r.findings[0].facts["spare"], 0.07)
        # the caller's scale uncertainty, not one of the pack's
        r = self.gate(rules={"scale": 0.2}, figures=depth(3.5), moves=[at_exit(3.8)])
        self.assertEqual(self.side(r, "D2", "LAB").cls, "report")

    def test_short_only_for_an_undecided_item_waits(self):
        r = self.gate(figures=depth(3.5), moves=[at_exit(2, 2)])
        self.assertEqual(self.found(r, "D2"), {"#2": ("wait", "door_short", 1.5)})
        self.assertEqual(r.findings[0].question, "keep the kiln?")
        self.assertEqual((self.side(r, "D2", "LAB").cls, self.door(r, "D2").cls), ("wait", "wait"))

    def test_a_decided_item_short_as_well_does_not_wait(self):
        r = self.gate(figures=depth(3.5), moves=[at_exit(2, 2), lanes.move(1, "LAB", 46.5, 14)])
        self.assertEqual(self.found(r, "D2"), {"#1": ("fail", "door_short", 1.0), "#2": ("fail", "door_short", 1.5)})
        self.assertEqual(self.side(r, "D2", "LAB").cls, "fail")

    def test_nothing_waits_behind_a_body_in_the_door(self):
        r = self.gate(figures=depth(3.5), moves=[lanes.move(1, "LAB", 49, 14), lanes.move(2, "LAB", 47, 17)])
        self.assertEqual(self.found(r, "D2"), {"#1": ("fail", "door_blocked", 0.0),
                                               "#2": ("fail", "door_short", 1.5)})
        self.assertEqual(self.door(r, "D2").cls, "fail")

    def test_a_partition_short_of_the_depth(self):
        r = self.gate(figures=depth(3.5), construction=[before_d3(23)])
        self.assertEqual(self.found(r, "D3"), {"K-1": ("fail", "door_short", 0.7)})
        side = self.side(r, "D3", "NORTH S")
        self.assertEqual((round(side.depth, 3), side.limiter), (2.8, {"case": "partition", "key": "K-1"}))

    def test_the_nearest_of_two_bodies_limits(self):
        r = self.gate(figures=depth(10), moves=[lanes.move(1, "LAB", 35, 16), lanes.move(2, "LAB", 38.9, 16)])
        side = self.side(r, "D2", "LAB")
        self.assertEqual((round(side.depth, 3), side.limiter_key, side.cls), (10.1, "#2", "report"))

    def test_a_partition_with_an_undecided_items_id_waits(self):
        # a stated limit: undecided is told by the id alone
        r = self.gate(figures=depth(3.5), construction=[dict(before_d3(23), id="#2")])
        self.assertEqual(self.found(r, "D3"), {"#2": ("wait", "door_short", 0.7)})
        self.assertEqual(r.findings[0].question, "keep the kiln?")
        self.assertEqual(self.shut(r)["NORTH S"].facts["openings"][0]["waits"], ("keep the kiln?",))

    def test_such_a_partition_in_the_door_does_not_wait(self):
        r = self.gate(figures=depth(3.5), construction=[dict(before_d3(20.1), id="#2")])
        self.assertEqual(self.found(r, "D3"), {"#2": ("fail", "door_blocked", 0.0)})
        self.assertEqual(r.findings[0].question, "")
        self.assertEqual([o.get("waits") for o in self.shut(r)["NORTH S"].facts["openings"]], [None])

    def test_such_a_partition_hides_a_decided_body_behind_it(self):
        # a stated limit: the item behind would alone make the side fail
        behind = [lanes.move(1, "NORTH", 12, 23.6)]
        r = self.gate(figures=depth(3), moves=behind)
        self.assertEqual(self.found(r, "D3"), {"#1": ("fail", "door_short", 0.4)})
        r = self.gate(figures=depth(3), moves=[lanes.move(1, "NORTH N", 12, 23.6)],
                      construction=[dict(before_d3(21.5), id="#2")])
        self.assertEqual(self.found(r, "D3"), {"#2": ("wait", "door_short", 1.7)})


    def test_a_wall_short_of_the_depth(self):
        r = self.gate(figures=depth(25))
        self.assertEqual(self.found(r, "D2"), {"LAB wall": ("fail", "door_short", 5.0)})

    def test_a_body_beside_the_strip_is_not_measured(self):
        r = self.gate(figures=depth(3.5), moves=[lanes.move(1, "LAB", 47, 19)])      # its edge is the jamb
        self.assertEqual((self.side(r, "D2", "LAB").depth, self.side(r, "D2", "LAB").cls), (20.0, "pass"))


class Unmeasurable(Doorways):
    def assert_not_checked(self, result, opening, case):
        failure = self.unmeasurable(result)[opening]
        self.assertEqual((failure.case, failure.facts["why"]["case"]), ("door_unchecked", case))
        self.assertEqual(self.door(result, opening).cls, "fail")

    def test_ends_the_tolerance_apart_give_no_length(self):
        # the register reader refuses such an opening, so it is made by hand
        d = lanes.folder(self)
        reg = lanes.read_register(d)
        lay = lanes.read(d, reg)
        (exit_opening,) = [o for o in reg.openings if o.id == "D2"]
        exit_opening.p1, exit_opening.p2 = (50.0, 0.0), (50.0, 0.01)
        r = check_layout.doorways(layout.state(reg, lay, 1), lay)
        self.assert_not_checked(r, "D2", "no_length")

    def test_a_slanted_opening(self):
        r = self.gate(openings=lanes.doors(last=lanes.exit_door(x2="49")))
        self.assert_not_checked(r, "D2", "slanted")
        self.assertFalse(self.unmeasurable(r)["D2"].tapeable)

    def test_an_opening_off_its_rooms_outline(self):
        r = self.gate(openings=lanes.doors(last=lanes.exit_door(x1="40", x2="40")))
        self.assert_not_checked(r, "D2", "off_outline")
        self.assertTrue(self.unmeasurable(r)["D2"].tapeable)

    def test_a_spare_door_that_cannot_be_measured_still_fails(self):
        r = self.gate(openings=lanes.doors() + [second_door(y1="22", y2="22")])
        self.assertIn("D5", r.unchecked)
        self.assertEqual(self.unmeasurable(r)["D5"].rooms, ("NORTH", "HALL"))


class Shut(Doorways):
    def test_the_only_door_blocked(self):
        r = self.gate(moves=[IN_D3])
        (f,) = r.failures
        self.assertEqual((f.about, f.case, f.room, f.openings, f.bodies), ("room", "door_room_shut", "NORTH", ("D3",),
                                                                           ("#1",)))

    def test_both_doors_blocked(self):
        r = self.gate(openings=lanes.doors() + [second_door()], moves=[IN_D3, IN_D5])
        f = self.shut(r)["NORTH"]
        self.assertEqual((f.openings, f.bodies), (("D3", "D5"), ("#1", "#2")))

    def test_one_of_two_doors_blocked_leaves_a_way_out(self):
        r = self.gate(openings=lanes.doors() + [second_door()], moves=[IN_D3])
        self.assertEqual(r.failures, [])

    def test_the_exit_blocked_shuts_every_room(self):
        r = self.gate(moves=[at_exit(0)])
        self.assertEqual(list(self.shut(r)), list(lanes.ROOMS))

    def test_a_short_side_keeps_no_room_open(self):
        r = self.gate(figures=depth(9))              # HALL is 8 ft deep at D3 and D4
        shut = self.shut(r)
        self.assertEqual(list(shut), ["NORTH", "SOUTH"])
        self.assertEqual((shut["NORTH"].openings, shut["NORTH"].bodies), (("D3",), ("HALL wall",)))
        self.assertEqual(shut["NORTH"].facts["openings"][0]["short"], (({"case": "wall", "room": "HALL"}, 8.0, "HALL"),))

    def test_a_blank_depth_closes_no_short_side(self):
        self.assertEqual(self.gate(moves=[at_exit(0.5)]).failures, [])

    def test_a_room_shut_only_by_undecided_items_says_so(self):
        r = self.gate(figures=depth(3.5), moves=[at_exit(2, 2)])
        self.assertEqual(self.shut(r)["LAB"].facts["openings"][0]["waits"], ("keep the kiln?",))

    def test_a_room_with_no_route_at_all_is_left_to_the_exit_check(self):
        r = self.gate(openings=[d for d in lanes.doors() if d["id"] != "D3"])
        self.assertEqual(r.failures, [])


def lab(outline):
    """The rooms with LAB drawn as `outline`."""
    return [lanes.room(n) for n in lanes.ROOMS[:3]] + [lanes.room("LAB", outline)]


def exit_with(**cells):
    return lanes.doors(last=lanes.exit_door(**cells))


def at_d3(y, number=1):
    """Item `number` in line with D3, centred at y: NORTH is above y = 20 and HALL below it."""
    return lanes.move(number, "NORTH" if y > 20 else "HALL", 12, y)


class BothSides(Doorways):
    def verdicts(self, *moves):
        door = self.door(self.gate(figures=depth(3.5), moves=list(moves)), "D3")
        return door.cls, [s.cls for s in door.sides]

    def test_a_door_takes_the_worst_of_its_sides(self):
        self.assertEqual(self.verdicts(at_d3(23, 2), at_d3(17)), ("fail", ["wait", "fail"]))
        self.assertEqual(self.verdicts(at_d3(17)), ("fail", ["pass", "fail"]))
        self.assertEqual(self.verdicts(at_d3(15.4)), ("report", ["pass", "report"]))


class Outlines(Doorways):
    def test_the_nearest_wall_across_the_door_ends_the_depth(self):
        for outline, free in (("30 0; 50 0; 50 30; 45 30; 45 16; 30 16", 5.0),         # a step in the far wall
                              ("30 0; 50 0; 50 30; 45 30; 45 17.7; 30 17.7", 5.0),     # one just inside a jamb
                              ("30 0; 50 0; 50 30; 49.5 30; 49.5 12; 40 12; 40 30; 30 30", 0.5),
                              ("30 0; 50 0; 50 30; 40 30", 14.0)):                     # a slanted wall
            with self.subTest(outline=outline):
                r = self.gate(figures=depth(14.5), rooms=lab(outline))
                side = self.side(r, "D2", "LAB")
                self.assertEqual((round(side.depth, 3), side.cls), (free, "fail"))

    def test_a_door_only_partly_on_its_rooms_outline_is_not_measured(self):
        for outline in ("30 0; 50 0; 50 14.5; 52 14.5; 52 15.3; 50 15.3; 50 30; 30 30",          # a gap in the wall
                        "30 0; 50 0; 50 17; 52 30; 30 30",                                       # it turns away
                        "30 0; 50 0; 50 17; 50.5 17; 50.5 30; 30 30",                            # it jogs
                        "30 0; 50 0; 50 17; 45 17; 45 17.005; 50 17.005; 50 30; 30 30"):         # a spur
            with self.subTest(outline=outline):
                self.assertIn("D2", self.unmeasurable(self.gate(rooms=lab(outline))))


class Edges(Doorways):
    def cls(self, free):
        return self.side(self.gate(figures=depth(3.5), moves=[at_exit(free)]), "D2", "LAB").cls

    def test_the_edges_of_the_depth_and_the_margin(self):
        for free, cls in ((0.3, "fail"), (3.497, "fail"), (3.73, "report")):
            with self.subTest(free=free):
                self.assertEqual(self.cls(free), cls)

    def test_a_body_just_before_the_wall_ends_the_depth(self):
        r = self.gate(figures=depth(19.9), fixed=[lanes.mounted(30.2, 16, 3, room_name="LAB", w_ft="0.2")])
        self.assertEqual(self.side(r, "D2", "LAB").cls, "fail")

    def test_a_body_across_the_line_leaves_no_depth(self):
        r = self.gate(figures=depth(3.5), moves=[lanes.move(1, "LAB", 49.5, 16)])
        side = self.side(r, "D2", "LAB")
        self.assertEqual((side.depth, side.cls, list(self.found(r, "D2"))), (0.0, "fail", ["#1"]))
        r = self.gate(figures=depth(3.5), construction=[before_d3(20.1)])
        self.assertEqual(self.side(r, "D3", "NORTH S").depth, 0.0)

    def test_the_nearer_of_two_partitions_limits(self):
        # a partition is taken by where it is: K-1 is recorded in SOUTH and drawn across D3's north side. The reader
        # refuses a partition outside its room, so its line is moved after the read
        walls = [lanes.partition("SOUTH", 6, 5, 20, id="K-1"), lanes.partition("NORTH", 23, 5, 20, id="K-2")]
        for construction in (walls, walls[::-1]):
            d = lanes.folder(self, figures=depth(3.5), construction=construction)
            reg = lanes.read_register(d)
            lay = lanes.read(d, reg, layout.GateRules(**lanes.RULES))
            next(c for c in lay.construction if c.id == "K-1").line = ((5.0, 21.7), (20.0, 21.7))
            side = self.side(check_layout.doorways(layout.state(reg, lay, 1), lay), "D3", "NORTH S")
            self.assertEqual((round(side.depth, 3), side.limiter_key), (1.5, "K-1"))


class WhatIsLookedAt(Doorways):
    def blocked(self, result, opening="D2"):
        self.assertEqual(self.found(result, opening), {"#1": ("fail", "door_blocked", 0.0)})

    def test_an_opening_drawn_end_to_start(self):
        self.blocked(self.gate(openings=exit_with(y1="18", y2="14"), moves=[at_exit(0)]))

    def test_a_body_that_clips_the_width(self):
        self.blocked(self.gate(moves=[lanes.move(1, "LAB", 49, 18.7)]))

    def test_a_second_exit(self):
        second = lanes.door("D6", "LAB", "exterior", (50, 22, 50, 26), exit="yes")
        self.blocked(self.gate(openings=lanes.doors() + [second], moves=[at_exit(0)]))

    def test_an_only_way_out_stays_checked_when_the_exit_is_blocked(self):
        r = self.gate(moves=[at_exit(0), lanes.move(2, "NORTH", 12, 20)])
        self.assertEqual(self.found(r, "D3"), {"#2": ("fail", "door_blocked", 0.0)})

    def test_the_corridor_is_a_way_out(self):
        r = self.gate(openings=exit_with(room_b="outside", exit="no"), moves=[at_exit(0)])
        self.blocked(r)
        self.assertEqual(list(self.shut(r)), list(lanes.ROOMS))

    def test_everything_in_a_door_is_named(self):
        r = self.gate(moves=[lanes.move(1, "LAB", 49, 15), lanes.move(2, "LAB", 49, 17)])
        self.assertEqual(sorted(self.found(r, "D2")), ["#1", "#2"])
        self.assertEqual(self.shut(r)["LAB"].facts["openings"][0]["stands"],
                         ({"case": "body", "key": "#1"}, {"case": "body", "key": "#2"}))
        r = self.gate(construction=[before_d3(20.1)], moves=[lanes.move(1, "NORTH S", 12, 20)])
        self.assertEqual(sorted(self.found(r, "D3")), ["#1", "K-1"])

    def test_the_bases_of_what_was_measured(self):
        self.assertEqual(self.door(self.gate(openings=exit_with(basis="estimated")), "D2").basis, "estimated")
        r = self.gate(construction=[lanes.partition("NORTH", 23, 5, 20)])
        self.assertEqual(self.side(r, "D3", "NORTH S").limiter_basis, "estimated")


class WhyShut(Doorways):
    def test_an_unmeasured_exit_keeps_no_room_open(self):
        r = self.gate(figures=depth(3.5), openings=exit_with(x2="49"))
        self.assertEqual(list(self.shut(r)), list(lanes.ROOMS))

    def test_a_decided_item_as_well_does_not_wait(self):
        r = self.gate(figures=depth(3.5), moves=[at_exit(2, 2), lanes.move(1, "LAB", 46.5, 14)])
        opening = self.shut(r)["LAB"].facts["openings"][0]
        self.assertEqual((opening["waits"], len(opening["short"])), ((), 2))

    def test_an_unmeasured_side_as_well_does_not_wait(self):
        rooms = [lanes.room(n, "0 12; 30 12; 30 19; 0 19" if n == "HALL" else None) for n in lanes.ROOMS]
        r = self.gate(figures=depth(3.5), rooms=rooms, moves=[at_d3(23, 2)])
        shut = self.shut(r)["NORTH"]
        opening = shut.facts["openings"][0]
        self.assertEqual((opening["waits"], opening["unmeasured"]), ((), ("HALL",)))
        self.assertIn("HALL wall", shut.bodies)


class Limits(Doorways):
    """What the spec says the gate does not see, held so that a change to it is noticed."""

    def test_neither_door_is_checked_beside_a_short_one(self):
        r = self.gate(openings=lanes.doors() + [second_door()], figures=depth(3.5), moves=[at_d3(23)])
        self.assertEqual((r.unchecked, r.findings, r.failures), (["D3", "D5"], [], []))

    def test_another_rooms_outline_does_not_end_the_depth(self):
        r = self.gate(figures=depth(3.5), rooms=lab("30 0; 50 0; 50 30; 5 30; 5 22; 30 22"))
        self.assertEqual((self.side(r, "D3", "NORTH").depth, self.side(r, "D3", "NORTH").cls), (10.0, "pass"))


if __name__ == "__main__":
    unittest.main()
