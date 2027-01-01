"""The values of a site that decide a result, their ranking, their distances from walls and the selection of what to
measure first (spec measure-list), on made-up rooms.
"""
import os
import unittest
from types import SimpleNamespace as NS

from facility_pack import check_fit, check_layout, layout, measure_list, register

from tests import lanes
from tests import layouts
from tests import rooms as made_up

TODAY = measure_list.TODAY


def item(number, name, room, x, y, h=4, estimated=(), **cells):
    """lanes.item with the height `h` and an estimated basis for each dimension named in `estimated`."""
    row = dict(lanes.item(number, name, room, x, y), h_ft=str(h), **cells)
    row.update({"%s_basis" % d: "estimated" for d in estimated})
    return row


def result(check="overlap", items=("#1", "#2"), phase=1, cls="report"):
    return check_layout.Result(check, items, phase, cls)


def seen(found, key, what):
    """The (check, items, phase, class) of each result behind a collected value."""
    return [(r.check, r.items, r.phase, r.cls) for r in found[(key, what)].results]


class Lanes(unittest.TestCase):
    def collect(self, **files):
        d = lanes.folder(self, **files)
        reg = lanes.read_register(d)
        lay = lanes.read(d, reg)
        return measure_list.collect(reg, lay), check_layout.phases(reg, lay)


class Today(Lanes):
    def test_an_item_past_its_wall_lists_its_estimates_and_the_outline(self):
        rooms = [dict(lanes.room(n), outline_basis="estimated") for n in lanes.ROOMS]
        found, _ = self.collect(rooms=rooms, equipment=[item(1, "press", "NORTH", 29.9, 26,
                                                             estimated=("footprint", "position"))])
        for key, what in (("#1", "footprint"), ("#1", "position"), ("NORTH", "outline")):
            r = found[(key, what)].results[0]
            self.assertEqual((r.check, r.items, r.phase, r.cls), ("placement", ("#1",), TODAY, "fail"))
            self.assertAlmostEqual(r.amount, 0.9)
            self.assertFalse(found[(key, what)].blank)

    def test_an_item_past_a_measured_wall_does_not_list_the_outline(self):
        found, _ = self.collect(equipment=[item(1, "press", "NORTH", 29.9, 26, estimated=("position",))])
        self.assertIn(("#1", "position"), found)
        self.assertNotIn(("NORTH", "outline"), found)

    def test_an_overlap_lists_both_bodies(self):
        found, _ = self.collect(equipment=[item(1, "press", "NORTH", 4, 26, estimated=("position",)),
                                           item(3, "saw", "NORTH", 5, 26, estimated=("footprint",))])
        for key, what in (("#1", "position"), ("#3", "footprint")):
            self.assertEqual(seen(found, key, what), [("overlap", ("#1", "#3"), TODAY, "report")])
            self.assertEqual(found[(key, what)].results[0].amount, 1.0)
        self.assertNotIn(("#1", "footprint"), found)


    def test_a_small_way_past_a_wall_fails(self):
        found, _ = self.collect(equipment=[item(1, "press", "NORTH", 29.2, 26, estimated=("position",))])
        self.assertEqual(found[("#1", "position")].results[0].check, "placement")

    def test_a_fixed_item_is_not_judged_for_placement(self):
        found, _ = self.collect(equipment=[item(1, "press", "HALL", 29, 16)],
                                fixed=[lanes.mounted(30, 16, 0, position_basis="estimated")])
        self.assertNotIn("placement", [r.check for r in found[("M1", "position")].results if r.phase == TODAY])

    def test_a_value_from_a_document_is_not_to_be_measured(self):
        spec = {"footprint_basis": "spec", "position_basis": "spec"}
        found, _ = self.collect(equipment=[item(1, "press", "NORTH", 4, 26, **spec), item(3, "saw", "NORTH", 5, 26)])
        self.assertEqual([k for k in found if k[0] == "#1"], [])
        rooms = [dict(lanes.room(n), outline_basis="spec") for n in lanes.ROOMS]
        found, _ = self.collect(rooms=rooms, equipment=[item(1, "press", "NORTH", 29.9, 26,
                                                             estimated=("position",))])
        self.assertIn(("#1", "position"), found)
        self.assertNotIn(("NORTH", "outline"), found)


