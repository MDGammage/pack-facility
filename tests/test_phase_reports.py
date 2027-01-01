"""Every gate on each phase of a layout, and the ranked estimates (spec phase-reports), on the made-up rooms of
tests/lanes.py.
"""
import unittest
from types import SimpleNamespace as NS
from unittest import mock

from facility_pack import check_layout

from tests import lanes
from tests import layouts


def item(number, name, room, x, y, h=4, estimated=(), **cells):
    """lanes.item with the height `h` and an estimated basis for each dimension named in `estimated`."""
    row = dict(lanes.item(number, name, room, x, y), h_ft=str(h), **cells)
    row.update({"%s_basis" % d: "estimated" for d in estimated})
    return row


class Reports(unittest.TestCase):
    def reports(self, **files):
        d = lanes.folder(self, **files)
        reg = lanes.read_register(d)
        return check_layout.phases(reg, lanes.read(d, reg))

    def report(self, phase=1, **files):
        return self.reports(**files)[phase]

    def measure(self, report):
        return {m.what: m for m in report.measure}


class Phases(Reports):
    def test_there_is_one_report_per_phase_with_its_own_changes(self):
        got = self.reports(moves=[lanes.move(1, "LAB", 40, 5), layouts.gone(number="2", phase="3")])
        self.assertEqual([r.phase for r in got], [0, 1, 2, 3])
        self.assertEqual([r.changes for r in got],
                         [[], [{"case": "moves", "moves": [(1, "LAB")]}], [], [{"case": "outs", "numbers": [2]}]])

    def test_what_is_built_and_what_is_taken_out_are_listed(self):
        wall = lanes.partition("NORTH", 25, 5, 20)
        interim = layouts.built(id="K-2", room="SOUTH", x_ft="25", y_ft="6", until_phase="1", clear_side="",
                                clear_depth_ft="", clear_basis="", clear_source="")
        got = self.reports(construction=[wall, interim])
        self.assertEqual(got[1].changes, [{"case": "built", "items": [("K-2", "new bench", "SOUTH"),
                                                                      ("K-1", "wall", "NORTH")][::-1]}])
        self.assertEqual(got[2].changes, [{"case": "taken_out", "items": [("K-2", "new bench", "SOUTH")]}])

    def test_a_door_path_takes_the_item_from_the_state_before_the_phase(self):
        got = self.reports(moves=[lanes.move(1, "LAB", 40, 5), lanes.move(1, "SOUTH", 20, 6, phase="2")])
        self.assertEqual([(d.number, d.from_room, d.to_room) for r in got for d in r.door_paths],
                         [(1, "NORTH", "LAB"), (1, "LAB", "SOUTH")])

    def test_the_first_phases_door_paths_start_from_the_register_with_nothing_applied(self):
        got = self.reports(moves=[lanes.move(1, "LAB", 40, 5, phase="0")])
        self.assertEqual([(d.number, d.from_room, d.to_room) for d in got[0].door_paths], [(1, "NORTH", "LAB")])


class Buckets(Reports):
    def test_a_placed_failure_is_in_the_failures_and_in_its_gate(self):
        r = self.report(equipment=[item(1, "press", "NORTH", 4, 26, h=9)], moves=[lanes.move(1, "NORTH", 5, 26)])
        (f,) = r.sprinkler
        self.assertEqual(f.cls, "fail")
        self.assertIn(f, r.failures)
        self.assertEqual((r.waiting, r.reported, r.undetermined, r.sprinkler_required), ([], [], [], 1.25))

    def test_an_undecided_result_waits_and_an_immovable_conflict_is_only_reported(self):
        r = self.report(equipment=[item(1, "press", "NORTH", 4, 26), item(3, "saw", "NORTH", 5, 26),
                                   item(2, "kiln", "SOUTH", 4, 4, h=9)], moves=[])
        self.assertEqual([(f.kind, f.a) for f in r.waiting], [("sprinkler", "#2")])
        self.assertEqual([(f.kind, f.a, f.b) for f in r.reported], [("overlap", "#1", "#3")])
        self.assertEqual([f for f in r.failures if getattr(f, "kind", "") in ("overlap", "sprinkler")], [])

    def test_the_lists_are_held_whole(self):
        r = self.report(equipment=[item(1, "press", "NORTH", 4, 26, install_w_ft="31", install_d_ft="5",
                                        install_basis="spec", install_source="maker"),
                                   item(2, "kiln", "SOUTH", 4, 4)],
                        fixed=[lanes.mounted(10, 4, 0, h=4, room_name="SOUTH", id="E1", kind="eyewash")], moves=[])
        self.assertEqual([f.a for f in r.clearance], ["#1"])
        self.assertEqual((r.fits, r.no_space), ([], [2]))
        self.assertEqual([s.id for s in r.stations], ["E1"])
        self.assertEqual([c.room for c in r.coverage], ["NORTH", "SOUTH", "HALL", "LAB"])
        self.assertEqual((r.egress.openings, r.exits, r.state.phase, r.panel_width), (("D1", "D2"), [], 1, None))


