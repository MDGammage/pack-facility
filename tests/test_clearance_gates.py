"""The sprinkler and installation-space gates and the station lists (spec clearance-gates), on the made-up rooms of
tests/lanes.py: ceilings at 10 ft, NORTH 30 x 10 ft, SOUTH 30 x 12 ft, item 2 undecided, and the made-up gate figures
of tests/layouts.py (1.25 ft clear under the sprinkler heads, 0.07 scale uncertainty).
"""
import dataclasses
import unittest

from facility_pack import check_layout, layout

from tests import lanes
from tests import layouts

HEADS = {"head_height_ft": "9", "head_basis": "measured", "head_source": "tape"}


def item(number, room="NORTH", x=4, y=26, h=4, install=None, **cells):
    row = dict(lanes.item(number, "machine %d" % number, room, x, y), h_ft=str(h), **cells)
    if install:
        row.update(install_w_ft=str(install[0]), install_d_ft=str(install[1]), install_basis="spec",
                   install_source="maker")
    return row


def built(room="HALL", h=3, z=0, **cells):
    """A built item of construction.csv, id K-2, with no clear zone."""
    return layouts.built(**dict({"room": room, "x_ft": "20", "y_ft": "16", "h_ft": str(h), "z_ft": str(z),
                                 "clear_side": "", "clear_depth_ft": "", "clear_basis": "", "clear_source": ""},
                                **cells))


def station(kind="eyewash", x=10, y=4, room="SOUTH", ident="E1", **cells):
    return lanes.mounted(x, y, 0, h=4, room_name=room, **dict({"id": ident, "kind": kind}, **cells))


class Gate(unittest.TestCase):
    def state(self, phase=1, **files):
        d = lanes.folder(self, **files)
        reg = lanes.read_register(d)
        lay = lanes.read(d, reg)
        return layout.state(reg, lay, phase), lay


class Sprinkler(Gate):
    def found(self, **files):
        return {f.a: f for f in check_layout.sprinkler(*self.state(**files))}

    def test_a_placed_item_fails_an_undecided_one_waits_and_one_that_never_moves_is_reported(self):
        found = self.found(equipment=[item(1, h=9), item(2, "SOUTH", 4, 4, h=9), item(3, x=10, h=9)],
                           moves=[lanes.move(1, "LAB", 40, 5)])
        self.assertEqual({name: (f.cls, f.question) for name, f in found.items()},
                         {"#1": ("fail", ""), "#2": ("wait", "keep the kiln?"), "#3": ("report", "")})
        f = found["#1"]
        self.assertEqual((f.kind, f.case, f.b, f.amount_ft), ("sprinkler", "sprinkler_short", "LAB", 0.25))
        self.assertEqual(f.facts, {"top_ft": 9.0, "top_basis": "measured", "raised": False, "heads": False,
                                   "under_ft": 10.0, "under_basis": "measured", "clear_ft": 1.0,
                                   "required_ft": 1.25})

    def test_an_undecided_item_waits_even_when_placed(self):
        found = self.found(equipment=[item(2, "SOUTH", 4, 4, h=9)], moves=[lanes.move(2, "LAB", 40, 5)])
        self.assertEqual(found["#2"].cls, "wait")

    def test_a_shortfall_of_the_tolerance_or_less_is_not_reported(self):
        found = self.found(equipment=[item(1, h=8.75), item(3, x=10, h=8.76), item(4, x=16, h=8.77)], moves=[])
        self.assertEqual({name: f.amount_ft for name, f in found.items()}, {"#4": 0.02})

    def test_the_clearance_is_measured_from_the_head_height(self):
        rooms = [dict(lanes.room(n), **(HEADS if n == "NORTH" else {})) for n in lanes.ROOMS]
        found = self.found(rooms=rooms, equipment=[item(1, h=8), item(3, "SOUTH", 10, 4, h=8)])
        self.assertEqual(list(found), ["#1"])
        facts = found["#1"].facts
        self.assertEqual((facts["heads"], facts["under_ft"], facts["clear_ft"]), (True, 9.0, 1.0))

    def test_a_built_item_under_the_heads_fails_and_a_raised_one_says_so(self):
        on_floor = self.found(construction=[built(h=9)])["K-2"]
        self.assertEqual((on_floor.cls, on_floor.b, on_floor.amount_ft), ("fail", "HALL", 0.25))
        self.assertEqual((on_floor.facts["raised"], on_floor.facts["top_basis"]), (False, "estimated"))
        raised = self.found(construction=[built(h=4, z=5)])["K-2"]
        self.assertEqual((raised.facts["top_ft"], raised.facts["raised"]), (9.0, True))

    def test_a_shortfall_of_exactly_the_tolerance_as_computed_is_not_reported(self):
        state, lay = self.state(equipment=[item(1, h=10)], moves=[])
        lay = dataclasses.replace(lay, rules=dataclasses.replace(lay.rules, sprinkler_clear_ft=0.01))
        self.assertEqual(check_layout.sprinkler(state, lay), [])

    def test_the_basis_of_the_height_above_is_the_head_heights(self):
        heads = dict(HEADS, head_basis="estimated")
        rooms = [dict(lanes.room(n), **(heads if n == "NORTH" else {})) for n in lanes.ROOMS]
        self.assertEqual(self.found(rooms=rooms, equipment=[item(1, h=8)], moves=[])["#1"].facts["under_basis"],
                         "estimated")

    def test_an_existing_fixed_item_at_the_ceiling_is_not_reported(self):
        self.assertEqual(self.found(fixed=[lanes.mounted(5, 16, 8, h=2)]), {})

    def test_a_fixed_item_with_the_id_of_a_standing_construction_item_is_checked_as_placed(self):
        # the register's M1 reaches the ceiling; a utility of the same id stands as a construction item
        found = check_layout.sprinkler(*self.state(fixed=[lanes.mounted(5, 16, 8, h=2)],
                                                   construction=[layouts.utility(id="M1", room="HALL", phase="1")]))
        self.assertEqual([(f.a, f.cls, f.facts["top_ft"]) for f in found], [("M1", "fail", 10.0)])

    def test_that_fixed_item_is_not_checked_before_the_construction_item_stands(self):
        found = check_layout.sprinkler(*self.state(phase=0, fixed=[lanes.mounted(5, 16, 8, h=2)],
                                                   construction=[layouts.utility(id="M1", room="HALL", phase="1")]))
        self.assertEqual(found, [])