class Zones(unittest.TestCase):
    def collect(self, x, fixed=None):
        """The made-up lathe, its position estimated, at x in front of the breaker board."""
        d = layouts.folder(self, moves=[], construction=[])
        layouts.table(d, "equipment.csv", {0: {"x_ft": str(x), "y_ft": "14", "position_basis": "estimated"}})
        layouts.table(d, "fixed.csv", {0: dict({"clear_basis": "estimated"}, **(fixed or {}))})
        reg = layouts.read_register(d)
        return measure_list.collect(reg, layouts.read(d, reg))

    def test_an_encroachment_lists_the_item_and_the_depth_of_the_zone(self):
        found = self.collect(20)
        for key, what in (("#1", "position"), ("B1", "clear zone depth")):
            r = next(r for r in found[(key, what)].results if r.phase == TODAY)
            self.assertEqual((r.check, r.items, r.cls), ("encroachment", ("#1", "B1"), "report"))

    def test_what_meets_only_the_stated_width_is_undetermined(self):
        found = self.collect(14, fixed={"clear_width_ft": "9"})       # wider than the board's 5 ft face
        for key, what in (("#1", "position"), ("B1", "clear zone depth")):
            r = next(r for r in found[(key, what)].results if r.phase == TODAY)
            self.assertEqual((r.check, r.items, r.cls), ("encroachment", ("#1", "B1"), "undetermined"))

    def test_an_encroachment_carries_its_inches_and_lists_the_panels_place(self):
        found = self.collect(20, fixed={"position_basis": "estimated"})
        today = [r for r in found[("B1", "position")].results if r.phase == TODAY]
        self.assertEqual([(r.check, r.items) for r in today], [("encroachment", ("#1", "B1"))])
        self.assertGreater(today[0].amount, 0)

    def test_a_panels_working_space_width_is_not_given(self):
        found = self.collect(20, fixed={"clear_width_basis": "estimated"})
        self.assertEqual(sorted(what for key, what in found if key == "B1"), ["clear zone depth"])

    def test_a_depth_that_is_not_an_estimate_is_not_listed(self):
        found = self.collect(20, fixed={"clear_basis": "spec"})
        self.assertNotIn(("B1", "clear zone depth"), found)
        found = self.collect(20, fixed={"clear_basis": "measured"})
        self.assertIn(("#1", "position"), found)
        self.assertNotIn(("B1", "clear zone depth"), found)


class TodayById(Lanes):
    """Today's values are looked up by id: a fixed item's row replaces an equipment's of the same id."""
    ROOMS = [dict(lanes.room(n), outline_basis="estimated") for n in lanes.ROOMS]
    PRESS = item(1, "press", "NORTH", 40, 26, estimated=("position",))

    def both(self, **files):
        """What the fit check fails, and what collect() gives."""
        d = lanes.folder(self, rooms=self.ROOMS, **files)
        reg = lanes.read_register(d)
        failed = [(f["number"], f["name"]) for f in check_fit.check(reg)[0]]
        return failed, measure_list.collect(reg, lanes.read(d, reg))

    def test_a_fixed_item_with_an_items_number_hides_its_failure(self):
        failed, found = self.both(equipment=[self.PRESS],
                                  fixed=[lanes.mounted(10, 25, 9, h="0.5", id="#1", room_name="NORTH")])
        self.assertEqual(failed, [(1, "press")])
        self.assertNotIn(("#1", "position"), found)
        self.assertNotIn(("NORTH", "outline"), found)

    def test_a_later_row_of_the_same_number_replaces_the_earlier_one(self):
        failed, found = self.both(equipment=[self.PRESS, item(1, "saw", "NORTH", 10, 25)])
        self.assertEqual(failed, [(1, "press")])
        self.assertNotIn(("#1", "position"), found)
        self.assertNotIn(("NORTH", "outline"), found)

    def test_a_fixed_id_with_the_number_sign_is_judged_though_the_fit_check_fails_nothing(self):
        cabinet = lanes.mounted(40, 25, 9, h="0.5", id="#cabinet", room_name="NORTH", position_basis="estimated")
        failed, found = self.both(equipment=[], fixed=[cabinet])
        self.assertEqual(failed, [])
        for key, what in (("#cabinet", "position"), ("NORTH", "outline")):
            self.assertEqual(seen(found, key, what), [("placement", ("#cabinet",), TODAY, "fail")])