class Estimates(Reports):
    def test_more_results_come_first_and_a_measured_value_is_not_listed(self):
        # item 1 is placed in NORTH over items 3 and 5 and under the heads: its position decides two overlaps and its
        # height one result, so the position comes first though the name sorts after; item 4 decides nothing
        r = self.report(equipment=[item(1, "press", "NORTH", 4, 26, h=9, estimated=("height",)),
                                   item(3, "saw", "NORTH", 10, 26, estimated=("position",)),
                                   item(5, "lathe", "NORTH", 10, 26),
                                   item(4, "drill", "NORTH", 20, 26, estimated=("footprint",))],
                        moves=[lanes.move(1, "NORTH", 10, 26)])
        got = [m.what for m in r.measure]
        self.assertLess(got.index("#1 position"), got.index("#1 height"))
        self.assertNotIn("#5 position", got)
        self.assertNotIn("#1 footprint", got)
        self.assertNotIn("#4 footprint", got)
        self.assertEqual([(x.check, x.items, x.phase, x.cls) for x in self.measure(r)["#1 height"].results],
                         [("sprinkler", ("#1",), 1, "fail")])

    def test_ties_go_to_the_gravest_then_the_name(self):
        r = self.report(equipment=[item(29, "kiln", "NORTH", 4, 26, h=9, estimated=("height",)),
                                   item(3, "saw", "NORTH", 10, 26, h=9, estimated=("height",)),
                                   item(2, "drum", "SOUTH", 4, 4, h=9, estimated=("height",))],
                        moves=[lanes.move(29, "NORTH", 5, 26)])
        self.assertEqual([(m.what, m.results[0].cls) for m in r.measure],
                         [("#29 height", "fail"), ("#2 height", "wait"), ("#3 height", "report")])

    def test_the_head_or_ceiling_height_behind_a_sprinkler_result_is_listed(self):
        rooms = [dict(lanes.room(n), height_basis="estimated") for n in lanes.ROOMS]
        r = self.report(rooms=rooms, equipment=[item(1, "press", "NORTH", 4, 26, h=9)], moves=[])
        m = self.measure(r)["NORTH ceiling height"]
        self.assertEqual((m.value, m.basis, m.source), ("10 ft", "estimated", "tape"))

    def test_an_outline_and_an_installation_space_behind_a_clearance_result_are_listed(self):
        rooms = [dict(lanes.room(n), outline_basis="estimated") for n in lanes.ROOMS]
        r = self.report(rooms=rooms, equipment=[item(1, "press", "NORTH", 4, 26, install_w_ft="31",
                                                     install_d_ft="5", install_basis="estimated",
                                                     install_source="guess")], moves=[])
        got = self.measure(r)
        self.assertEqual((got["#1 installation space"].value, got["NORTH outline"].value), ("31 × 5 ft", "as drawn"))

    def test_an_overlap_that_is_only_reported_lists_nothing(self):
        r = self.report(equipment=[item(1, "press", "NORTH", 4, 26, estimated=("position",)),
                                   item(3, "saw", "NORTH", 5, 26)], moves=[])
        self.assertEqual((len(r.reported), r.measure), (1, []))

    def test_a_reported_overlap_with_a_station_lists_its_estimates(self):
        wash = lanes.mounted(10, 4, 3, room_name="SOUTH", id="E1", kind="eyewash", position_basis="estimated")
        r = self.report(equipment=[item(3, "saw", "SOUTH", 10, 4, estimated=("position", "height"))],
                        fixed=[wash], moves=[])
        self.assertEqual([(f.cls, f.a, f.b) for f in r.reported], [("report", "#3", "E1")])
        self.assertEqual(sorted(m.what for m in r.measure), ["#3 height", "#3 position", "E1 height",
                                                             "E1 position"])

    def test_a_placement_failure_lists_the_body_and_the_outline(self):
        rooms = [dict(lanes.room(n), outline_basis="estimated") for n in lanes.ROOMS]
        r = self.report(rooms=rooms, equipment=[item(1, "press", "NORTH", 4, 26, estimated=("footprint",))],
                        moves=[lanes.move(1, "NORTH", 29.9, 26)])
        got = self.measure(r)
        self.assertIn("#1", [x["key"] for x in r.failures if isinstance(x, dict)])
        self.assertEqual([x.check for x in got["#1 footprint"].results], ["placement"])
        self.assertIn("placement", [x.check for x in got["NORTH outline"].results])

    def test_a_body_in_a_lane_leg_lists_the_exit_door_width_and_its_own_estimates(self):
        openings = lanes.doors(first=lanes.first_door(basis="estimated"), last=lanes.exit_door(basis="estimated"))
        r = self.report(openings=openings, equipment=[item(1, "press", "NORTH", 4, 26, estimated=("footprint",))],
                        moves=[lanes.move(1, "HALL", 15, 16)])
        got = self.measure(r)
        for what in ("#1 footprint", "D1 position", "D2 clear width"):
            self.assertIn("egress", [x.check for x in got[what].results], what)
        self.assertNotIn("D2 position", got)

    def test_a_door_path_that_does_not_pass_lists_what_it_rests_on(self):
        openings = lanes.doors(first=lanes.first_door(height_ft="", height_basis="", height_source=""))
        r = self.report(openings=openings, equipment=[item(1, "press", "NORTH", 4, 26)],
                        moves=[lanes.move(1, "LAB", 40, 5)])
        m = self.measure(r)["D1 door height"]
        self.assertEqual((m.value, [(x.check, x.items, x.cls) for x in m.results]),
                         ("TBD", [("door path", ("#1",), "estimates")]))


