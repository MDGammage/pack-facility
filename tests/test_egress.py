"""The egress lane, leg by leg (spec egress-exits), on the made-up rooms of tests/lanes.py.

The lane is 4 ft wide unless a test says otherwise: D2's clear width stands in for the authority's. Its line is y = 16.
"""
import unittest

from facility_pack import check_layout, layout

from tests import lanes, layouts

GIVEN = "Safety Office letter 2030-01-15"


def given(width):
    return lanes.ehs(egress_lane_width=(width, GIVEN))


class Lane(unittest.TestCase):
    def state(self, rules=None, **files):
        d = lanes.folder(self, **files)
        reg = lanes.read_register(d)
        lay = lanes.read(d, reg, layout.GateRules(**dict(lanes.RULES, **(rules or {}))))
        return layout.state(reg, lay, 1), lay

    def egress(self, rules=None, **files):
        return check_layout.egress(*self.state(rules, **files))

    def bodies(self, result):
        """{id: (class, leg, ft into the lane)} of the bodies found."""
        return {f.a: (f.cls, f.facts["leg"], f.amount_ft) for f in result.findings}

    def failed(self, result):
        """{case: failure} of the lane's own failures."""
        out = {f.case: f for f in result.failures}
        self.assertEqual(len(out), len(result.failures), result.failures)
        return out

    def checked(self, result):
        return tuple(leg.checked for leg in result.legs)


class Legs(Lane):
    def test_a_clear_lane(self):
        r = self.egress()
        self.assertEqual((r.findings, r.failures, self.checked(r)), ([], [], (True, True)))
        self.assertEqual(r.openings, ("D1", "D2"))
        passage, main = r.legs
        self.assertEqual((passage.rooms, passage.points), (("HALL",), ((0, 16), (30, 16), (30, 16))))
        self.assertEqual((main.rooms, main.points), (("LAB",), ((30, 16), (50, 16))))

    def test_a_blocked_passage(self):
        r = self.egress(moves=[lanes.move(1, "HALL", 15, 16)])
        (f,) = r.findings
        self.assertEqual((f.cls, f.kind, f.a, f.b, f.amount_ft, f.case), ("fail", "egress", "#1", "lane", 2.0,
                                                                          "lane_across"))
        self.assertEqual((f.facts["leg"], f.facts["width_ft"], f.facts["into_ft"]), ("passage", 4.0, 2.0))

    def test_a_body_beside_the_line_reaches_into_the_lane(self):
        r = self.egress(moves=[lanes.move(1, "HALL", 15, 18.5)])
        self.assertEqual(self.bodies(r), {"#1": ("fail", "passage", 0.5)})
        self.assertEqual(r.findings[0].case, "lane_into")

    def test_a_body_at_the_edge_of_the_lane(self):
        self.assertEqual(self.egress(moves=[lanes.move(1, "HALL", 15, 19)]).findings, [])
        r = self.egress(moves=[lanes.move(1, "HALL", 15, 18.98)])
        self.assertEqual(self.bodies(r), {"#1": ("fail", "passage", 0.02)})

    def test_the_lane_rooms_leg(self):
        r = self.egress(moves=[lanes.move(1, "LAB", 40, 16)])
        self.assertEqual(self.bodies(r), {"#1": ("fail", "main", 2.0)})

    def test_an_undecided_item_waits(self):
        r = self.egress(moves=[lanes.move(2, "HALL", 15, 16)])
        self.assertEqual(self.bodies(r), {"#2": ("wait", "passage", 2.0)})
        self.assertEqual(r.findings[0].question, "keep the kiln?")

    def test_an_item_that_never_moves_is_reported(self):
        r = self.egress(equipment=lanes.ITEMS + [lanes.item(3, "crate", "HALL", 15, 16)])
        self.assertEqual(self.bodies(r), {"#3": ("report", "passage", 2.0)})
        self.assertEqual(r.findings[0].question, "")

    def test_a_built_item_in_the_lane(self):
        r = self.egress(construction=[layouts.built(room="HALL", x_ft="15", y_ft="16")])
        self.assertEqual(self.bodies(r), {"K-2": ("fail", "passage", 2.0)})

    def test_only_bodies_recorded_in_a_legs_room_are_seen(self):
        # a stated limit: the crate stands in the passage but is recorded in NORTH
        r = self.egress(equipment=lanes.ITEMS + [lanes.item(3, "crate", "NORTH", 15, 16)])
        self.assertEqual(r.findings, [])