class InstallationSpace(Gate):
    def gate(self, fits=None, **files):
        return {f.a: f for f in check_layout.clearance(*self.state(**files), fits_out=fits)}

    def rooms(self, name, outline=None, basis="measured"):
        return [dict(lanes.room(n, outline if n == name else None),
                     outline_basis=basis if n == name else "measured") for n in lanes.ROOMS]

    def test_a_space_too_large_for_the_room_fails_waits_or_is_reported(self):
        found = self.gate(equipment=[item(1, install=(31, 5)), item(2, "SOUTH", 4, 4, install=(31, 5)),
                                     item(3, x=10, install=(31, 5))], moves=[lanes.move(1, "NORTH", 5, 26)])
        self.assertEqual({name: (f.cls, f.case, f.question) for name, f in found.items()},
                         {"#1": ("fail", "install_no_fit", ""), "#2": ("wait", "install_no_fit", "keep the kiln?"),
                          "#3": ("report", "install_no_fit", "")})
        f = found["#1"]
        self.assertEqual((f.kind, f.b, f.amount_ft), ("clearance", "NORTH", 0.0))
        self.assertEqual(f.facts, {"w_ft": 31.0, "d_ft": 5.0, "basis": "spec", "room_w_ft": 30, "room_d_ft": 10,
                                   "outline_basis": "measured"})

    def test_the_rooms_overall_size_is_of_its_own_outline_wherever_it_stands(self):
        # LAB runs from x = 30 to 50 and y = 0 to 30
        facts = self.gate(equipment=[item(1, "LAB", 40, 5, install=(31, 31))], moves=[])["#1"].facts
        self.assertEqual((facts["room_w_ft"], facts["room_d_ft"]), (20, 30))

    def test_the_space_keeps_its_own_basis(self):
        row = dict(item(1, install=(31, 5)), install_basis="estimated")
        self.assertEqual(self.gate(equipment=[row], moves=[])["#1"].facts["basis"], "estimated")

    def test_a_tight_fit_in_a_half_of_a_split_room_names_the_room(self):
        # the partition at y = 25 leaves each half 30 ft by about 4.8 ft
        found = self.gate(rooms=self.rooms("NORTH", basis="estimated"), equipment=[item(1, y=22, install=(29, 4.6))],
                          construction=[lanes.partition("NORTH", 25, 0, 30)], moves=[])
        self.assertEqual((found["#1"].case, found["#1"].facts["parent"]), ("install_tight", "NORTH"))
        self.assertNotEqual(found["#1"].b, "NORTH")

    def test_a_wall_overrun_within_the_tolerance_is_found_from_either_side(self):
        # two stepped outlines and their mirror images across the diagonal: each space overruns a wall by less than
        # 0.01 ft and is found only with the box held against the right-hand or the left-hand, upper or lower, vertex
        step = [(0, 0), (0, 9.004), (2, 9.004), (2, 9), (9, 9), (9, 0)]
        ell = [(0, 0), (0, 6), (4, 6), (4, 9), (7, 9), (7, 0)]
        for size, outline in (((9.012, 6.008), step), ((6.008, 7.008), ell)):
            for turned in (outline, [(y, x) for x, y in outline]):
                with self.subTest(size=size, outline=turned):
                    self.assertTrue(check_layout._space_fits(*size, turned))

    def test_a_space_that_fits_a_diagonal_room_only_turned_is_found(self):
        # a rhombus 20 ft across and 30 ft long: 16 x 8 ft fits only as 8 x 16 ft, off every vertex coordinate
        rooms = self.rooms("LAB", "40 0; 50 15; 40 30; 30 15")
        self.assertEqual(self.gate(rooms=rooms, equipment=[item(1, "LAB", 40, 15, install=(16, 8))]), {})

    def test_a_space_that_fits_either_way_round_is_recorded(self):
        fits = []
        self.assertEqual(self.gate(fits, equipment=[item(1, install=(8, 25))]), {})
        self.assertEqual(fits, [{"case": "install_fits", "key": "#1", "room": "NORTH", "w_ft": 8.0, "d_ft": 25.0,
                                 "basis": "spec", "room_w_ft": 30, "room_d_ft": 10, "outline_basis": "measured"}])

    def test_nothing_standing_in_the_room_is_considered(self):
        filling = item(3, x=15, y=25, w_ft="30", d_ft="10")
        self.assertEqual(self.gate(equipment=[item(1, install=(25, 8)), filling]), {})

    def test_the_tolerance_is_given_to_one_wall_of_a_plain_pair_not_both(self):
        # NORTH is 30 ft long: 0.01 ft past one wall passes, 0.015 ft does not, though half of it would at each wall
        self.assertEqual(self.gate(equipment=[item(1, install=(30.01, 5))]), {})
        self.assertEqual(list(self.gate(equipment=[item(1, install=(30.015, 5))])), ["#1"])

    def test_a_tight_fit_on_an_estimated_outline_is_reported_whoever_placed_the_item(self):
        # 30 x 10 ft shrunk by 0.07 is 27.9 x 9.3 ft
        found = self.gate(rooms=self.rooms("NORTH", basis="estimated"),
                          equipment=[item(1, install=(29, 9)), item(2, x=10, install=(29, 9)),
                                     item(3, x=16, install=(27, 9))], moves=[lanes.move(1, "NORTH", 5, 26)])
        self.assertEqual({name: (f.cls, f.case, f.question) for name, f in found.items()},
                         {"#1": ("report", "install_tight", ""), "#2": ("report", "install_tight", "")})
        self.assertEqual((found["#1"].facts["parent"], found["#1"].facts["outline_basis"]), ("NORTH", "estimated"))

    def test_the_same_fit_on_a_measured_outline_is_clean(self):
        self.assertEqual(self.gate(equipment=[item(1, install=(29, 9))]), {})

    def test_a_diagonal_wall_is_searched_off_the_vertex_coordinates(self):
        # a square standing on a corner: an 8 ft box fits only about its middle, off every vertex coordinate
        rooms = self.rooms("LAB", "40 0; 50 10; 40 20; 30 10")
        self.assertEqual(self.gate(rooms=rooms, equipment=[item(1, "LAB", 40, 10, install=(8, 8))]), {})
        self.assertEqual(list(self.gate(rooms=rooms, equipment=[item(1, "LAB", 40, 10, install=(11, 11))])), ["#1"])

    def test_items_with_no_installation_space_are_listed_and_not_judged(self):
        state, lay = self.state(equipment=[item(3, x=10), item(1), item(4, x=16, install=(31, 5))])
        self.assertEqual(check_layout.no_installation_space(state), [1, 3])
        self.assertEqual([f.a for f in check_layout.clearance(state, lay)], ["#4"])