def finding(kind, a, b="NORTH", cls="fail"):
    return check_layout.Finding(cls, kind, a, b, 0.0)


def failure(about, **cells):
    """A failure of the lane or of the doorway gate, with the fields the report reads."""
    return NS(**dict({"about": about, "estimated": True, "walls": (), "part": "", "tapeable": False, "bodies": [],
                      "openings": (), "rooms": (), "room": ""}, **cells))


class Behind(Reports):
    """What each gate's result rests on. Every gate is replaced, so a test names what one gate returns: every outline,
    the four doors and a Phase 0 partition of NORTH are estimated, as are the positions of items 1 and 2."""

    def gated(self, placement=(), conflicts=(), door_paths=(), findings=(), lane=(), exits=(), doorway=(),
              unchecked=(), sprinkler=(), clearance=(), equipment=None, fixed=(), rooms=None, partitions=()):
        openings = [dict(o, basis="estimated") for o in lanes.doors()]
        equipment = equipment or [item(1, "press", "NORTH", 4, 26, estimated=("position",)),
                                  item(2, "kiln", "HALL", 4, 14, estimated=("position",)),
                                  item(3, "saw", "NORTH", 20, 26, estimated=("position",)),
                                  item(29, "drum", "NORTH", 25, 26, estimated=("position",)),
                                  item(5, "lathe", "SOUTH", 20, 4)]
        legs = (check_layout.Leg(("HALL",), (), True), check_layout.Leg(("LAB",), (), True))
        egress = check_layout.Egress(("D1", "D2"), legs, None, 4.0, "D2", {}, list(findings), list(lane))
        gates = {"placement": list(placement), "conflicts": list(conflicts), "door_paths": list(door_paths),
                 "egress": egress, "exits": list(exits), "doorways": NS(findings=list(doorway),
                                                                        failures=list(unchecked)),
                 "sprinkler": list(sprinkler), "clearance": list(clearance)}
        patches = [mock.patch.object(check_layout, name, lambda *a, _out=out: _out) for name, out in gates.items()]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)
        return self.report(
            openings=openings, equipment=equipment, fixed=fixed, moves=[],
            rooms=rooms or [dict(lanes.room(n), outline_basis="estimated") for n in lanes.ROOMS],
            construction=[lanes.partition("NORTH", 25, 5, 20, phase="0"), *partitions])

    def behind(self, report, check):
        return sorted(m.what for m in report.measure if check in [r.check for r in m.results])