class LowBodies(Lane):
    def test_a_mounted_item_below_the_headroom(self):
        for z in (5, 6.2):
            with self.subTest(z=z):
                r = self.egress(fixed=[lanes.mounted(15, 16, z)])
                self.assertEqual(self.bodies(r), {"M1": ("report", "passage", 2.0)})

    def test_a_mounted_item_at_or_above_the_headroom(self):
        for z in (6.25, 8):
            with self.subTest(z=z):
                self.assertEqual(self.egress(fixed=[lanes.mounted(15, 16, z)]).findings, [])

    def test_the_headroom_is_the_callers(self):
        r = self.egress(rules={"headroom_ft": 4}, fixed=[lanes.mounted(15, 16, 5)])
        self.assertEqual(r.findings, [])

    def test_a_fixed_item_flush_with_the_floor(self):
        self.assertEqual(self.egress(fixed=[lanes.mounted(15, 16, 0, h=0.1)]).findings, [])
        r = self.egress(fixed=[lanes.mounted(15, 16, 0, h=0.2)])
        self.assertEqual(self.bodies(r), {"M1": ("report", "passage", 2.0)})


    def test_a_fixed_item_just_off_the_floor_is_not_seen(self):
        # a stated limit: anything whose top is 0.1 ft or less above the floor, raised or not
        self.assertEqual(self.egress(fixed=[lanes.mounted(15, 16, 0.04, h=0.05)]).findings, [])
        r = self.egress(fixed=[lanes.mounted(15, 16, 0.06, h=0.05)])
        self.assertEqual(list(self.bodies(r)), ["M1"])


class Width(Lane):
    def test_no_width_from_the_authority(self):
        r = self.egress()
        self.assertEqual((r.required, r.width, r.stand_in), (None, 4.0, "D2"))
        self.assertEqual(r.basis, {"case": "stand_in", "opening": "D2", "width_ft": 4.0, "basis": "measured"})

    def test_a_narrower_first_door_that_is_an_exit_stands_in(self):
        r = self.egress(openings=lanes.doors(first=lanes.first_door(clear_width_ft="3", exit="yes")))
        self.assertEqual((r.width, r.stand_in), (3.0, "D1"))

    def test_a_first_door_that_is_no_exit_does_not_stand_in(self):
        # a stated limit: nothing compares this door with the lane
        r = self.egress(openings=lanes.doors(first=lanes.first_door(clear_width_ft="3")))
        self.assertEqual((r.width, r.stand_in), (4.0, "D2"))

    def test_the_authoritys_width(self):
        beside = [lanes.move(1, "HALL", 15, 19.5)]
        self.assertEqual(self.egress(moves=beside).findings, [])
        r = self.egress(moves=beside, figures=given("6"))
        self.assertEqual((r.required, r.width, r.stand_in), (6.0, 6.0, None))
        self.assertEqual(r.basis, {"case": "ehs_width", "source": GIVEN})
        self.assertEqual(self.bodies(r), {"#1": ("fail", "passage", 0.5)})


