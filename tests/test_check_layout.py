"""The placement and conflict gates (spec layout-gates), on made-up rooms."""
import unittest

from facility_pack import check_layout, layout

from tests import layouts

# Rows of the made-up register's tables.
LATHE, DRUM = 0, 1
BOARD = 0
BAY = 0

# BAY with a notch in its north wall, x 14 to 18, down to y = 12.
NOTCHED = "0 0; 31 0; 31 17; 18 17; 18 12; 14 12; 14 17; 0 17"


class Gate(unittest.TestCase):
    def folder(self, moves=(), construction=()):
        return layouts.folder(self, moves=list(moves), construction=list(construction))

    def load(self, d, **changed):
        reg = layouts.read_register(d)
        return reg, layouts.read(d, reg, **changed)

    def state(self, d, phase, **changed):
        reg, lay = self.load(d, **changed)
        return layout.state(reg, lay, phase), lay

    def placement(self, d, phase, **changed):
        return check_layout.placement(*self.state(d, phase, **changed))

    def conflicts(self, d, phase, **changed):
        return check_layout.conflicts(*self.state(d, phase, **changed))

    def pairs(self, d, phase, **changed):
        """{(kind, a, b): class} of the phase's conflicts."""
        return {(f.kind, f.a, f.b): f.cls for f in self.conflicts(d, phase, **changed)}

    def one(self, d, phase, a, b, **changed):
        found = [f for f in self.conflicts(d, phase, **changed) if (f.a, f.b) == (a, b)]
        self.assertEqual(len(found), 1, found)
        return found[0]


def move(x, y, **cells):
    return layouts.move(x_ft=str(x), y_ft=str(y), **cells)


class Placement(Gate):
    def test_items_inside_their_rooms_are_not_reported(self):
        d = self.folder([move(38, 13)], [layouts.built()])
        self.assertEqual(self.placement(d, 1), [])

    def test_a_moved_item_past_a_wall(self):
        d = self.folder([move(43, 13)])
        self.assertEqual(self.placement(d, 1), [
            {"case": "past_wall", "key": "#1", "name": "#1 lathe", "room": "STORE", "past_ft": 2.0}])

    def test_a_moved_item_across_a_notch(self):
        d = self.folder([move(16, 13, to_room="BAY")])
        layouts.table(d, "rooms.csv", {BAY: {"outline": NOTCHED}})
        (found,) = self.placement(d, 1)
        self.assertEqual((found["key"], found["room"]), ("#1", "BAY"))
        self.assertGreater(found["past_ft"], 0)

    def test_a_built_item_across_a_notch(self):
        d = self.folder(construction=[layouts.built(room="BAY", x_ft="16", y_ft="13", w_ft="6", d_ft="3")])
        layouts.table(d, "rooms.csv", {BAY: {"outline": NOTCHED}})
        (found,) = self.placement(d, 1)
        self.assertEqual((found["key"], found["name"], found["room"]), ("K-2", "K-2 new bench", "BAY"))

    def test_a_moved_item_across_the_notch_of_a_half(self):
        d = self.folder([move(16, 11, to_room="BAY N", phase="2")], [layouts.partition(y1="8", y2="8")])
        layouts.table(d, "rooms.csv", {BAY: {"outline": NOTCHED}})
        (found,) = self.placement(d, 2)
        self.assertEqual((found["key"], found["room"]), ("#1", "BAY N"))

    def test_a_built_item_outside_its_half(self):
        d = self.folder(construction=[layouts.partition(),
                                      layouts.built(room="BAY S", phase="2", x_ft="5", y_ft="11.8")])
        (found,) = self.placement(d, 2)
        self.assertEqual((found["key"], found["room"]), ("K-2", "BAY S"))
        self.assertAlmostEqual(found["past_ft"], 0.55)

    def test_an_item_the_layout_does_not_place_is_not_this_gate(self):
        d = self.folder()
        layouts.table(d, "equipment.csv", {LATHE: {"x_ft": "1"}})
        self.assertEqual(self.placement(d, 1), [])

    def test_a_move_places_its_item_only_from_its_phase(self):
        d = self.folder([move(43, 13, phase="2")])
        layouts.table(d, "equipment.csv", {LATHE: {"x_ft": "1"}})
        self.assertEqual(self.placement(d, 1), [])
        self.assertEqual([f["key"] for f in self.placement(d, 2)], ["#1"])

    def test_an_item_that_has_left_is_not_placed(self):
        d = self.folder([move(43, 13), layouts.gone("1", "2")])
        self.assertEqual(self.placement(d, 2), [])

    def test_placed_names_the_moved_and_built(self):
        d = self.folder([move(38, 13), move(37, 3, number="2", phase="2")], [layouts.built()])
        state, lay = self.state(d, 1)
        self.assertEqual(check_layout.placed(state, lay), {"#1", "K-2"})

    def test_a_move_stays_placed_in_later_phases(self):
        d = self.folder([move(43, 13)])
        self.assertEqual([f["key"] for f in self.placement(d, 2)], ["#1"])
        self.assertEqual(self.pairs(self.folder([move(37, 8)]), 2, undecided={}), {("overlap", "#1", "#2"): "fail"})

    def test_a_turned_item_past_a_wall(self):
        found = self.placement(self.folder([move(38, 15, rot_deg="90")]), 1)
        self.assertEqual([f["key"] for f in found], ["#1"])
        self.assertAlmostEqual(found[0]["past_ft"], 1.0)

    def test_a_small_reach_past_a_wall_is_reported(self):
        found = self.placement(self.folder([move(41.05, 13)]), 1)
        self.assertEqual([f["key"] for f in found], ["#1"])
        self.assertAlmostEqual(found[0]["past_ft"], 0.05)