class Places(Lanes):
    SAW = item(3, "saw", "NORTH", 10, 26, estimated=("position",))

    def test_the_place_a_move_gives_is_not_to_be_measured(self):
        found, reports = self.collect(equipment=[item(1, "press", "NORTH", 4, 26), self.SAW],
                                      moves=[lanes.move(1, "NORTH", 10, 26)])
        self.assertIn("#1 position", [m.what for m in reports[1].measure])
        self.assertNotIn(("#1", "position"), found)
        self.assertIn(("#3", "position"), found)

    def test_the_place_before_a_move_is_measured(self):
        found, _ = self.collect(equipment=[item(1, "press", "NORTH", 10, 26, estimated=("position",)),
                                           item(3, "saw", "NORTH", 10, 26)],
                                moves=[lanes.move(1, "NORTH", 20, 26, phase="2")])
        self.assertEqual([x[2] for x in seen(found, "#1", "position")], [TODAY])

    def test_the_place_of_a_built_item_is_not_collected(self):
        bench = layouts.built(room="SOUTH", x_ft="4", y_ft="4", clear_side="", clear_depth_ft="", clear_basis="",
                              clear_source="")
        found, reports = self.collect(construction=[bench])
        self.assertIn("K-2 position", [m.what for m in reports[1].measure])
        self.assertNotIn(("K-2", "position"), found)


    def test_a_place_before_a_later_move_counts_in_the_phases_before_it(self):
        found, _ = self.collect(equipment=[item(1, "press", "HALL", 10, 16, estimated=("position",))],
                                moves=[lanes.move(1, "SOUTH", 10, 4, phase="2")])
        value = found[("#1", "position")]
        self.assertEqual(({r.phase for r in value.results}, value.blank), ({0, 1}, False))

    def test_an_estimated_doors_place_carries_every_result(self):
        found, reports = self.collect(openings=lanes.doors(lanes.first_door(basis="estimated")),
                                      equipment=[item(1, "press", "HALL", 29, 15), item(3, "saw", "HALL", 29, 17)])
        listed = [len(m.results) for r in reports for m in r.measure if m.what == "D1 position"]
        self.assertGreater(max(listed), 1)
        self.assertEqual(len(found[("D1", "position")].results), sum(listed))


class Heads(Lanes):
    PRESS = item(1, "press", "NORTH", 4, 26, h=9)

    def test_a_blank_head_height_is_collected_as_unmeasured(self):
        found, _ = self.collect(equipment=[self.PRESS])
        value = found[("NORTH", "head height")]
        self.assertTrue(value.blank)
        self.assertEqual([(r.check, r.items, r.phase) for r in value.results],
                         [("sprinkler", ("#1",), n) for n in layouts.PHASES])

    def test_the_half_of_a_split_room_gives_the_rooms_heads(self):
        found, reports = self.collect(equipment=[self.PRESS], construction=[lanes.partition("NORTH", 23, 0, 30)])
        self.assertNotEqual(reports[1].sprinkler[0].b, "NORTH")
        self.assertEqual({key for key, what in found if what == "head height"}, {"NORTH"})
        self.assertEqual([r.phase for r in found[("NORTH", "head height")].results], list(layouts.PHASES))

    def test_a_half_is_its_own_rooms_not_a_prefix_rooms(self):
        for names in (("LAB", "LAB2"), ("LAB2", "LAB")):
            reg = NS(rooms=[NS(room=n) for n in names])
            self.assertEqual(measure_list._base_room(reg, "LAB2 north").room, "LAB2")

    def test_a_room_id_with_a_space_is_split_only_in_what_the_reports_list(self):
        d = lanes.folder(self, rooms=[dict(lanes.room(n), height_basis="estimated") for n in lanes.ROOMS],
                         equipment=[self.PRESS])
        for name in ("rooms.csv", "openings.csv", "equipment.csv"):
            path = os.path.join(d, name)
            with open(path, encoding="utf-8") as f:
                text = f.read()
            with open(path, "w", encoding="utf-8") as f:
                f.write(text.replace("NORTH", "COLD ROOM"))
        names = tuple("COLD ROOM" if n == "NORTH" else n for n in lanes.ROOMS)
        reg = register.read_register(d, names, made_up.PANEL, layouts.needs_zone, made_up.AUTHORITY,
                                     made_up.HEAD_RULE)
        rules = layout.GateRules(**dict(lanes.RULES, passage_walls=("COLD ROOM", "SOUTH")))
        found = measure_list.collect(reg, lanes.read(d, reg, rules))
        self.assertIn(("COLD", "ROOM ceiling height"), found)
        self.assertIn(("COLD ROOM", "head height"), found)

    def test_a_given_head_height_is_not_unmeasured(self):
        rooms = [dict(lanes.room(n), head_height_ft="10", head_basis="measured", head_source="tape")
                 for n in lanes.ROOMS]
        found, reports = self.collect(rooms=rooms, equipment=[self.PRESS])
        self.assertTrue(reports[0].sprinkler)
        self.assertNotIn(("NORTH", "head height"), found)