class Doors(Lane):
    def lost(self, openings, case):
        r = self.egress(openings=openings, moves=[lanes.move(1, "HALL", 15, 16)])
        f = self.failed(r)["lane_no_exit"]
        self.assertEqual((f.about, f.facts["lost"]["case"], f.facts["unchecked"]), ("exit", case, "every_leg"))
        self.assertEqual((r.width, r.stand_in, r.basis["case"]), (None, None, "no_stand_in"))
        # with no width there is nothing to check at, so no body is listed
        self.assertEqual((r.findings, self.checked(r)), ([], (False, False)))

    def test_a_lane_with_no_exit(self):
        self.lost(lanes.doors(last=lanes.exit_door(exit="no")), "last_not_exit")

    def test_a_last_door_that_is_not_in_the_register(self):
        self.lost([d for d in lanes.doors() if d["id"] != "D2"], "last_absent")

    def test_a_last_door_that_does_not_reach_the_exterior(self):
        self.lost(lanes.doors(last=lanes.exit_door(room_b="outside")), "last_not_joined")

    def test_the_authoritys_width_still_checks_the_passage_without_a_last_door(self):
        r = self.egress(openings=[d for d in lanes.doors() if d["id"] != "D2"], figures=given("4"),
                        moves=[lanes.move(1, "HALL", 15, 16)])
        self.assertEqual(self.failed(r)["lane_no_exit"].facts["unchecked"], "main_leg")
        self.assertEqual(self.checked(r), (True, False))
        self.assertEqual(self.bodies(r), {"#1": ("fail", "passage", 2.0)})

    def test_a_missing_first_door(self):
        r = self.egress(openings=[d for d in lanes.doors() if d["id"] != "D1"])
        found = self.failed(r)
        self.assertEqual(found["lane_main_no_door"].facts["why"], {"case": "register_lacks", "missing": ["D1"]})
        self.assertEqual(found["lane_passage_unchecked"].facts["why"], {"case": "register_lacks", "missing": ["D1"]})
        self.assertEqual([f.estimated for f in r.failures], [False, False])
        self.assertEqual(self.checked(r), (False, False))

    def test_a_first_door_that_does_not_open_from_the_lane_room(self):
        r = self.egress(openings=lanes.doors(first=lanes.first_door(room_b="SOUTH")))
        found = self.failed(r)
        self.assertEqual(found["lane_main_no_door"].facts["why"],
                         {"case": "not_from", "opening": "D1", "room": "LAB"})
        self.assertEqual(found["lane_passage_unchecked"].facts["why"]["case"], "not_joined")
        self.assertEqual(self.checked(r), (False, False))

    def test_doors_that_do_not_join_the_two_legs(self):
        r = self.egress(openings=lanes.doors(first=lanes.first_door(room_a="NORTH")))
        f = self.failed(r)["lane_passage_unchecked"]
        self.assertEqual(f.facts["why"], {"case": "not_joined", "opening": "D1", "from_room": "HALL",
                                          "to_room": "LAB"})
        self.assertFalse(f.estimated)
        self.assertEqual(self.checked(r), (False, True))