class Conflicts(Gate):
    def test_a_moved_item_on_another_fails(self):
        f = self.one(self.folder([move(37, 8)]), 1, "#1", "#2", undecided={})
        self.assertEqual((f.cls, f.kind, f.amount_ft, f.question, f.case, f.facts),
                         ("fail", "overlap", 2.0, "", "overlap", {"overlap_ft": 2.0}))

    def test_an_undecided_item_makes_it_wait_with_the_question(self):
        f = self.one(self.folder([move(37, 8)]), 1, "#1", "#2")
        self.assertEqual((f.cls, f.question), ("wait", "keep the drum?"))

    def test_a_built_item_on_an_item_fails(self):
        d = self.folder(construction=[layouts.built(x_ft="37", y_ft="8")])
        self.assertEqual(self.pairs(d, 1, undecided={}), {("overlap", "#2", "K-2"): "fail"})

    def test_items_that_never_move_are_reported(self):
        d = self.folder()
        layouts.table(d, "equipment.csv", {DRUM: {"room": "BAY", "x_ft": "8", "y_ft": "7"}})
        self.assertEqual(self.pairs(d, 1, undecided={}), {("overlap", "#1", "#2"): "report"})

    def test_a_move_counts_only_from_its_phase(self):
        d = self.folder([move(8, 8, to_room="BAY", phase="2")])
        layouts.table(d, "equipment.csv", {DRUM: {"room": "BAY", "x_ft": "8", "y_ft": "7"}})
        self.assertEqual(self.pairs(d, 1, undecided={}), {("overlap", "#1", "#2"): "report"})
        self.assertEqual(self.pairs(d, 2, undecided={}), {("overlap", "#1", "#2"): "fail"})

    def test_a_mounted_built_item_overlaps_only_within_its_heights(self):
        def overlaps(d):
            return {k: v for k, v in self.pairs(d, 1).items() if k[0] == "overlap"}

        at = {"room": "BAY", "x_ft": "8", "y_ft": "7", "h_ft": "1"}
        low = self.folder(construction=[layouts.built(z_ft="4", **at)])
        self.assertEqual(overlaps(low), {("overlap", "#1", "K-2"): "fail"})
        for z in ("5", "6"):
            above = self.folder(construction=[layouts.built(z_ft=z, **at)])
            self.assertEqual(overlaps(above), {}, z)

    def test_an_existing_mounted_item_is_left_out(self):
        d = self.folder([move(29, 15.5, to_room="BAY")])
        self.assertNotIn(("overlap", "#1", "H1"), self.pairs(d, 1))

    def test_a_built_item_clear_of_everything_adds_nothing(self):
        self.assertEqual(self.conflicts(self.folder(construction=[layouts.built()]), 1), [])

    def test_a_moved_item_on_a_flush_floor_drain_is_not_listed(self):
        d = self.folder([move(38, 13)])
        layouts.table(d, "fixed.csv",
                      add=[layouts.fixed(id="F1", kind="floor drain", x_ft="38", y_ft="13", h_ft="0.05")])
        self.assertEqual(self.conflicts(d, 1), [])

    def test_two_existing_floor_items_are_not_listed(self):
        d = self.folder()
        layouts.table(d, "fixed.csv", add=[layouts.fixed(id=i, kind="sink", room="BAY", x_ft="20", y_ft="3")
                                               for i in ("S1", "S2")])
        self.assertEqual(self.conflicts(d, 1), [])

    def test_a_moved_item_on_an_existing_floor_item_fails(self):
        d = self.folder([move(38, 13)])
        layouts.table(d, "fixed.csv", add=[layouts.fixed(id="S1", kind="sink", x_ft="38", y_ft="13")])
        self.assertEqual(self.pairs(d, 1), {("overlap", "#1", "S1"): "fail"})

    def test_a_built_item_on_an_existing_floor_item_fails(self):
        d = self.folder(construction=[layouts.built(room="BAY", x_ft="27", y_ft="3")])
        layouts.table(d, "fixed.csv", add=[layouts.fixed(id="S1", kind="sink", room="BAY", x_ft="27", y_ft="3")])
        self.assertEqual(self.pairs(d, 1), {("overlap", "S1", "K-2"): "fail"})

    def test_an_existing_mounted_item_is_left_out_against_a_built_item(self):
        d = self.folder(construction=[layouts.built(room="BAY", x_ft="29", y_ft="16.25")])
        self.assertNotIn(("overlap", "H1", "K-2"), self.pairs(d, 1))

    def test_two_undecided_items_carry_both_questions(self):
        f = self.one(self.folder([move(37, 8)]), 1, "#1", "#2",
                     undecided={1: "keep the lathe?", 2: "keep the drum?"})
        self.assertEqual((f.cls, f.question), ("wait", "keep the lathe?; keep the drum?"))

    def test_a_small_overlap_keeps_its_amount(self):
        f = self.one(self.folder([move(40.96, 8)]), 1, "#1", "#2")
        self.assertEqual(f.amount_ft, 0.04)

    def test_an_item_just_taller_than_the_floor_standing_limit_is_a_body(self):
        d = self.folder([move(38, 13)])
        layouts.table(d, "fixed.csv", add=[layouts.fixed(id="S1", kind="plinth", x_ft="38", y_ft="13", h_ft="0.15")])
        self.assertEqual(self.pairs(d, 1), {("overlap", "#1", "S1"): "fail"})


