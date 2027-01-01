"""The door-path gate (spec layout-gates), on made-up rooms, and what the gates load."""
import contextlib
import io
import os
import subprocess
import sys
import unittest

from facility_pack import check_layout, layout

from tests import layouts

# Rows of the made-up register's tables. The lathe is 6 by 3 ft and 5 ft high, measured.
LATHE = 0
D1, D2 = 0, 1
CORRIDOR = 0
ESTIMATED_HEIGHT = {"height_basis": "estimated", "height_source": "guess"}


class Paths(unittest.TestCase):
    def folder(self, moves=None, construction=(), d1=None, d2=None, d3=None, lathe=None, corridor=None):
        """The lathe moves from BAY to STORE in Phase 1. D1 and D2 have filled heights unless `d1`, `d2` say
        otherwise; `d3` adds a door from STORE to the corridor, which D2 opens to from BAY."""
        d = layouts.folder(self, moves=[layouts.move()] if moves is None else moves, construction=list(construction))
        layouts.table(d, "openings.csv", {D1: dict(layouts.high(), **(d1 or {})),
                                          D2: dict(layouts.high(), **(d2 or {}))},
                      add=[] if d3 is None else [layouts.door(**d3)])
        if lathe:
            layouts.table(d, "equipment.csv", {LATHE: lathe})
        if corridor is not None:
            layouts.table(d, "corridor.csv", {CORRIDOR: corridor})
        return d

    def paths(self, d, phase=1):
        reg = layouts.read_register(d)
        lay = layouts.read(d, reg)
        return check_layout.door_paths(layout.state(reg, lay, phase - 1), layout.state(reg, lay, phase), lay)

    def path(self, phase=1, **tables):
        (p,) = self.paths(self.folder(**tables), phase)
        return p

    @staticmethod
    def cases(p):
        return [r["case"] for r in p.rests_on]

    @staticmethod
    def steps(p):
        return [s.id for s in p.route]

    def result(self, p):
        return p.verdict, p.cls


FITS = (check_layout.FITS, "pass")
FITS_REPORT = (check_layout.FITS, "report")
AT_ESTIMATES = (check_layout.AT_ESTIMATES, "report")
NO_FIT = (check_layout.NO_FIT, "fail")


class Moves(Paths):
    def test_a_clean_fit(self):
        p = self.path()
        self.assertEqual(self.result(p), FITS)
        self.assertEqual((p.number, p.name, p.phase, p.from_room, p.to_room, p.narrowest, p.narrowest_basis, p.width,
                          p.deciding, p.rests_on, p.measure, p.case),
                         (1, "lathe", 1, "BAY", "STORE", 3.0, "measured", 4.0, ["D1"], [], [], "widest_route"))
        self.assertEqual(p.route, [check_layout.Step("D1", "door", "BAY", "STORE", 4.0, "measured", "tape", False)])
        self.assertEqual(p.facts, {"bases": ["measured"], "height_ft": 5.0, "height_basis": "measured",
                                   "low_doors": []})

    def test_a_move_within_a_room_has_no_path(self):
        self.assertEqual(self.paths(self.folder([layouts.move(to_room="BAY", x_ft="20", y_ft="5")])), [])

    def test_only_this_phases_moves_and_no_departures(self):
        d = self.folder([layouts.move(phase="2"), layouts.gone("2", "1")])
        self.assertEqual(self.paths(d, 1), [])
        self.assertEqual([p.number for p in self.paths(d, 2)], [1])

    def test_the_first_phase_starts_from_the_register(self):
        (p,) = self.paths(self.folder([layouts.move(phase="0")]), 0)
        self.assertEqual((p.from_room, p.to_room), ("BAY", "STORE"))

    def test_no_route(self):
        p = self.path(phase=2, moves=[layouts.move(phase="2", to_room="BAY N", x_ft="8", y_ft="14")],
                      construction=[layouts.partition()])
        self.assertEqual(self.result(p), NO_FIT)
        self.assertEqual((p.from_room, p.to_room, p.route, p.width, p.deciding, p.case),
                         ("BAY S", "BAY N", [], None, [], "no_route"))

    def test_a_split_room_is_left_from_the_half_that_holds_the_item(self):
        p = self.path(phase=2, moves=[layouts.move(phase="2")], construction=[layouts.partition()])
        self.assertEqual((p.from_room, self.steps(p)), ("BAY S", ["D1"]))

    def test_a_route_does_not_pass_through_the_exterior(self):
        p = self.path(d1={"room_b": "exterior"}, d2={"room_a": "STORE", "room_b": "exterior"})
        self.assertEqual(p.case, "no_route")

    def test_the_shortest_of_the_widest_routes_is_shown(self):
        p = self.path(d3={})
        self.assertEqual(self.steps(p), ["D1"])

    def test_a_route_with_no_blank_height_is_preferred(self):
        p = self.path(d1={"height_ft": "", "height_basis": "", "height_source": ""}, d3={}, corridor={})
        self.assertEqual(self.steps(p), ["D2", "corridor", "D3"])
        self.assertEqual(self.result(p), FITS)