class Walls(Lane):
    def test_a_leg_through_a_wall(self):
        r = self.egress(figures=given("10"), moves=[lanes.move(1, "LAB", 40, 16)])
        found = self.failed(r)
        why = {"case": "runs_into_wall", "width_ft": 10.0, "basis": r.basis, "walls": ["NORTH", "SOUTH"]}
        self.assertEqual(found["lane_passage_unchecked"].facts["why"], why)
        self.assertEqual(found["lane_main_unchecked"].facts["why"], [why])
        self.assertEqual((found["lane_main_unchecked"].about, found["lane_main_unchecked"].walls),
                         ("LAB", ("NORTH", "SOUTH")))
        self.assertEqual(self.checked(r), (False, False))
        # what stands in the lane room's leg is still said
        self.assertEqual(self.bodies(r), {"#1": ("fail", "main", 5.0)})

    def test_no_passage_between_the_walls(self):
        r = self.egress(rules={"passage_walls": ("SOUTH", "NORTH")})
        self.assertEqual(self.failed(r)["lane_passage_unchecked"].facts["why"],
                         {"case": "no_passage", "walls": ("SOUTH", "NORTH")})
        self.assertFalse(r.legs[0].checked)

    def test_a_wall_the_register_lacks(self):
        r = self.egress(rules={"passage_walls": ("ATTIC", "SOUTH")})
        self.assertEqual(self.failed(r)["lane_passage_unchecked"].facts["why"],
                         {"case": "register_lacks", "missing": ["ATTIC"]})

    def test_a_half_beside_the_passage_with_no_outline(self):
        state, lay = self.state(construction=[lanes.partition("NORTH", 25, 0, 30)])
        state.register.room("NORTH N").outline = []
        r = check_layout.egress(state, lay)
        found = self.failed(r)
        why = {"case": "no_outline", "rooms": ["NORTH N"]}
        self.assertEqual(found["lane_passage_unchecked"].facts["why"], why)
        self.assertEqual(found["lane_main_unchecked"].facts["why"], [why])
        self.assertEqual([f.estimated for f in r.failures], [False, False])
        self.assertEqual(self.checked(r), (False, False))

    def test_a_partition_in_the_passage_leg(self):
        r = self.egress(construction=[lanes.partition("HALL", 18, 10, 20)])
        f = self.failed(r)["lane_partition"]
        self.assertEqual((f.about, f.part, f.facts["leg"]), ("partition", "K-1", "passage"))
        self.assertEqual(r.legs[0].rooms, ("HALL N", "HALL S"))

    def test_a_partition_in_the_lane_rooms_leg(self):
        r = self.egress(construction=[lanes.partition("LAB", 16, 35, 45)])
        f = self.failed(r)["lane_partition"]
        self.assertEqual((f.part, f.facts["leg"]), ("K-1", "main"))
        self.assertEqual(r.legs[1].rooms, ("LAB N", "LAB S"))

    def test_a_partition_clear_of_the_lane(self):
        self.assertEqual(self.egress(construction=[lanes.partition("LAB", 25, 35, 45)]).failures, [])


# The lane room starts 6 ft east of SOUTH's east wall, so the passage leg has a second segment: x 30 to 36.
EAST = {"HALL": "0 12; 36 12; 36 20; 0 20", "LAB": "36 0; 50 0; 50 30; 36 30"}
TALL_NORTH = "0 20; 60 20; 60 30; 0 30"


def outlines(**changed):
    """The rows of rooms.csv with the outlines of `changed`."""
    return [lanes.room(n, changed.get(n)) for n in lanes.ROOMS]


def crate(x, y, room="HALL", number=3, w=2, d=2):
    return dict(lanes.item(number, "crate", room, x, y), w_ft=str(w), d_ft=str(d))


def with_crate(*args, **kwargs):
    return lanes.ITEMS + [crate(*args, **kwargs)]


def east(**cells):
    return {"rooms": outlines(**EAST),
            "openings": lanes.doors(first=lanes.first_door(**dict({"x1": "36", "x2": "36"}, **cells)))}


def last(**cells):
    return lanes.doors(last=lanes.exit_door(**cells))


class SecondSegment(Lane):
    """The passage leg from the south room's east edge on to the first door."""

    def test_a_body_in_it(self):
        r = self.egress(equipment=with_crate(33, 16), **east())
        self.assertEqual(self.bodies(r), {"#3": ("report", "passage", 2.0)})

    def test_a_partition_in_it(self):
        r = self.egress(construction=[lanes.partition("HALL", 17, 32, 35)], **east())
        self.assertIn("lane_partition", self.failed(r))

    def test_a_wall_across_it(self):
        rooms = outlines(NORTH="0 20; 30 20; 30 24; 60 24; 60 30; 0 30", **EAST)
        r = self.egress(figures=given("2"), rooms=rooms, openings=east(y1="21", y2="27")["openings"])
        self.assertFalse(r.legs[0].checked)