class Stations(Gate):
    def station(self, moves=(), construction=(), rows=(), **cells):
        d = self.folder(moves, construction)
        layouts.table(d, "fixed.csv", add=[layouts.fixed(**cells)] + list(rows))
        return d

    def test_an_undecided_item_waits_until_the_last_phase_and_then_fails(self):
        d = self.station()
        before = self.one(d, 2, "#2", "E1")
        self.assertEqual((before.cls, before.question, before.case), ("wait", "keep the drum?", "overlap"))
        last = self.one(d, 3, "#2", "E1")
        self.assertEqual((last.cls, last.question, last.case), ("fail", "", "station_overlap"))

    def test_an_item_that_never_moves_is_reported_until_the_last_phase(self):
        d = self.station()
        self.assertEqual(self.one(d, 0, "#2", "E1", undecided={}).cls, "report")
        self.assertEqual(self.one(d, 3, "#2", "E1", undecided={}).cls, "fail")

    def test_a_shower_is_a_station_by_its_label(self):
        d = self.station(kind="fixture", label="shower head")
        self.assertEqual(self.one(d, 3, "#2", "E1").case, "station_overlap")

    def test_the_last_phase_is_the_last_one_given(self):
        d = self.station()
        self.assertEqual(self.one(d, 1, "#2", "E1", phases=(0, 1), undecided={}).cls, "fail")

    def test_a_mounted_building_item_counts_against_a_station(self):
        d = self.station(x_ft="29", y_ft="16.25", room="BAY", z_ft="3", h_ft="1")
        self.assertEqual(self.pairs(d, 0), {("overlap", "H1", "E1"): "report"})
        self.assertEqual(self.pairs(d, 3), {("overlap", "H1", "E1"): "fail"})

    def test_a_flush_floor_drain_does_not_count(self):
        d = self.station(x_ft="20", y_ft="3", room="BAY",
                         rows=[layouts.fixed(id="F1", kind="floor drain", room="BAY", x_ft="20", y_ft="3",
                                             h_ft="0.05")])
        self.assertEqual(self.conflicts(d, 3), [])

    def test_a_thin_mounted_fixture_counts_against_a_station(self):
        d = self.station(x_ft="20", y_ft="3", room="BAY",
                         rows=[layouts.fixed(id="P1", kind="pipe", room="BAY", x_ft="20", y_ft="3", h_ft="0.05",
                                             z_ft="2")])
        self.assertEqual(self.pairs(d, 3), {("overlap", "E1", "P1"): "fail"})

    def test_a_station_no_taller_than_a_drain_is_still_a_station(self):
        d = self.station(h_ft="0.05")
        self.assertEqual(self.one(d, 3, "#2", "E1").cls, "fail")

    def test_a_station_named_with_capitals(self):
        for cells in ({"kind": "Eyewash"}, {"kind": "fixture", "label": "SHOWER"}):
            d = self.station(**cells)
            self.assertEqual(self.one(d, 3, "#2", "E1").case, "station_overlap", cells)

    def test_a_mounted_item_wholly_above_a_station_does_not_overlap_it(self):
        d = self.folder()
        layouts.table(d, "fixed.csv", add=[layouts.fixed(id="P1", kind="pipe", h_ft="1", z_ft="5"),
                                           layouts.fixed()])
        self.assertNotIn(("overlap", "P1", "E1"), self.pairs(d, 3))

    def test_the_last_phase_fails_only_overlaps_with_a_station(self):
        f = self.one(self.folder([move(37, 8)]), 3, "#1", "#2")
        self.assertEqual((f.cls, f.case, f.question), ("wait", "overlap", "keep the drum?"))

    def test_a_station_apart_in_height_is_not_overlapped(self):
        self.assertEqual(self.conflicts(self.station(z_ft="5", h_ft="1"), 3), [])