class Stations(Gate):
    EQUIPMENT = [item(1, "SOUTH", 14, 4), item(2, "SOUTH", 20, 4), item(3, "SOUTH", 5, 4), item(4, "SOUTH", 28, 4),
                 item(5, "NORTH", 10, 25)]

    def listed(self, fixed, n=None, **files):
        state, _ = self.state(fixed=fixed, equipment=self.EQUIPMENT, **files)
        return check_layout.stations(state) if n is None else check_layout.stations(state, n)

    def test_the_three_nearest_items_of_the_room_are_listed_in_inches(self):
        (got,) = self.listed([station()])
        self.assertEqual((got.id, got.name, got.room), ("E1", "E1 eyewash", "SOUTH"))
        self.assertEqual(got.nearest, [("#1 machine 1", 30.0), ("#3 machine 3", 42.0), ("#2 machine 2", 102.0)])

    def test_only_equipment_of_the_stations_own_room_is_listed(self):
        (got,) = self.listed([station()], n=10)
        self.assertEqual(len(got.nearest), 4)
        self.assertNotIn("#5 machine 5", [name for name, _ in got.nearest])

    def test_the_distance_is_the_plan_distance_between_the_rectangles_either_way_north_or_south(self):
        # the station is 1 ft square at (10, 4) and each machine 2 ft square: #1 is 3 ft north, #2 2 ft south, and #3
        # is 3 ft east and 4 ft north of it, corner to corner
        equipment = [item(1, "SOUTH", 10, 8.5), item(2, "SOUTH", 10, 0.5), item(3, "SOUTH", 14.5, 9.5)]
        state, _ = self.state(fixed=[station()], equipment=equipment, moves=[])
        (got,) = check_layout.stations(state)
        self.assertEqual(got.nearest, [("#2 machine 2", 24.0), ("#1 machine 1", 36.0), ("#3 machine 3", 60.0)])

    def test_the_caller_may_ask_for_another_number(self):
        (got,) = self.listed([station()], n=1)
        self.assertEqual(got.nearest, [("#1 machine 1", 30.0)])

    def test_the_words_are_found_in_the_kind_or_label_in_any_letter_case(self):
        got = self.listed([station("SafetyShower", x=2, ident="S1"), station("EYEWASH", x=8, ident="E2"),
                           station("cabinet", x=11, ident="C1", label="EyeWash unit")])
        self.assertEqual([s.id for s in got], ["C1", "E2", "S1"])

    def test_eye_wash_with_a_space_is_not_recognised(self):
        self.assertEqual(self.listed([station("eye wash", label="wash point")]), [])

    def test_a_rounded_tie_goes_by_the_items_text_and_decides_who_is_listed(self):
        # #2 is 13.20012 in. from the station and #10 13.20024 in.: both are given as 13.2
        equipment = [item(2, "SOUTH", 12.60001, 4), item(10, "SOUTH", 7.39998, 4)]
        state, _ = self.state(fixed=[station()], equipment=equipment, moves=[])
        (got,) = check_layout.stations(state, 1)
        self.assertEqual(got.nearest, [("#10 machine 10", 13.2)])

    def test_a_built_station_is_listed(self):
        got = self.listed([], construction=[built(label="shower head", x_ft="10", y_ft="4", room="SOUTH")])
        self.assertEqual([s.id for s in got], ["K-2"])