class Reach(Lane):
    def test_a_wide_body_past_the_end_of_a_leg(self):
        r = self.egress(rooms=outlines(NORTH="10 20; 30 20; 30 30; 10 30"), equipment=with_crate(7.5, 16, w=3, d=6))
        self.assertEqual(self.bodies(r), {"#3": ("report", "passage", 1.0)})
        r = self.egress(rooms=outlines(LAB="30 0; 60 0; 60 30; 30 30"), equipment=with_crate(52.5, 16, "LAB", w=3, d=6))
        self.assertEqual(self.bodies(r), {"#3": ("report", "main", 1.0)})

    def test_a_body_beside_a_slanted_leg(self):
        for at in ((40, 24.3), (40, 18)):
            with self.subTest(at=at):
                r = self.egress(openings=last(y1="24", y2="28"), equipment=with_crate(*at, room="LAB"))
                self.assertIn("#3", self.bodies(r))

    def test_a_leg_into_or_near_a_wall(self):
        cases = {"crosses": (TALL_NORTH, last(y1="24", y2="28")),
                 "ends near": (TALL_NORTH, last(y1="17", y2="21")),
                 "starts near": (TALL_NORTH, lanes.doors(first=lanes.first_door(y1="17", y2="21"))),
                 "closing edge": ("60 20; 60 30; 0 30; 0 20", last(y1="24", y2="28"))}
        for name, (north, openings) in cases.items():
            with self.subTest(name):
                r = self.egress(rooms=outlines(NORTH=north), openings=openings)
                self.assertFalse(r.legs[1].checked)

    def test_a_small_overrun_of_a_wall(self):
        self.assertEqual(self.checked(self.egress(figures=given("8.1"))), (False, False))
        self.assertEqual(self.egress(figures=given("8")).failures, [])
        rooms = outlines(NORTH="0 20; 10 20; 10 22; 30 22; 30 30; 0 30", SOUTH="0 0; 30 0; 30 10; 10 10; 10 12; 0 12")
        self.assertFalse(self.egress(figures=given("9"), rooms=rooms).legs[0].checked)

    def test_what_is_clear_of_the_lane(self):
        cases = {
            "west of the passage leg": dict(rooms=outlines(NORTH="10 20; 30 20; 30 30; 10 30"),
                                            equipment=with_crate(4, 16)),
            "past the exit": dict(rooms=outlines(LAB="30 0; 60 0; 60 30; 30 30"),
                                  equipment=with_crate(56, 16, "LAB")),
            "beside the passage leg": dict(equipment=with_crate(15, 13)),
            "a short north wall": dict(rooms=outlines(NORTH="0 20; 20 20; 20 30; 0 30")),
            "a deep north room": dict(rooms=outlines(NORTH="0 20; 30 20; 30 40; 0 40"), openings=last(y1="4", y2="8")),
            "a partition at the edge": dict(construction=[lanes.partition("HALL", 18.2, 10, 20)]),
        }
        for name, files in cases.items():
            with self.subTest(name):
                r = self.egress(**files)
                self.assertEqual((r.findings, r.failures, self.checked(r)), ([], [], (True, True)))

    def test_a_partition_is_tested_against_its_own_rooms_leg(self):
        r = self.egress(construction=[lanes.partition("LAB", 16, 31, 45)])
        self.assertEqual([(f.case, f.facts["leg"]) for f in r.failures], [("lane_partition", "main")])
        # a stated limit of the gate: drawn past its own room, it stands in the other room's leg unseen. The reader
        # refuses a partition outside its room, so its line is moved after the read
        state, lay = self.state(construction=[lanes.partition("HALL", 17, 10, 20)])
        next(c for c in state.construction if c.id == "K-1").line = ((35.0, 17.0), (45.0, 17.0))
        self.assertEqual(check_layout.egress(state, lay).failures, [])

    def test_an_unchecked_passage_lists_no_body(self):
        r = self.egress(figures=given("10"), moves=[lanes.move(1, "HALL", 15, 16)])
        self.assertEqual(r.findings, [])


class Drawn(Lane):
    def test_a_door_drawn_inside_the_lane_room_ends_the_leg_there(self):
        # a stated limit: the door is not checked to lie on a wall
        r = self.egress(openings=last(x1="36", x2="36"), equipment=with_crate(45, 16, "LAB"))
        self.assertEqual((r.legs[1].points, r.findings, r.failures), (((30, 16), (36, 16)), [], []))