class Corridor(unittest.TestCase):
    def test_the_corridor_width_is_collected_under_its_own_key(self):
        d = layouts.folder(self, moves=[layouts.move()], construction=[])
        layouts.table(d, "openings.csv", {0: dict(layouts.high(), clear_width_ft="2.5"), 1: layouts.high()},
                      [layouts.door()])
        layouts.table(d, "corridor.csv", {0: {"value_ft": "", "basis": "", "source": ""}})
        reg = layouts.read_register(d)
        found = measure_list.collect(reg, layouts.read(d, reg))
        value = found[("corridor", "clear width")]
        self.assertTrue(value.blank)
        self.assertEqual([(r.check, r.items, r.phase) for r in value.results], [("door path", ("#1",), 1)])


class Rank(unittest.TestCase):
    def order(self, **values):
        """The names, first to measure first, of {name: (results, blank)}."""
        named = {name.replace("_", " "): v for name, v in values.items()}
        return sorted(named, key=lambda n: measure_list.rank_key(n, *named[n]))

    def test_a_value_with_more_results_comes_first(self):
        self.assertEqual(self.order(a=([result(phase=1)], False), b=([result(phase=1), result(phase=2)], False)),
                         ["b", "a"])

    def test_the_same_check_item_and_phase_counts_once(self):
        twice = [result(cls="report"), result(cls="fail")]
        self.assertEqual(measure_list.rank_key("a", twice, False)[0], -1)

    def test_two_checks_or_two_items_count_twice(self):
        for two in ([result("overlap"), result("egress")], [result(items=("#1",)), result(items=("#2",))]):
            self.assertEqual(measure_list.rank_key("a", two, False)[0], -2)

    def test_the_gravest_of_mixed_results_ranks(self):
        mixed = [result(phase=1, cls="fail"), result(phase=2, cls="report")]
        even = [result(phase=1, cls="estimates"), result(phase=2, cls="estimates")]
        self.assertEqual(self.order(a=(even, False), b=(mixed, False)), ["b", "a"])

    def test_a_superscript_digit_is_refused(self):
        with self.assertRaises(ValueError):
            measure_list.rank_key("A\u00b2 height", [], False)

    def test_the_gravest_comes_next(self):
        self.assertEqual(self.order(a=([result(cls="report")], False), b=([result(cls="fail")], False)), ["b", "a"])

    def test_an_estimate_comes_before_an_unmeasured_value(self):
        self.assertEqual(self.order(a=([result()], True), b=([result()], False)), ["b", "a"])

    def test_item_numbers_run_in_order(self):
        same = ([result()], False)
        self.assertEqual(self.order(**{"#10_height": same, "#9_height": same, "A_height": same}),
                         ["#9 height", "#10 height", "A height"])

    def test_a_value_that_decides_nothing_comes_last(self):
        self.assertEqual(self.order(a=([], False), b=([result()], True)), ["b", "a"])