class Doorway(Behind):
    D3 = ["D3 clear width", "D3 position"]

    def test_a_finding_rests_on_the_body_and_the_door(self):
        fail, wait = finding("doorway", "#1", "D3"), finding("doorway", "#2", "D4", "wait")
        r = self.gated(doorway=[fail, wait])
        self.assertEqual(self.behind(r, "doorway"), ["#1 position", "#2 position"] + self.D3 +
                         ["D4 clear width", "D4 position"])
        self.assertEqual((r.failures, r.waiting), ([fail], [wait]))

    def test_a_room_with_no_way_out_rests_on_what_closes_it_and_its_openings(self):
        x = failure("room", room="NORTH N", bodies=["#1", "NORTH N wall"], openings=("D3",))
        r = self.gated(unchecked=[x])
        self.assertEqual(self.behind(r, "way out"),
                         ["#1 position"] + self.D3 + ["K-1 position", "NORTH outline"])
        self.assertEqual(r.failures, [x])

    def test_a_wall_across_a_north_south_door_does_not_rest_on_the_partition(self):
        r = self.gated(unchecked=[failure("room", room="NORTH N", bodies=["NORTH N wall"], openings=("D1",))])
        self.assertEqual(self.behind(r, "way out"), ["D1 clear width", "D1 position", "NORTH outline"])

    def test_the_wall_of_a_room_that_is_not_split_rests_on_its_outline_alone(self):
        r = self.gated(unchecked=[failure("room", room="SOUTH", bodies=["SOUTH wall"], openings=("D4",))])
        self.assertEqual(self.behind(r, "way out"), ["D4 clear width", "D4 position", "SOUTH outline"])

    def test_a_door_the_authority_must_correct_is_not_to_be_measured(self):
        r = self.gated(unchecked=[failure("room", room="NORTH N", bodies=["#1", "NORTH N wall"], openings=("D3",)),
                                  failure("unchecked", openings=("D3",))])
        self.assertEqual(self.behind(r, "way out"), ["#1 position", "K-1 position", "NORTH outline"])
        self.assertEqual(self.behind(r, "doorway unchecked"), [])

    def test_a_tapeable_unchecked_doorway_rests_on_the_opening_and_the_outline(self):
        r = self.gated(unchecked=[failure("unchecked", openings=("D3",), rooms=("NORTH N",), tapeable=True)])
        self.assertEqual(self.behind(r, "doorway unchecked"), self.D3 + ["NORTH outline"])

    def test_a_tapeable_unchecked_doorway_is_still_to_be_measured_for_a_way_out(self):
        r = self.gated(unchecked=[failure("room", room="SOUTH", bodies=[], openings=("D4",)),
                                  failure("unchecked", openings=("D4",), rooms=("SOUTH",), tapeable=True)])
        self.assertEqual(self.behind(r, "way out"), ["D4 clear width", "D4 position"])

    def test_a_wall_of_a_half_rests_on_its_own_rooms_partition_only(self):
        x = failure("room", room="NORTH N", bodies=["NORTH N wall"], openings=("D3",))
        r = self.gated(unchecked=[x], partitions=[lanes.partition("SOUTH", 6, 0, 30, id="K-2", phase="0")])
        self.assertNotIn("K-2 position", self.behind(r, "way out"))
        self.assertIn("K-1 position", self.behind(r, "way out"))


class Exits(Behind):
    def test_a_room_with_no_exit_rests_on_the_doors_of_both_halves_and_the_partition(self):
        x = {"room": "NORTH N"}
        r = self.gated(exits=[x])
        self.assertEqual(self.behind(r, "exit"), ["D3 clear width", "D3 position", "K-1 position"])
        self.assertEqual((r.failures, r.exits), ([x], [x]))

    def test_a_room_that_is_not_split_rests_on_its_doors(self):
        r = self.gated(exits=[{"room": "SOUTH"}])
        self.assertEqual(self.behind(r, "exit"), ["D4 clear width", "D4 position"])

    def test_the_doors_that_join_a_room_from_either_side_are_listed(self):
        r = self.gated(exits=[{"room": "LAB"}])
        self.assertEqual(self.behind(r, "exit"), ["D1 clear width", "D1 position", "D2 clear width", "D2 position"])