class Widths(Paths):
    def test_a_measured_narrow_door_fails(self):
        p = self.path(d1={"clear_width_ft": "2.5"})
        self.assertEqual(self.result(p), NO_FIT)
        self.assertEqual((p.width, p.deciding, p.measure), (2.5, ["D1"], []))

    def test_a_misfit_resting_on_an_estimate(self):
        p = self.path(d1={"clear_width_ft": "2.5", "basis": "estimated", "source": "guess"})
        self.assertEqual(self.result(p), AT_ESTIMATES)
        self.assertEqual(p.measure, [("D1 clear width", 2.5, "estimated", "guess")])
        self.assertEqual(p.rests_on, [{"case": "estimated", "what": "D1 clear width"}])

    def test_a_misfit_on_an_estimated_footprint(self):
        p = self.path(d1={"clear_width_ft": "2.5"},
                      lathe={"footprint_basis": "estimated", "footprint_source": "guess"})
        self.assertEqual(self.result(p), AT_ESTIMATES)
        self.assertEqual(p.measure, [("#1 footprint", 3.0, "estimated", "guess")])

    def test_the_narrower_route_is_shown_when_the_wider_is_ruled_out(self):
        p = self.path(d1={"clear_width_ft": "2.5"},
                      d3={"clear_width_ft": "2", "basis": "estimated", "source": "guess"}, corridor={})
        self.assertEqual(self.result(p), AT_ESTIMATES)
        self.assertEqual((self.steps(p), p.width, p.deciding), (["D2", "corridor", "D3"], 2.0, ["D3"]))
        self.assertEqual(p.measure, [("D3 clear width", 2.0, "estimated", "guess")])

    def test_a_tight_fit_on_an_estimate(self):
        p = self.path(d1={"clear_width_ft": "3.2", "basis": "estimated", "source": "guess"})
        self.assertEqual(self.result(p), FITS_REPORT)
        self.assertEqual(self.cases(p), ["tight_width"])
        self.assertAlmostEqual(p.rests_on[0]["margin_ft"], 0.2)
        self.assertEqual(p.measure, [("D1 clear width", 3.2, "estimated", "guess")])

    def test_a_clear_enough_fit_on_an_estimate_passes(self):
        p = self.path(d1={"clear_width_ft": "3.3", "basis": "estimated", "source": "guess"})
        self.assertEqual(self.result(p), FITS)

    def test_a_tight_measured_fit_passes(self):
        self.assertEqual(self.result(self.path(d1={"clear_width_ft": "3"})), FITS)

    def test_a_tight_fit_on_an_estimated_footprint(self):
        p = self.path(d1={"clear_width_ft": "3.2"},
                      lathe={"footprint_basis": "estimated", "footprint_source": "guess"})
        self.assertEqual(self.result(p), FITS_REPORT)
        self.assertEqual(p.measure, [("#1 footprint", 3.0, "estimated", "guess")])

    def test_the_widest_route_is_shown_when_all_are_ruled_out(self):
        p = self.path(d1={"clear_width_ft": "2"}, d3={"clear_width_ft": "2.5"}, corridor={})
        self.assertEqual((self.result(p), self.steps(p), p.width), (NO_FIT, ["D2", "corridor", "D3"], 2.5))