class Selection(Lanes):
    ASKED = [("#5", "height"), ("#3", "footprint"), ("#1", "position"), ("#4", "height")]

    def found(self):
        """#1 and #3 overlap and decide a result; #4 and #5 stand apart and decide none."""
        found, _ = self.collect(equipment=[item(1, "press", "NORTH", 4, 26, estimated=("position",)),
                                           item(3, "saw", "NORTH", 5, 26, estimated=("footprint",)),
                                           item(4, "drill", "NORTH", 14, 26, estimated=("height",)),
                                           item(5, "lathe", "NORTH", 22, 26, estimated=("height",))])
        return found

    def test_two_products_differ_only_in_what_they_name(self):
        found = self.found()
        first_product = {("#4", "height"): "the mezzanine goes over it", ("#3", "footprint"): "ordered first"}
        second_product = {("#5", "height"): "the racking stands above it"}
        self.assertEqual(measure_list.select_first(self.ASKED, found, first_product),
                         [(("#1", "position"), None), (("#3", "footprint"), "ordered first"),
                          (("#4", "height"), "the mezzanine goes over it")])
        self.assertEqual(measure_list.select_first(self.ASKED, found, second_product),
                         [(("#1", "position"), None), (("#3", "footprint"), None),
                          (("#5", "height"), "the racking stands above it")])

    def test_named_values_that_decide_nothing_go_by_name(self):
        named = {("#5", "height"): "b", ("#4", "height"): "a"}
        self.assertEqual(measure_list.select_first(self.ASKED[::3], {}, named),
                         [(("#4", "height"), "a"), (("#5", "height"), "b")])

    def test_the_rank_of_a_deciding_value_follows_its_results(self):
        found = {("#1", "height"): measure_list.Deciding([result()]),
                 ("#2", "height"): measure_list.Deciding([result(phase=1), result(phase=2)])}
        got = measure_list.select_first([("#1", "height"), ("#2", "height")], found, {("#1", "height"): "named"})
        self.assertEqual(got, [(("#2", "height"), None), (("#1", "height"), "named")])

    def test_an_unmeasured_value_comes_after_an_estimate(self):
        found = {("A", "height"): measure_list.Deciding([result()], True),
                 ("B", "height"): measure_list.Deciding([result()])}
        got = measure_list.select_first([("A", "height"), ("B", "height")], found, {})
        self.assertEqual([v for v, _ in got], [("B", "height"), ("A", "height")])

    def test_names_that_tie_keep_the_asked_order(self):
        # a name of one character then digits sorts by the digits, so these two tie
        asked = [("A1", "height"), ("B1", "height")]
        named = dict.fromkeys(asked, "why")
        for order in (asked, asked[::-1]):
            self.assertEqual([v for v, _ in measure_list.select_first(order, {}, named)], order)

    def test_one_keys_values_go_by_name(self):
        asked = [("#1", "width"), ("#1", "height")]
        got = measure_list.select_first(asked, {}, dict.fromkeys(asked, "why"))
        self.assertEqual([v for v, _ in got], asked[::-1])

    def test_a_value_without_results_decides_nothing(self):
        found = {("#1", "height"): measure_list.Deciding([], True)}
        self.assertEqual(measure_list.select_first([("#1", "height")], found, {}), [])

    def test_a_priority_for_a_value_not_asked_selects_nothing(self):
        self.assertEqual(measure_list.select_first([], self.found(), {("#1", "position"): "why"}), [])

    def test_the_priorities_have_no_default(self):
        with self.assertRaises(TypeError):
            measure_list.select_first([], {})

    def test_a_blank_reason_or_a_wrong_key_is_refused_though_not_asked_for(self):
        good = ("#1", "height")
        for priorities in ({good: ""}, {good: "  "}, {good: None}, {good: 3}, {"ab": "why"}, {("#1",): "why"},
                           {("#1", "height", "x"): "why"}, {("", "height"): "why"}, {("#1", " "): "why"},
                           {("#1", 2): "why"}):
            with self.subTest(priorities=priorities), self.assertRaises(ValueError):
                measure_list.select_first([], {}, priorities)

    def test_an_asked_value_that_is_not_a_pair_is_refused(self):
        bad = (["#1 position"], ("#1", "position"), {"#1": "position"}, [("#1", "")], [("#1", "position", "x")],
               [["#1", "position"]])
        for asked in bad:
            with self.subTest(asked=asked), self.assertRaises(ValueError):
                measure_list.select_first(asked, {}, {})

    def test_asked_values_may_come_from_a_generator(self):
        pair = ("#1", "position")
        self.assertEqual(measure_list.select_first(iter([pair]), {}, {pair: "to order"}), [(pair, "to order")])