class LaneEstimates(Behind):
    OUTLINES = ["NORTH outline", "SOUTH outline"]

    def test_the_passage_leg_not_checked(self):
        x = failure("passage")
        r = self.gated(lane=[x])
        self.assertEqual(self.behind(r, "egress"), ["D1 position", "D2 clear width"] + self.OUTLINES)
        self.assertEqual(r.failures, [x])

    def test_the_lane_room_leg_not_checked(self):
        r = self.gated(lane=[failure("LAB", walls=("NORTH",))])
        self.assertEqual(self.behind(r, "egress"), ["D1 position", "D2 clear width", "D2 position", "NORTH outline"])

    def test_a_leg_that_is_not_estimated_lists_nothing(self):
        r = self.gated(lane=[failure("passage", estimated=False), failure("LAB", estimated=False)])
        self.assertEqual(r.measure, [])

    def test_a_partition_across_the_lane_rests_on_it_and_the_line_of_its_leg(self):
        r = self.gated(lane=[failure("partition", part="K-1")])
        self.assertEqual(self.behind(r, "egress"), ["D1 position", "D2 clear width", "D2 position", "K-1 position"])

    def test_a_partition_in_the_passage_room_rests_on_the_passage_line(self):
        r = self.gated(lane=[failure("partition", part="K-2")],
                       partitions=[lanes.partition("HALL", 13, 0, 30, id="K-2", phase="0")])
        self.assertEqual(self.behind(r, "egress"), ["D1 position", "D2 clear width", "K-2 position"] + self.OUTLINES)

    def test_a_body_rests_on_the_line_of_the_leg_of_its_room(self):
        for name, b, want in (("#1", "LAB", ["D1 position", "D2 clear width", "D2 position"]),
                              ("#2", "HALL", ["D1 position", "D2 clear width"] + self.OUTLINES)):
            with self.subTest(name):
                fail = finding("egress", name, "lane")
                r = self.gated(findings=[fail])
                self.assertEqual(self.behind(r, "egress"), sorted([name + " position"] + want))
                self.assertEqual((r.failures, r.measure[0].results[0].items), ([fail], (name,)))

    def test_a_fixed_item_of_the_passage_rests_on_the_passage_line(self):
        shelf = lanes.mounted(15, 14, 0, position_basis="estimated")
        r = self.gated(findings=[finding("egress", "M1", "lane")], fixed=[shelf])
        self.assertEqual(self.behind(r, "egress"), ["D1 position", "D2 clear width", "M1 position"] + self.OUTLINES)

    def test_a_waiting_body_is_held_as_waiting(self):
        wait = finding("egress", "#2", "lane", "wait")
        r = self.gated(findings=[wait])
        self.assertEqual((r.failures, r.waiting), ([], [wait]))