class Heights(Paths):
    def test_a_blank_height(self):
        p = self.path(d1={"height_ft": "", "height_basis": "", "height_source": ""})
        self.assertEqual(self.result(p), FITS_REPORT)
        self.assertEqual(p.rests_on, [{"case": "blank_door_height", "door": "D1"}])
        self.assertEqual(p.measure, [("D1 door height", None, "TBD", "not measured")])
        self.assertTrue(p.route[0].blank_height)

    def test_a_tight_estimated_door_height(self):
        p = self.path(d1=dict(ESTIMATED_HEIGHT, height_ft="5.3"))
        self.assertEqual(self.result(p), FITS_REPORT)
        self.assertEqual(self.cases(p), ["tight_door_height"])
        self.assertEqual(p.measure, [("D1 door height", 5.3, "estimated", "guess")])

    def test_a_clear_enough_estimated_height_passes(self):
        self.assertEqual(self.result(self.path(d1=dict(ESTIMATED_HEIGHT, height_ft="5.5"))), FITS)

    def test_a_tight_measured_height_passes(self):
        self.assertEqual(self.result(self.path(d1={"height_ft": "5"})), FITS)

    def test_a_tight_height_on_an_estimated_item(self):
        p = self.path(d1={"height_ft": "5.3"}, lathe=ESTIMATED_HEIGHT)
        self.assertEqual(self.result(p), FITS_REPORT)
        self.assertEqual(p.measure, [("#1 height", 5.0, "estimated", "guess")])

    def test_a_door_measured_too_low(self):
        p = self.path(d1={"height_ft": "4"})
        self.assertEqual(self.result(p), NO_FIT)
        self.assertEqual(p.facts["low_doors"], [("D1", 4.0, "measured")])

    def test_a_door_too_low_by_an_estimate(self):
        p = self.path(d1=dict(ESTIMATED_HEIGHT, height_ft="4"))
        self.assertEqual(self.result(p), AT_ESTIMATES)
        self.assertEqual(p.measure, [("D1 door height", 4.0, "estimated", "guess")])

    def test_a_low_door_under_an_estimated_item(self):
        p = self.path(d1={"height_ft": "4"}, lathe=ESTIMATED_HEIGHT)
        self.assertEqual(self.result(p), AT_ESTIMATES)
        self.assertEqual(p.measure, [("#1 height", 5.0, "estimated", "guess")])

    def test_a_low_door_is_avoided_when_another_route_admits_the_item(self):
        p = self.path(d1={"height_ft": "4"}, d3={}, corridor={})
        self.assertEqual((self.result(p), self.steps(p)), (FITS, ["D2", "corridor", "D3"]))

    def test_a_blank_height_is_listed_on_a_certain_misfit(self):
        p = self.path(d1={"clear_width_ft": "2.5", "height_ft": "", "height_basis": "", "height_source": ""})
        self.assertEqual(self.result(p), NO_FIT)
        self.assertEqual(p.measure, [("D1 door height", None, "TBD", "not measured")])

    def test_a_blank_height_is_listed_at_the_estimates(self):
        p = self.path(d1={"clear_width_ft": "2.5", "basis": "estimated", "source": "guess", "height_ft": "",
                          "height_basis": "", "height_source": ""})
        self.assertEqual([m[0] for m in p.measure], ["D1 clear width", "D1 door height"])


class Corridor(Paths):
    # D1 is too narrow, so the lathe goes round by D2, the corridor and D3.
    def round_about(self, corridor=None):
        return self.path(d1={"clear_width_ft": "2.5"}, d3={}, corridor=corridor)

    def test_a_measured_corridor_is_a_step_of_its_width(self):
        p = self.round_about()
        self.assertEqual(self.result(p), FITS)
        self.assertEqual(p.route[1], check_layout.Step("corridor", "corridor", "outside", "outside", 7.0, "measured",
                                                       "tape"))

    def test_an_unmeasured_corridor_is_not_a_clean_pass(self):
        p = self.round_about({"value_ft": "", "basis": "", "source": ""})
        self.assertEqual(self.result(p), FITS_REPORT)
        self.assertEqual((self.cases(p), p.route[1].width, p.route[1].basis), (["corridor_tbd"], None, "TBD"))
        self.assertEqual(p.measure, [("the corridor clear width", None, "TBD", "not measured")])

    def test_an_estimated_corridor_rests_the_result_on_it(self):
        p = self.round_about({"basis": "estimated", "source": "guess"})
        self.assertEqual(self.result(p), FITS_REPORT)
        self.assertEqual(self.cases(p), ["corridor_estimated"])
        self.assertEqual(p.measure, [("the corridor clear width", 7.0, "estimated", "guess")])

    def test_a_tight_estimated_corridor_is_listed_once(self):
        p = self.path(d1={"clear_width_ft": "2.5"}, d3={},
                      corridor={"value_ft": "3.1", "basis": "estimated", "source": "guess"})
        self.assertEqual(self.cases(p), ["tight_width"])
        self.assertEqual(p.measure, [("the corridor clear width", 3.1, "estimated", "guess")])

    def test_a_measured_corridor_narrower_than_the_item_decides(self):
        p = self.round_about({"value_ft": "2"})
        self.assertEqual(self.result(p), NO_FIT)