class SplitWalls(Lane):
    def test_both_walls_split(self):
        r = self.egress(figures=given("10"), construction=[lanes.partition("NORTH", 25, 0, 30),
                                                           lanes.partition("SOUTH", 6, 0, 30, id="K-9")])
        found = self.failed(r)
        self.assertEqual(found["lane_passage_unchecked"].facts["why"]["walls"], ["NORTH", "SOUTH"])
        self.assertEqual(found["lane_main_unchecked"].walls, ("NORTH", "SOUTH"))

    def test_a_split_south_wall_leaves_the_line_where_it_was(self):
        r = self.egress(construction=[lanes.partition("SOUTH", 6, 0, 30)])
        self.assertEqual(r.legs[0].points[0], (0, 16))

    def without_outline(self, half, **files):
        state, lay = self.state(construction=[lanes.partition("NORTH", 25, 0, 30)], **files)
        state.register.room(half).outline = []
        return check_layout.egress(state, lay)

    def test_either_half_with_no_outline(self):
        for half in ("NORTH N", "NORTH S"):
            with self.subTest(half):
                r = self.without_outline(half)
                self.assertEqual((self.checked(r), r.legs[0].points), ((False, False), ()))

    def test_no_main_leg_to_call_unchecked(self):
        r = self.without_outline("NORTH S", openings=[d for d in lanes.doors() if d["id"] != "D1"])
        self.assertNotIn("lane_main_unchecked", self.failed(r))

    def test_a_body_in_either_half_of_the_passage_room(self):
        r = self.egress(construction=[lanes.partition("HALL", 18, 10, 20)], moves=[lanes.move(1, "HALL S", 5, 16)])
        self.assertIn("#1", self.bodies(r))


class Counted(Lane):
    def test_just_inside_the_limits(self):
        for name, files in {"under the headroom": {"fixed": [lanes.mounted(15, 16, 6.245)]},
                            "thin and raised": {"fixed": [lanes.mounted(15, 16, 3, h=0.1)]},
                            "barely in": {"moves": [lanes.move(1, "HALL", 15, 18.985)]}}.items():
            with self.subTest(name):
                self.assertEqual(len(self.egress(**files).findings), 1)

    def test_class_follows_the_item(self):
        # undecided and never moved: it waits
        r = self.egress(equipment=[lanes.ITEMS[0], lanes.item(2, "kiln", "HALL", 15, 16)])
        self.assertEqual(self.bodies(r), {"#2": ("wait", "passage", 2.0)})
        # moved only in a later phase: not yet the layout's
        r = self.egress(equipment=with_crate(15, 16), moves=[lanes.move(3, "NORTH", 20, 26, phase="2")])
        self.assertEqual(self.bodies(r), {"#3": ("report", "passage", 2.0)})

    def test_findings_are_in_the_items_order(self):
        r = self.egress(equipment=lanes.ITEMS + [crate(20, 16, number=4), crate(10, 16)])
        self.assertEqual([f.a for f in r.findings], ["#3", "#4"])

    def test_across_or_into(self):
        r = self.egress(moves=[lanes.move(1, "HALL", 15, 17.25)])
        self.assertEqual(r.findings[0].case, "lane_into")