class Walls(unittest.TestCase):
    ROOM = ((0, 0), (20, 0), (20, 10), (0, 10))

    def test_the_nearer_wall_each_way(self):
        self.assertEqual(measure_list._walls(self.ROOM, (2, 6, 15, 9)), {"W": 2, "N": 1})

    def test_only_a_wall_the_rectangle_faces_is_measured_to(self):
        # the notch's east-facing wall at x = 10 runs from y = 5 up, so a rectangle below it does not face it
        notched = ((0, 0), (20, 0), (20, 10), (10, 10), (10, 5), (0, 5))
        self.assertEqual(measure_list._walls(notched, (12, 1, 14, 3)), {"E": 6, "S": 1})
        self.assertEqual(measure_list._walls(notched, (12, 6, 14, 8)), {"W": 2, "N": 2})

    def test_a_slanted_wall_is_not_measured_to(self):
        slanted = ((0, 0), (20, 0), (10, 10), (0, 10))
        self.assertEqual(measure_list._walls(slanted, (2, 2, 8, 4)), {"W": 2, "S": 2})


class WallsEveryWay(unittest.TestCase):
    """Each case turned a quarter at a time, with the walls listed in either order, so every side is held."""

    NOTCH = ((0, 0), (20, 0), (20, 10), (10, 10), (10, 5), (0, 5))
    SQUARE = ((0, 0), (20, 0), (20, 10), (0, 10))

    def check(self, poly, box, want):
        def turn(x, y, k):
            return [(x, y), (-y, x), (-x, -y), (y, -x)][k]

        for k in range(4):
            walls = [turn(x, y, k) for x, y in poly]
            a, b = turn(box[0], box[1], k), turn(box[2], box[3], k)
            turned = (min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1]))
            sides = {"ENWS"[("ENWS".index(s) + k) % 4]: v for s, v in want.items()}
            for order in (walls, walls[::-1]):
                with self.subTest(turn=k, box=box):
                    got = measure_list._walls(order, turned)
                    self.assertEqual({s: round(v, 6) for s, v in got.items()}, sides)

    def test_a_wall_that_only_touches_an_end_is_not_faced(self):
        self.check(self.NOTCH, (12, 1, 14, 5), {"E": 6, "S": 1})
        self.check(self.NOTCH, (6, 1, 8, 3), {"W": 6, "S": 1})
        self.check(self.NOTCH, (2, 1, 4, 3), {"W": 2, "S": 1})

    def test_a_box_a_hair_past_a_wall_is_zero_from_it(self):
        self.check(self.SQUARE, (-0.005, 3, 2, 5), {"W": 0, "S": 3})

    def test_a_wall_well_inside_the_box_is_not_a_side(self):
        self.check(self.SQUARE, (-0.5, 3, 2, 5), {"E": 18, "S": 3})

    def test_a_box_against_a_wall(self):
        self.check(self.SQUARE, (15, 3, 20, 5), {"E": 0, "S": 3})

    def test_two_walls_on_one_side_give_the_nearer(self):
        self.check(self.NOTCH, (12, 4, 14, 7), {"W": 2, "N": 3})

    def test_far_walls_are_compared_by_their_distance(self):
        self.check(((0, 0), (100, 0), (100, 80), (0, 80)), (40, 30, 85, 60), {"E": 15, "N": 20})

    def test_a_centred_box_is_given_from_west_and_south(self):
        self.assertEqual(measure_list._walls(self.SQUARE, (8, 4, 12, 6)), {"W": 8, "S": 4})


class Names(unittest.TestCase):
    def test_the_phases_are_listed_in_order(self):
        self.assertEqual((measure_list._phases([2]), measure_list._phases({3, 1})), ("Phase 2", "Phases 1, 3"))
        # a set that does not iterate in order
        self.assertEqual(measure_list._phases({1, 8}), "Phases 1, 8")

    def test_the_walls_have_names(self):
        self.assertEqual(measure_list.WALL, {"W": "west", "E": "east", "S": "south", "N": "north"})


if __name__ == "__main__":
    unittest.main()