def blank():
    return {"height_ft": "", "height_basis": "", "height_source": ""}


def est(width):
    return {"clear_width_ft": width, "basis": "estimated", "source": "guess"}


def between(ident, room_a, room_b, y1="13", y2="16", **cells):
    x = {"BAY": "0", "STORE": "44"}[room_a] if room_b == "outside" else "31"
    return layouts.door(id=ident, room_a=room_a, room_b=room_b, x1=x, x2=x, y1=y1, y2=y2, **cells)


class Routes(Paths):
    """Which route is shown, which openings decide it and what is listed to measure."""
    def run_paths(self, d, phase=1, **changed):
        reg = layouts.read_register(d)
        lay = layouts.read(d, reg, **changed)
        return check_layout.door_paths(layout.state(reg, lay, phase - 1), layout.state(reg, lay, phase), lay)

    def only(self, d, phase=1, **changed):
        (p,) = self.run_paths(d, phase, **changed)
        return p

    def split(self, room="BAY", to_room="STORE", openings=None, add=(), construction=None, corridor=None):
        """`room` is split at y = 12 ft in Phase 1, the phase the lathe moves."""
        wall = layouts.partition(phase="1", room=room, x1="31" if room == "STORE" else "0",
                                 x2="44" if room == "STORE" else "31")
        d = self.folder(moves=[layouts.move(to_room=to_room)],
                        construction=[wall] if construction is None else construction + [wall], corridor=corridor)
        changes = {D1: layouts.high(), D2: layouts.high()}
        for row, cells in (openings or {}).items():
            changes[row] = dict(changes[row], **cells)
        layouts.table(d, "openings.csv", changes, add=list(add))
        return d

    def test_one_low_door_of_two_rules_the_route_out(self):
        p = self.path(d1={"clear_width_ft": "2.5"}, d2={"height_ft": "4"}, d3={}, corridor={})
        self.assertEqual(self.result(p), NO_FIT)

    def test_a_door_just_wide_enough_does_not_rule_out_on_width(self):
        p = self.path(d1=dict(ESTIMATED_HEIGHT, height_ft="4", clear_width_ft="3"))
        self.assertEqual(self.result(p), AT_ESTIMATES)
        self.assertEqual(p.measure, [("D1 door height", 4.0, "estimated", "guess")])

    def test_specified_figures_rule_a_route_out(self):
        spec = {"basis": "spec", "source": "maker"}
        for tables in ({"d1": dict(spec, clear_width_ft="2.5")},
                       {"d1": {"height_ft": "4", "height_basis": "spec", "height_source": "maker"}},
                       {"d1": {"clear_width_ft": "2.5"},
                        "lathe": {"footprint_basis": "spec", "footprint_source": "maker"}}):
            self.assertEqual(self.result(self.path(**tables)), NO_FIT, tables)

    def test_a_specified_item_height_rules_a_route_out(self):
        spec = {"height_basis": "spec", "height_source": "maker"}
        self.assertEqual(self.result(self.path(d1={"height_ft": "4"}, lathe=spec)), NO_FIT)
        self.assertEqual(self.result(self.path(d1={"height_ft": "5.3"}, lathe=spec)), FITS)

    def test_a_specified_figure_is_not_an_estimate_to_measure(self):
        for d1 in ({"clear_width_ft": "3.2", "basis": "spec", "source": "maker"},
                   {"height_ft": "5.3", "height_basis": "spec", "height_source": "maker"}):
            p = self.path(d1=d1)
            self.assertEqual((self.result(p), p.measure), (FITS, []), d1)

    def test_a_specified_footprint_is_not_listed_or_doubted(self):
        spec = {"footprint_basis": "spec", "footprint_source": "maker"}
        p = self.path(d1=dict(ESTIMATED_HEIGHT, height_ft="5.3", clear_width_ft="3.2"), lathe=spec)
        self.assertEqual([m[0] for m in p.measure], ["D1 door height"])
        self.assertEqual(self.result(self.path(d1={"clear_width_ft": "3.2"}, lathe=spec)), FITS)
        p = self.path(d1=dict(est("2.5")), lathe=spec)
        self.assertEqual([m[0] for m in p.measure], ["D1 clear width"])

    def test_a_specified_door_height_is_not_listed(self):
        spec = {"height_basis": "spec", "height_source": "maker"}
        p = self.path(d1=dict(spec, height_ft="5.3"), lathe=ESTIMATED_HEIGHT)
        self.assertEqual([m[0] for m in p.measure], ["#1 height"])
        p = self.path(d1=dict(spec, height_ft="4"), lathe=ESTIMATED_HEIGHT)
        self.assertEqual([m[0] for m in p.measure], ["#1 height"])

    def test_a_specified_corridor_width_passes(self):
        p = self.path(d1={"clear_width_ft": "2.5"}, d3={}, corridor={"basis": "spec", "source": "maker"})
        self.assertEqual((self.result(p), p.measure), (FITS, []))

    def test_a_specified_narrow_door_is_not_listed(self):
        p = self.path(d1={"clear_width_ft": "2.5", "basis": "spec", "source": "maker"},
                      lathe={"footprint_basis": "estimated", "footprint_source": "guess"})
        self.assertEqual([m[0] for m in p.measure], ["#1 footprint"])

    def test_the_half_is_chosen_by_the_centre_s_y(self):
        for y, half in (("14", "BAY N"), ("12", "BAY N"), ("7", "BAY S")):
            d = self.split()
            layouts.table(d, "equipment.csv", {LATHE: {"y_ft": y}})
            self.assertEqual(self.only(d).from_room, half, y)

    def test_the_half_is_cut_by_the_items_own_rooms_partition(self):
        other = layouts.partition(id="K-9", phase="1", room="STORE", x1="31", x2="44", y1="4", y2="4")
        d = self.split(to_room="STORE N", construction=[other])
        self.assertEqual(self.only(d).from_room, "BAY S")

    def test_a_construction_item_that_is_no_partition_does_not_choose_the_half(self):
        d = self.split(construction=[layouts.utility(room="BAY", phase="1")])
        self.assertEqual(self.only(d).from_room, "BAY S")

    def test_an_earlier_phases_move_is_not_listed_again(self):
        d = self.folder([layouts.move(), layouts.move(phase="2", to_room="BAY", x_ft="8", y_ft="7")])
        self.assertEqual(self.run_paths(d, 3), [])

    def test_the_narrowest_dimension_may_be_the_width(self):
        p = self.path(d1={"clear_width_ft": "3.5"}, lathe={"w_ft": "3", "d_ft": "6"})
        self.assertEqual((p.narrowest, self.result(p)), (3.0, FITS))

    def test_the_corridor_reached_on_the_second_opening(self):
        def run(corridor):
            return self.only(self.split(room="STORE", to_room="STORE N", openings={D2: {"clear_width_ft": "2"}},
                                        add=[between("D3", "STORE", "outside", "6", "10"),
                                             between("D7", "STORE", "outside")], corridor=corridor))

        p = run({"value_ft": "", "basis": "", "source": ""})
        self.assertEqual((self.steps(p), self.result(p), self.cases(p)),
                         (["D1", "D3", "corridor", "D7"], FITS_REPORT, ["corridor_tbd"]))
        self.assertEqual(self.result(run({"value_ft": "2"})), NO_FIT)

    def test_a_route_that_does_not_use_the_corridor_does_not_rest_on_it(self):
        for corridor in ({"value_ft": "", "basis": "", "source": ""}, {"basis": "estimated", "source": "guess"}):
            p = self.path(corridor=corridor)
            self.assertEqual((self.result(p), p.rests_on, p.measure), (FITS, [], []))

    def test_an_estimated_corridor_step_says_so(self):
        p = self.path(d1={"clear_width_ft": "2.5"}, d3={}, corridor={"basis": "estimated", "source": "guess"})
        self.assertEqual((p.route[1].basis, p.route[1].source), ("estimated", "guess"))

    def test_the_corridor_is_listed_on_a_certain_misfit(self):
        p = self.path(d1={"clear_width_ft": "2"}, d2={"clear_width_ft": "2.5"}, d3={},
                      corridor={"value_ft": "", "basis": "", "source": ""})
        self.assertEqual((self.result(p), self.cases(p)), (NO_FIT, ["corridor_tbd"]))
        self.assertEqual(p.measure, [("the corridor clear width", None, "TBD", "not measured")])

    def test_the_corridor_is_listed_at_the_estimates(self):
        p = self.path(d1={"clear_width_ft": "2"}, d2=est("2.5"), d3={},
                      corridor={"value_ft": "", "basis": "", "source": ""})
        self.assertEqual((self.result(p), self.cases(p)), (AT_ESTIMATES, ["estimated", "corridor_tbd"]))
        self.assertEqual([m[0] for m in p.measure], ["D2 clear width", "the corridor clear width"])

    def test_an_estimated_corridor_on_a_route_not_shown_is_to_be_measured(self):
        p = self.path(d1=est("2.5"), d3={}, corridor={"value_ft": "2", "basis": "estimated", "source": "guess"})
        self.assertEqual((self.result(p), self.steps(p)), (AT_ESTIMATES, ["D1"]))
        self.assertEqual([m[0] for m in p.measure], ["D1 clear width", "the corridor clear width"])

    def test_a_corridor_too_narrow_for_an_estimated_footprint(self):
        p = self.path(d1={"height_ft": "4"}, d3={}, corridor={"value_ft": "2.5"},
                      lathe={"footprint_basis": "estimated", "footprint_source": "guess"})
        self.assertEqual((self.result(p), self.steps(p)), (AT_ESTIMATES, ["D2", "corridor", "D3"]))
        self.assertEqual(p.measure, [("#1 footprint", 3.0, "estimated", "guess")])

    def test_the_wider_of_two_admitting_routes_is_shown(self):
        p = self.path(d1={"clear_width_ft": "3.5"}, d2={"clear_width_ft": "5"}, d3={"clear_width_ft": "5"},
                      corridor={})
        self.assertEqual((self.steps(p), p.width), (["D2", "corridor", "D3"], 5.0))

    def test_length_is_compared_before_the_ids(self):
        p = self.path(d1={"id": "D9"}, d3={}, corridor={})
        self.assertEqual(self.steps(p), ["D9"])

    def test_the_ids_break_a_tie_of_length(self):
        d = self.folder()
        layouts.table(d, "openings.csv", {D1: layouts.high(), D2: layouts.high()},
                      add=[between("D0", "BAY", "STORE")])
        self.assertEqual(self.steps(self.only(d)), ["D0"])

    def test_fewer_blank_heights_beat_a_shorter_route(self):
        d = self.split(openings={D1: {"clear_width_ft": "2.5"}, D2: blank()},
                       add=[between("D3", "STORE", "outside", **blank()), between("D4", "BAY", "outside"),
                            between("D5", "BAY", "STORE")])
        self.assertEqual(self.steps(self.only(d)), ["D2", "corridor", "D4", "D5"])

    def test_a_route_never_enters_a_room_twice(self):
        d = self.split(openings={D1: {"clear_width_ft": "2.5"}},
                       add=[between("D3", "STORE", "outside", "6", "10", **est("2.5")),
                            between("D4", "BAY", "outside", **est("2"))])
        self.assertEqual([m[0] for m in self.only(d).measure], ["D3 clear width"])

    def test_an_opening_on_a_narrower_route_does_not_decide(self):
        p = self.path(d1={"clear_width_ft": "3.2"}, d2=est("3.2"), d3={"clear_width_ft": "3.1"}, corridor={})
        self.assertEqual((self.result(p), p.deciding), (FITS, ["D1"]))

    def test_an_estimate_on_an_equally_wide_route_not_shown_decides(self):
        p = self.path(d1={"clear_width_ft": "3.2", "id": "D9"}, d2=est("3.2"), d3={"clear_width_ft": "5"},
                      corridor={})
        self.assertEqual((self.steps(p), p.deciding, self.result(p)), (["D9"], ["D2", "D9"], FITS_REPORT))
        self.assertEqual(p.measure, [("D2 clear width", 3.2, "estimated", "guess")])
        self.assertEqual(p.facts["bases"], ["estimated", "measured"])

    def test_every_deciding_estimate_is_listed(self):
        p = self.path(d1={"clear_width_ft": "2.5"}, d2=est("3.2"), d3=est("3.2"), corridor={})
        self.assertEqual([m[0] for m in p.measure], ["D2 clear width", "D3 clear width"])

    def test_the_height_margin_is_scaled_from_the_door(self):
        p = self.path(d1=dict(ESTIMATED_HEIGHT, height_ft="5.37"))
        self.assertEqual(self.result(p), FITS_REPORT)
        self.assertAlmostEqual(p.rests_on[0]["margin_ft"], 0.37)

    def test_the_width_margin_is_scaled_from_the_opening(self):
        self.assertEqual(self.result(self.path(d1=est("3.22"))), FITS_REPORT)

    def test_a_margin_of_exactly_the_uncertainty_passes(self):
        rules = layout.GateRules(**dict(layouts.RULES, scale=0.25))
        for d1, lathe in ((est("4"), None), (dict(ESTIMATED_HEIGHT, height_ft="8"), {"h_ft": "6"})):
            p = self.only(self.folder(d1=d1, lathe=lathe), rules=rules)
            self.assertEqual(self.result(p), FITS, d1)

    def test_an_estimated_door_wide_enough_is_not_listed_for_its_width(self):
        for width in ("3", "4"):
            p = self.path(d1=dict(est(width), **ESTIMATED_HEIGHT, height_ft="4"))
            self.assertEqual(p.measure, [("D1 door height", 4.0, "estimated", "guess")], width)

    def test_every_surviving_route_is_listed_narrowest_only_and_in_order(self):
        p = self.path(d1=dict(est("2.5"), id="D9"), d2=est("2.8"), d3=est("2"), corridor={})
        self.assertEqual(self.result(p), AT_ESTIMATES)
        self.assertEqual([m[0] for m in p.measure], ["D3 clear width", "D9 clear width"])

    def test_a_ruled_out_route_adds_nothing_to_measure(self):
        p = self.path(d1=est("2.5"), d2={"height_ft": "4"}, d3=dict(est("2"), **ESTIMATED_HEIGHT, height_ft="4.5"),
                      corridor={})
        self.assertEqual(p.measure, [("D1 clear width", 2.5, "estimated", "guess")])
        self.assertEqual(p.facts["low_doors"], [])

    def test_a_height_misfit_does_not_ask_for_the_footprint(self):
        p = self.path(d1=dict(ESTIMATED_HEIGHT, height_ft="4", clear_width_ft="3"),
                      lathe={"footprint_basis": "estimated", "footprint_source": "guess"})
        self.assertEqual(p.measure, [("D1 door height", 4.0, "estimated", "guess")])

    def test_one_width_blocked_route_is_enough_to_ask_for_the_footprint(self):
        p = self.path(d1=dict(ESTIMATED_HEIGHT, height_ft="4"), d2={"clear_width_ft": "2.5"}, d3={}, corridor={},
                      lathe={"footprint_basis": "estimated", "footprint_source": "guess"})
        self.assertEqual([m[0] for m in p.measure], ["#1 footprint", "D1 door height"])

    def test_the_low_doors_of_every_surviving_route(self):
        low = dict(ESTIMATED_HEIGHT, height_ft="4")
        p = self.path(d1=low, d2=dict(low, height_ft="4.5"), d3={}, corridor={})
        self.assertEqual([m[0] for m in p.measure], ["D1 door height", "D2 door height"])
        self.assertEqual(p.facts["low_doors"], [("D1", 4.0, "estimated"), ("D2", 4.5, "estimated")])

    def test_the_low_doors_of_every_route_of_a_certain_misfit(self):
        p = self.path(d1={"height_ft": "4"}, d2={"height_ft": "4.5"}, d3={}, corridor={})
        self.assertEqual(p.facts["low_doors"], [("D1", 4.0, "measured"), ("D2", 4.5, "measured")])

    def test_an_estimated_item_height_is_not_listed_without_a_low_door(self):
        p = self.path(d1=est("2.5"), lathe=ESTIMATED_HEIGHT)
        self.assertEqual(p.measure, [("D1 clear width", 2.5, "estimated", "guess")])

    def test_a_certain_misfit_lists_no_tight_height(self):
        p = self.path(d1=dict(ESTIMATED_HEIGHT, height_ft="5.3", clear_width_ft="2.5"))
        self.assertEqual((self.result(p), p.rests_on, p.measure), (NO_FIT, [], []))

    def test_a_blank_height_after_a_filled_one_on_a_misfit(self):
        p = self.path(d1={"clear_width_ft": "2"}, d2={"clear_width_ft": "2.5"}, d3=blank(), corridor={})
        self.assertEqual(p.measure, [("D3 door height", None, "TBD", "not measured")])

    def test_a_low_door_after_the_first_rules_the_route_out(self):
        p = self.path(d1={"clear_width_ft": "2.5"}, d3={"height_ft": "4"}, corridor={})
        self.assertEqual((self.result(p), self.steps(p)), (NO_FIT, ["D2", "corridor", "D3"]))

    def test_a_door_a_little_lower_than_the_item_fails(self):
        self.assertEqual(self.result(self.path(d1={"height_ft": "4.95"})), NO_FIT)

    def test_a_door_a_little_narrower_than_the_item_fails(self):
        self.assertEqual(self.result(self.path(d1={"clear_width_ft": "2.95"})), NO_FIT)

    def test_a_blank_height_on_an_earlier_door_of_the_route(self):
        p = self.path(d1={"clear_width_ft": "2.5"}, d2=blank(), d3={}, corridor={})
        self.assertEqual((self.steps(p), self.result(p)), (["D2", "corridor", "D3"], FITS_REPORT))
        self.assertEqual(p.rests_on, [{"case": "blank_door_height", "door": "D2"}])

    def test_the_width_margin_uses_the_callers_uncertainty(self):
        rules = layout.GateRules(**dict(layouts.RULES, scale=0.25))
        p = self.only(self.folder(d1=est("3.5")), rules=rules)
        self.assertEqual(self.result(p), FITS_REPORT)

    def test_the_height_margin_uses_the_callers_uncertainty(self):
        rules = layout.GateRules(**dict(layouts.RULES, scale=0.25))
        p = self.only(self.folder(d1=dict(ESTIMATED_HEIGHT, height_ft="6")), rules=rules)
        self.assertEqual(self.result(p), FITS_REPORT)