class Facts(Lane):
    def test_a_last_door_from_another_room(self):
        r = self.egress(openings=last(room_a="SOUTH"))
        self.assertIn("lane_no_exit", self.failed(r))
        r = self.egress(openings=last(room_a="SOUTH"), figures=given("4"))
        self.assertEqual((r.legs[1].checked, self.failed(r)["lane_no_exit"].facts["unchecked"]), (False, "main_leg"))

    def test_an_unlinked_first_exit_does_not_stand_in(self):
        openings = lanes.doors(first=lanes.first_door(room_a="NORTH", exit="yes", clear_width_ft="1"))
        r = self.egress(openings=openings, moves=[lanes.move(1, "LAB", 40, 18)])
        self.assertEqual((r.width, r.stand_in, self.bodies(r)), (4.0, "D2", {"#1": ("fail", "main", 1.0)}))

    def test_a_given_width_checks_a_door_not_marked_as_exit(self):
        r = self.egress(openings=last(exit="no"), figures=given("4"), moves=[lanes.move(1, "LAB", 40, 16)])
        f = self.failed(r)["lane_no_exit"]
        self.assertEqual((f.facts["unchecked"], f.facts["lost"]["opening"], f.estimated), ("", "D2", True))
        self.assertEqual((self.checked(r), self.bodies(r)), ((True, True), {"#1": ("fail", "main", 2.0)}))

    def test_what_an_estimate_decides(self):
        self.assertEqual([f.estimated for f in self.egress(figures=given("10")).failures], [True, True])
        r = self.egress(construction=[lanes.partition("HALL", 18, 10, 20)])
        self.assertTrue(self.failed(r)["lane_partition"].estimated)
        r = self.egress(openings=lanes.doors(first=lanes.first_door(room_b="SOUTH")))
        self.assertEqual(self.failed(r)["lane_main_no_door"].about, "LAB")
        self.assertEqual(self.egress(openings=last(basis="estimated")).basis["basis"], "estimated")

    def test_walls_that_meet_leave_no_passage(self):
        r = self.egress(rooms=outlines(SOUTH="0 0; 30 0; 30 20; 0 20"))
        self.assertEqual(self.failed(r)["lane_passage_unchecked"].facts["why"]["case"], "no_passage")
        self.assertEqual(r.legs[0].points, ())

    def test_the_passage_line_is_midway_from_the_north_rooms_west_edge(self):
        rooms = outlines(SOUTH="0 0; 30 0; 30 11; 0 11", HALL="0 11; 30 11; 30 20; 0 20")
        self.assertIn("#3", self.bodies(self.egress(rooms=rooms, equipment=with_crate(15, 12.6))))
        rooms = outlines(NORTH="0 20; 25 20; 25 30; 0 30", SOUTH="5 0; 30 0; 30 12; 5 12")
        self.assertEqual(self.egress(rooms=rooms).legs[0].points[:2], ((0, 16), (30, 16)))


class EveryRow(Lane):
    """Every row and corner counts, not the first alone."""

    def test_the_second_fixed_item(self):
        clear = lanes.mounted(45, 25, 3, room_name="LAB")
        r = self.egress(fixed=[clear, lanes.mounted(15, 16, 3, id="M2")])
        self.assertEqual(self.bodies(r), {"M2": ("report", "passage", 2.0)})

    def test_the_second_construction_row(self):
        r = self.egress(construction=[lanes.partition("LAB", 25, 35, 45),
                                      lanes.partition("HALL", 18, 10, 20, id="K-9")])
        self.assertEqual([(f.case, f.part) for f in r.failures], [("lane_partition", "K-9")])

    def test_a_corner_of_a_body_beside_a_slanted_leg(self):
        r = self.egress(openings=last(y1="4", y2="8"), fixed=[lanes.mounted(41.305, 13.11, 3, room_name="LAB")])
        self.assertEqual(self.bodies(r), {"M1": ("report", "main", 0.2)})

    def test_an_outline_listed_from_another_corner(self):
        r = self.egress(rooms=outlines(NORTH="30 20; 30 30; 0 30; 0 20"), fixed=[lanes.mounted(5, 16, 3)])
        self.assertEqual(self.bodies(r), {"M1": ("report", "passage", 2.0)})

    def test_a_leg_inside_an_outline_reads_checked(self):
        # a stated limit: only the edges of the rooms beside the passage are tested
        r = self.egress(rooms=outlines(NORTH="0 13; 60 13; 60 30; 0 30", SOUTH="0 0; 30 0; 30 8; 0 8"))
        self.assertEqual(self.checked(r), (False, True))


if __name__ == "__main__":
    unittest.main()
