"""Every gate on each phase of a layout, and the ranked estimates (spec phase-reports), on the made-up rooms of
tests/lanes.py.
"""
import unittest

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


if __name__ == "__main__":
    unittest.main()