class Heights(Behind):
    def test_the_head_height_is_listed_in_place_of_the_ceiling(self):
        rooms = [dict(lanes.room(n), height_basis="estimated", head_height_ft="9", head_basis="estimated",
                      head_source="tape") for n in lanes.ROOMS]
        r = self.gated(sprinkler=[finding("sprinkler", "#1", "NORTH N")], rooms=rooms)
        self.assertEqual([(m.what, m.value) for m in r.measure], [("NORTH head height", "9 ft")])

    def test_a_ceiling_of_a_split_room_keeps_the_rooms_name(self):
        rooms = [dict(lanes.room(n), height_basis="estimated") for n in lanes.ROOMS]
        r = self.gated(sprinkler=[finding("sprinkler", "#1", "NORTH N")], rooms=rooms)
        self.assertEqual([m.what for m in r.measure], ["NORTH ceiling height"])

    def test_a_fixed_items_height_is_given_to_its_top(self):
        duct = lanes.mounted(5, 5, 3, h=6, room_name="SOUTH", position_basis="estimated")
        r = self.gated(sprinkler=[finding("sprinkler", "M1", "SOUTH")], fixed=[duct])
        self.assertEqual([(m.what, m.value) for m in r.measure], [("M1 height", "9 ft to its top")])

    def test_a_clear_zone_depth_behind_an_encroachment(self):
        panel = lanes.mounted(5, 5, 0, room_name="SOUTH", clear_side="N", clear_depth_ft="3.5",
                              clear_basis="estimated", clear_source="guess")
        r = self.gated(conflicts=[finding("encroachment", "#5", "M1")], fixed=[panel])
        self.assertEqual(self.behind(r, "encroachment"), ["M1 clear zone depth"])

    def wash(self, z):
        return self.gated(conflicts=[finding("overlap", "#5", "E1")],
                          equipment=[item(5, "lathe", "SOUTH", 10, 4, estimated=("height",))],
                          fixed=[lanes.mounted(10, 4, z, h=4, room_name="SOUTH", id="E1", kind="eyewash")])

    def test_a_mounted_station_lists_the_heights_that_make_the_spans_meet(self):
        self.assertEqual([(m.what, m.value) for m in self.wash(3).measure], [("#5 height", "4 ft")])

    def test_a_station_on_the_floor_lists_no_height(self):
        self.assertEqual(self.wash(0).measure, [])

    def test_two_mounted_bodies_that_are_no_station_list_no_height(self):
        r = self.gated(conflicts=[finding("overlap", "#5", "M1")],
                       equipment=[item(5, "lathe", "SOUTH", 10, 4, estimated=("height",))],
                       fixed=[lanes.mounted(10, 4, 3, room_name="SOUTH")])
        self.assertEqual(r.measure, [])

    def test_a_mounted_station_gives_a_mounted_bodys_span(self):
        r = self.gated(conflicts=[finding("overlap", "#5", "E1")],
                       equipment=[item(5, "lathe", "SOUTH", 10, 4)],
                       fixed=[lanes.mounted(10, 4, 3, h=4, room_name="SOUTH", id="E1", kind="eyewash",
                                            position_basis="estimated")])
        self.assertEqual({m.what: m.value for m in r.measure}["E1 height"], "3 to 7 ft")

    def test_an_encroachment_on_a_mounted_station_lists_no_height(self):
        wash = lanes.mounted(10, 4, 3, room_name="SOUTH", id="E1", kind="eyewash", clear_side="N", clear_depth_ft="3.5",
                             clear_basis="spec", clear_source="maker")
        r = self.gated(conflicts=[finding("encroachment", "#5", "E1")],
                       equipment=[item(5, "lathe", "SOUTH", 10, 4, estimated=("height",))], fixed=[wash])
        self.assertEqual(r.measure, [])


class Lists(Behind):
    def test_conflicts_go_by_class(self):
        fail = finding("overlap", "#1", "#3")
        wait = finding("overlap", "#2", "#3", "wait")
        unsure = finding("overlap", "#29", "#3", "undetermined")
        r = self.gated(conflicts=[fail, wait, unsure])
        self.assertEqual((r.failures, r.waiting, r.undetermined, r.reported), ([fail], [wait], [unsure], []))

    def test_sprinkler_and_clearance_results_go_by_class(self):
        over = [finding("sprinkler", "#1", "SOUTH"), finding("sprinkler", "#2", "HALL", "wait")]
        tight = [finding("clearance", "#3", "SOUTH"), finding("clearance", "#2", "HALL", "wait")]
        r = self.gated(sprinkler=over, clearance=tight)
        self.assertEqual((r.failures, r.waiting), ([over[0], tight[0]], [over[1], tight[1]]))

    def test_a_door_path_that_fails(self):
        d = NS(cls="fail", number=1, verdict="no", measure=[("D9 b", None, "x", "y"), ("D9 a", 3.0, "x", "y"),
                                                            ("D9 c", 3.0, "x", "y")])
        r = self.gated(door_paths=[d])
        self.assertEqual(r.failures, [d])
        # an unmeasured value comes after the estimates, whatever its name
        self.assertEqual([(m.what, m.value == "TBD", m.results[0].cls, m.results[0].case) for m in r.measure],
                         [("D9 a", False, "fail", "no"), ("D9 c", False, "fail", "no"), ("D9 b", True, "fail", "no")])

    def ranked(self, *conflicts):
        r = self.gated(conflicts=[finding("overlap", a, "#5", cls) for a, cls in conflicts])
        return [(m.what, len(m.results)) for m in r.measure]

    def test_item_numbers_rank_in_order(self):
        self.assertEqual(self.ranked(("#29", "fail"), ("#3", "fail")), [("#3 position", 1), ("#29 position", 1)])

    def test_a_wait_ranks_above_an_undetermined_result(self):
        self.assertEqual(self.ranked(("#29", "wait"), ("#3", "undetermined")),
                         [("#29 position", 1), ("#3 position", 1)])

    def test_the_same_result_twice_counts_once(self):
        self.assertEqual(self.ranked(("#29", "wait"), ("#29", "wait"), ("#3", "fail")),
                         [("#3 position", 1), ("#29 position", 1)])

    def test_two_classes_are_two_results(self):
        self.assertEqual(self.ranked(("#29", "fail"), ("#29", "wait"), ("#3", "fail")),
                         [("#29 position", 2), ("#3 position", 1)])