class Coverage(unittest.TestCase):
    def covers(self, fixed=(), openings=None):
        """{room: Cover} of the register alone: no layout is applied."""
        reg = lanes.read_register(lanes.folder(self, fixed=fixed, openings=openings))
        return {c.room: c for c in check_layout.coverage(layout.State(0, reg, [], [], {}, []))}

    def test_with_no_station_every_room_lacks_both_and_none_serves_it(self):
        got = self.covers()
        self.assertEqual({room: (c.lacks, c.served) for room, c in got.items()},
                         {room: (["shower", "eyewash"], []) for room in lanes.ROOMS})

    def test_a_station_of_both_kinds_serves_both_lacks_once_and_its_own_room_is_not_listed(self):
        got = self.covers([station("shower", label="eyewash", room="SOUTH")])
        self.assertNotIn("SOUTH", got)
        self.assertEqual(got["NORTH"].served, [(["shower", "eyewash"], "E1", "SOUTH", ["D3", "D4"])])

    def test_a_room_with_one_kind_lacks_only_the_other(self):
        got = self.covers([station("eyewash", room="SOUTH"), station("shower", x=40, y=5, room="LAB", ident="S1")])
        self.assertEqual((got["SOUTH"].lacks, got["SOUTH"].served),
                         (["shower"], [(["shower"], "S1", "LAB", ["D4", "D1"])]))
        self.assertEqual(got["NORTH"].served, [(["shower"], "S1", "LAB", ["D3", "D1"]),
                                               (["eyewash"], "E1", "SOUTH", ["D3", "D4"])])

    def test_the_fewest_openings_then_the_shortest_plan_distance_choose(self):
        got = self.covers([station(x=2, y=2, room="SOUTH", ident="E1"), station(x=12, y=10, room="SOUTH", ident="E2"),
                           station(x=40, y=5, room="LAB", ident="E3")])
        self.assertEqual(got["HALL"].served[0][1:3], ("E2", "SOUTH"))

    def chosen(self, *stations):
        return self.covers([station(x=x, y=y, room=room, ident=ident) for ident, room, x, y in stations]
                           )["NORTH"].served[0][1]

    def test_fewer_openings_win_over_a_shorter_distance(self):
        self.assertEqual(self.chosen(("E1", "HALL", 29, 13), ("E2", "SOUTH", 12, 11)), "E1")

    def test_the_plan_distance_counts_both_directions(self):
        # from NORTH's door at (12, 20) through SOUTH's at (12, 12)
        self.assertEqual(self.chosen(("E1", "SOUTH", 12, 1), ("E2", "SOUTH", 20, 11)), "E2")
        self.assertEqual(self.chosen(("E1", "SOUTH", 29, 12), ("E2", "SOUTH", 12, 5)), "E2")

    def test_a_route_off_the_corridor_wins_with_more_openings(self):
        openings = [lanes.NORTH_DOOR, lanes.SOUTH_DOOR, lanes.door("D8", "SOUTH", "LAB", (30, 4, 30, 8)),
                    lanes.door("D6", "NORTH", "outside", (0, 24, 0, 28)),
                    lanes.door("D7", "LAB", "outside", (50, 4, 50, 8))]
        got = self.covers([station(x=40, y=5, room="LAB")], openings=openings)
        self.assertEqual(got["NORTH"].served[0][3], ["D3", "D4", "D8"])
        # with no way round inside, the corridor is a step of its own
        got = self.covers([station(x=40, y=5, room="LAB")], openings=openings[3:])
        self.assertEqual(got["NORTH"].served[0][3], ["D6", "corridor", "D7"])

    def test_a_rounded_tie_in_length_goes_by_the_station_id_as_text(self):
        # E2's route is the shorter by less than the third decimal of a foot
        got = self.covers([station(x=10.0001, y=4, ident="E2"), station(x=14, y=4, ident="E10")])
        self.assertEqual(got["HALL"].served[0][1], "E10")

    def test_no_route_goes_through_the_exterior(self):
        openings = [lanes.door("D6", "NORTH", "exterior", (0, 24, 0, 28), exit="yes"), lanes.exit_door()]
        got = self.covers([station(x=40, y=5, room="LAB")], openings=openings)
        self.assertEqual(got["NORTH"].served, [])


if __name__ == "__main__":
    unittest.main()