class ClearZones(Gate):
    # The board's zone is x 17.5 to 22.5, y 11.25 to 15.75. With a stated width of 7 ft it is x 16.5 to 23.5.
    def strip(self, moves=(), at=True, figure=None):
        d = self.folder(moves)
        layouts.table(d, "fixed.csv", {BOARD: {"clear_width_ft": "7"}})
        if at:
            layouts.table(d, "equipment.csv", {DRUM: {"room": "BAY", "x_ft": "16.3", "y_ft": "13"}})
        if figure:
            layouts.table(d, "ehs.csv", {1: {"value_ft": figure, "source": "Safety Office letter 2030-01-15"}})
        return d

    def test_a_moved_item_in_a_zone_fails(self):
        f = self.one(self.folder([move(20, 13, to_room="BAY")]), 1, "#1", "B1")
        self.assertEqual((f.cls, f.kind, f.case, f.amount_ft, f.facts),
                         ("fail", "encroachment", "zone", 3.0, {"overlap_ft": 3.0, "partition": False}))

    def test_an_undecided_item_that_only_the_stated_width_reaches_is_undetermined(self):
        f = self.one(self.strip(), 1, "#2", "B1")
        self.assertEqual((f.cls, f.case, f.question), ("undetermined", "zone_strip", ""))
        self.assertAlmostEqual(f.amount_ft, 0.8)

    def test_an_item_that_never_moves_in_the_strip_is_undetermined(self):
        self.assertEqual(self.one(self.strip(), 1, "#2", "B1", undecided={}).cls, "undetermined")

    def test_a_placed_item_in_the_strip_is_undetermined(self):
        d = self.strip([move(14, 13, to_room="BAY")], at=False)
        self.assertEqual(self.one(d, 1, "#1", "B1").cls, "undetermined")

    def test_the_authoritys_width_decides_it(self):
        f = self.one(self.strip(figure="7"), 1, "#2", "B1")
        self.assertEqual((f.cls, f.case), ("wait", "zone"))
        self.assertEqual(self.conflicts(self.strip(figure="5"), 1), [])

    def test_a_built_item_in_a_zone_fails(self):
        d = self.folder(construction=[layouts.built(room="BAY", x_ft="20", y_ft="13")])
        self.assertEqual(self.pairs(d, 1), {("encroachment", "K-2", "B1"): "fail"})

    def test_a_built_panel_is_not_in_its_own_zone(self):
        d = self.folder(construction=[layouts.built_panel()])
        self.assertEqual(self.conflicts(d, 1), [])

    def test_a_partition_through_a_zone_fails(self):
        f = self.one(self.folder(construction=[layouts.partition()]), 2, "K-1", "B1")
        self.assertEqual((f.cls, f.kind, f.facts["partition"]), ("fail", "encroachment", True))

    def test_an_item_in_a_built_panels_zone_fails(self):
        d = self.folder(construction=[layouts.built_panel()])
        layouts.table(d, "equipment.csv", {DRUM: {"x_ft": "37", "y_ft": "3"}})
        self.assertEqual(self.pairs(d, 1, undecided={}), {("encroachment", "#2", "K-4"): "fail"})

    def test_a_mounted_built_item_in_a_zone_fails(self):
        d = self.folder(construction=[layouts.built(room="BAY", x_ft="20", y_ft="13", z_ft="3", h_ft="1")])
        self.assertEqual(self.pairs(d, 1), {("encroachment", "K-2", "B1"): "fail"})

    def test_an_existing_fixed_item_in_a_zone_is_not_listed(self):
        d = self.folder()
        layouts.table(d, "fixed.csv", add=[layouts.fixed(id="S1", kind="sink", room="BAY", x_ft="20", y_ft="13")])
        self.assertEqual(self.conflicts(d, 1), [])

    def test_a_partition_that_only_the_stated_width_reaches_is_undetermined(self):
        d = self.folder(construction=[layouts.partition(x2="17")])
        layouts.table(d, "fixed.csv", {BOARD: {"clear_width_ft": "7"}})
        f = self.one(d, 2, "K-1", "B1")
        self.assertEqual((f.cls, f.case), ("undetermined", "zone_strip"))

    def test_the_depth_into_a_zone_is_measured_to_the_confirmed_width(self):
        d = self.strip(at=False)
        layouts.table(d, "equipment.csv", {DRUM: {"room": "BAY", "x_ft": "18", "y_ft": "13"}})
        self.assertAlmostEqual(self.one(d, 1, "#2", "B1").amount_ft, 1.5)

    def test_an_item_that_never_moves_in_a_built_items_zone_fails(self):
        d = self.folder(construction=[layouts.built(x_ft="40", y_ft="8")])
        self.assertEqual(self.pairs(d, 1, undecided={}), {("encroachment", "#2", "K-2"): "fail"})

    def test_a_small_reach_into_a_zone_is_reported(self):
        # The board's zone starts at x = 17.5; the 2 ft drum at x = 16.54 reaches 0.04 ft into it.
        f = self.one(self.folder([move(16.54, 13, number="2", to_room="BAY")]), 1, "#2", "B1")
        self.assertEqual((f.kind, f.cls, f.amount_ft), ("encroachment", "wait", 0.04))