class Order(Behind):
    """The rank: most distinct results, then the gravest, then an estimate before an unmeasured value, then the name."""

    def whats(self, report):
        return [m.what for m in report.measure]

    def path(self, number, cls, what, verdict="no", value=3.0):
        return NS(cls=cls, number=number, verdict=verdict, measure=[(what, value, "estimated", "sketch")])

    def test_a_failure_ranks_above_a_door_path_at_the_estimates(self):
        r = self.gated(door_paths=[self.path(1, "estimates", "D9 a"), self.path(2, "fail", "D9 b")])
        self.assertEqual(self.whats(r), ["D9 b", "D9 a"])

    def test_a_door_path_at_the_estimates_ranks_above_a_wait(self):
        r = self.gated(door_paths=[self.path(1, "estimates", "Z9 a")], conflicts=[finding("overlap", "#1", "#5", "wait")])
        self.assertEqual(self.whats(r), ["Z9 a", "#1 position"])

    def test_an_undetermined_result_ranks_above_a_report(self):
        r = self.gated(conflicts=[finding("overlap", "#29", "#5", "undetermined")],
                       findings=[finding("egress", "#1", "lane", "report")])
        got = self.whats(r)
        self.assertLess(got.index("#29 position"), got.index("#1 position"))

    def test_the_gravest_of_a_values_results_counts(self):
        # each position decides two results: #29 a failure and a report, #3 two waits
        r = self.gated(conflicts=[finding("overlap", "#29", "#5"), finding("overlap", "#3", "#5", "wait"),
                                  finding("overlap", "#3", "#1", "wait")],
                       findings=[finding("egress", "#29", "lane", "report")])
        got = self.whats(r)
        self.assertLess(got.index("#29 position"), got.index("#3 position"))

    def test_results_that_differ_in_the_check_alone_are_two(self):
        panel = lanes.mounted(5, 5, 0, room_name="SOUTH", clear_side="N", clear_depth_ft="3.5", clear_basis="spec",
                              clear_source="maker")
        r = self.gated(conflicts=[finding("overlap", "#29", "M1"), finding("encroachment", "#29", "M1"),
                                  finding("overlap", "#3", "M1")], fixed=[panel])
        self.assertEqual(self.whats(r), ["#29 position", "#3 position"])

    def test_results_that_differ_in_the_case_alone_are_two(self):
        r = self.gated(door_paths=[self.path(1, "fail", "D9 b", "one"), self.path(1, "fail", "D9 b", "two"),
                                   self.path(2, "fail", "D9 a")])
        self.assertEqual(self.whats(r), ["D9 b", "D9 a"])

    def test_a_door_path_that_passes_lists_nothing(self):
        self.assertEqual(self.gated(door_paths=[self.path(1, "pass", "D9 a")]).measure, [])

    def test_one_character_then_digits_sorts_first_by_the_digits_then_by_the_rest(self):
        # "D9 b" counts as number 9, so it follows item 5 and comes before "AA width"
        r = self.gated(door_paths=[self.path(1, "fail", "D9 b"), self.path(1, "fail", "#5 width"),
                                   self.path(1, "fail", "#5 depth"), self.path(1, "fail", "AA width")])
        self.assertEqual(self.whats(r), ["#5 depth", "#5 width", "D9 b", "AA width"])

    def test_a_clearance_result_is_about_the_item_alone(self):
        r = self.gated(clearance=[finding("clearance", "#1", "SOUTH")])
        self.assertEqual([x.items for m in r.measure for x in m.results], [("#1",)])

    def test_a_value_that_is_not_estimated_is_not_listed(self):
        r = self.report(equipment=[item(1, "press", "NORTH", 4, 26, install_w_ft="31", install_d_ft="5",
                                        install_basis="spec", install_source="maker")], moves=[])
        self.assertEqual((len(r.clearance), r.measure), (1, []))


if __name__ == "__main__":
    unittest.main()