class Data(Paths):
    def test_the_gates_print_nothing(self):
        d = self.folder()
        reg = layouts.read_register(d)
        lay = layouts.read(d, reg)
        state = layout.state(reg, lay, 1)
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(out):
            check_layout.placement(state, lay)
            check_layout.conflicts(state, lay)
            check_layout.door_paths(layout.state(reg, lay, 0), state, lay)
        self.assertEqual(out.getvalue(), "")

    def test_the_package_loads_only_the_standard_library_and_itself(self):
        code = ("import sys; before = set(sys.modules)\n"
                "import facility_pack.check_layout, facility_pack.layout, facility_pack.check_fit\n"
                "new = {m.split('.')[0] for m in set(sys.modules) - before}\n"
                "print(sorted(new - set(sys.stdlib_module_names) - {'facility_pack'}))")
        path = os.path.dirname(os.path.dirname(os.path.abspath(check_layout.__file__)))
        out = subprocess.run([sys.executable, "-c", code], env=dict(os.environ, PYTHONPATH=path),
                             capture_output=True, text=True, check=True)
        self.assertEqual(out.stdout.strip(), "[]")

    def test_the_gates_write_no_file(self):
        d = self.folder()
        reg = layouts.read_register(d)
        lay = layouts.read(d, reg)
        before, state = layout.state(reg, lay, 0), layout.state(reg, lay, 1)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(d)
        names = sorted(os.listdir(d))
        check_layout.placement(state, lay)
        check_layout.conflicts(state, lay)
        check_layout.door_paths(before, state, lay)
        self.assertEqual(sorted(os.listdir(d)), names)

    def test_running_the_gates_loads_only_the_standard_library(self):
        d = self.folder()
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        src = os.path.dirname(os.path.dirname(os.path.abspath(check_layout.__file__)))
        code = ("import sys\n"
                "class Watch:\n"
                "    def find_spec(self, name, path=None, target=None):\n"
                "        top = name.split('.')[0]\n"
                "        if top not in sys.stdlib_module_names and top not in ('facility_pack', 'tests'):\n"
                "            print('LOADED', top)\n"
                "sys.meta_path.insert(0, Watch())\n"
                "from facility_pack import check_layout, layout\n"
                "from tests import layouts\n"
                "reg = layouts.read_register(sys.argv[1])\n"
                "lay = layouts.read(sys.argv[1], reg)\n"
                "state = layout.state(reg, lay, 1)\n"
                "check_layout.placement(state, lay)\n"
                "check_layout.conflicts(state, lay)\n"
                "check_layout.door_paths(layout.state(reg, lay, 0), state, lay)\n")
        out = subprocess.run([sys.executable, "-c", code, d], cwd=root, capture_output=True, text=True, check=True,
                             env=dict(os.environ, PYTHONPATH=os.pathsep.join((src, root))))
        self.assertEqual(out.stdout, "")