class Partitions(Gate):
    def test_a_partition_that_cuts_openings(self):
        found = self.conflicts(self.folder(construction=[layouts.partition(y1="8", y2="8")]), 2)
        cut = [f for f in found if f.kind == "opening"]
        self.assertEqual([(f.a, f.b, f.cls, f.amount_ft, f.case, f.facts) for f in cut], [
            ("D1", "K-1", "fail", 0.0, "opening_cut", {"opening_kind": "door", "room": "BAY N"}),
            ("D2", "K-1", "fail", 0.0, "opening_cut", {"opening_kind": "double door", "room": "BAY N"})])

    def test_an_item_and_a_fixed_item_that_reach_into_the_wall(self):
        d = self.folder(construction=[layouts.partition(y1="7", y2="7")])
        layouts.table(d, "fixed.csv", add=[layouts.fixed(id="S1", kind="sink", room="BAY", x_ft="25", y_ft="7")])
        found = {f.a: f for f in self.conflicts(d, 2) if f.kind == "partition"}
        self.assertEqual(sorted(found), ["#1", "S1"])
        self.assertEqual((found["#1"].b, found["#1"].cls, found["#1"].case), ("K-1", "fail", "partition"))
        self.assertAlmostEqual(found["#1"].amount_ft, 0.4)

    def test_a_partition_drawn_from_east_to_west(self):
        d = self.folder(construction=[layouts.partition(x1="31", x2="0")])
        self.assertEqual(self.pairs(d, 2).get(("encroachment", "K-1", "B1")), "fail")

    def test_a_second_partition_is_held_to_the_zones(self):
        other = layouts.partition(id="K-5", room="STORE", x1="31", x2="44", y1="3", y2="3")
        d = self.folder(construction=[other, layouts.partition()])
        self.assertEqual(self.pairs(d, 2).get(("encroachment", "K-1", "B1")), "fail")

    def test_each_partition_conflict_is_measured_on_its_own_wall(self):
        other = layouts.partition(id="K-5", room="STORE", x1="31", x2="44", y1="3", y2="3")
        d = self.folder(construction=[other, layouts.partition(y1="7", y2="7")])
        self.assertAlmostEqual(self.one(d, 2, "#1", "K-1").amount_ft, 0.4)

    def test_an_undecided_item_in_the_wall_waits(self):
        d = self.folder(construction=[layouts.partition()])
        layouts.table(d, "equipment.csv", {DRUM: {"room": "BAY", "x_ft": "5", "y_ft": "12"}})
        f = self.one(d, 2, "#2", "K-1")
        self.assertEqual((f.kind, f.cls, f.question), ("partition", "wait", "keep the drum?"))
