"""The layout reader and the phase states (spec layout-phases), on made-up rooms."""
import copy
import dataclasses
import os
import unittest

from facility_pack import layout, register

from tests import layouts
from tests import rooms as made_up

# The made-up ehs.csv rows, in file order.
EGRESS, PANEL_WIDTH, EXIT_DEPTH = 0, 1, 2
GIVEN = "Safety Office letter 2030-01-15"


class Case(unittest.TestCase):
    def folder(self, **tables):
        return layouts.folder(self, **tables)

    def refused(self, d, where, **changed):
        """The layout read raises the layout's or the register's error, and its message holds `where`."""
        reg = layouts.read_register(d)
        with self.assertRaises(register.RegisterError) as e:
            layouts.read(d, reg, **changed)
        self.assertIs(type(e.exception), layout.LayoutError)
        self.assertIn(where, str(e.exception))
        return str(e.exception)

    def states(self, d):
        reg = layouts.read_register(d)
        lay = layouts.read(d, reg)
        return reg, lay, {n: layout.state(reg, lay, n) for n in layouts.PHASES}

    @staticmethod
    def items(state):
        return {e.number: e for e in state.register.equipment}

    @staticmethod
    def conflicts(state):
        return [(c.what, c.partition, c.room) for c in state.partition_conflicts]


class Reading(Case):
    def test_moves_and_construction_are_read(self):
        lay = layouts.read(self.folder())
        move, gone = lay.moves
        self.assertEqual((move.number, move.phase, move.action, move.to_room, move.x, move.y, move.rot),
                         (1, 1, "move", "STORE", 38.0, 13.0, 0))
        self.assertEqual((move.position.value, move.position.basis), ((38.0, 13.0), "estimated"))
        self.assertEqual((gone.number, gone.action, gone.to_room, gone.x, gone.position), (2, "out", "", None, None))
        wall, bench, drop = lay.construction
        self.assertEqual((wall.kind, wall.line, wall.thickness, wall.box),
                         ("partition", ((0.0, 12.0), (31.0, 12.0)), 0.4, None))
        self.assertEqual((bench.box, bench.clear_side, bench.clear_depth.value, bench.clear_width, bench.until_phase),
                         ((41.0, 3.0, 2.0, 1.5, 3.5, 0.0), "W", 2.5, None, None))
        self.assertEqual((drop.kind, drop.line, drop.box, drop.position, drop.clear_side),
                         ("utility", None, None, None, ""))

    def test_the_layout_carries_the_callers_phases_undecided_items_and_figures(self):
        rules = layout.GateRules(**layouts.RULES)
        lay = layouts.read(self.folder(), rules=rules)
        self.assertEqual((lay.phases, lay.undecided), (layouts.PHASES, layouts.UNDECIDED))
        self.assertIs(lay.rules, rules)

    def test_a_built_panel_has_its_width(self):
        lay = layouts.read(self.folder(construction=[layouts.built_panel()]))
        self.assertEqual((lay.construction[0].clear_depth.value, lay.construction[0].clear_width.value), (4.5, 5.0))

    def test_how_a_built_item_is_classified(self):
        asked = []

        def needs_zone(kind, label):
            asked.append((kind, label))
            return False

        d = self.folder(construction=[layouts.partition(), layouts.built(), layouts.utility()])
        layouts.read(d, needs_zone=needs_zone)
        self.assertEqual(asked, [("fixed", "new bench")])

    def test_a_built_panel_with_no_clear_zone(self):
        cells = dict.fromkeys(("clear_side", "clear_depth_ft", "clear_basis", "clear_source", "clear_width_ft",
                               "clear_width_basis", "clear_width_source"), "")
        d = self.folder(construction=[layouts.built_panel(**cells)])
        self.refused(d, "construction.csv row 2 column clear_side")

    def test_a_built_panel_is_held_to_the_panel_rules(self):
        for col, value in (("clear_depth_ft", "3.9"), ("clear_width_ft", "3.4"), ("clear_width_ft", "")):
            with self.subTest(col=col, value=value):
                d = self.folder(construction=[layouts.built_panel(**{col: value})])
                self.refused(d, "construction.csv row 2 column " + col)

    def test_a_size_that_would_empty_a_body_or_a_zone(self):
        bad = ("0", "-1", "0.0499", "nan", "inf", "-inf")
        for make, col in ((layouts.built, "w_ft"), (layouts.built, "d_ft"), (layouts.built, "h_ft"),
                          (layouts.built, "clear_depth_ft"), (layouts.partition, "thickness_ft")):
            for value in bad:
                with self.subTest(col=col, value=value):
                    d = self.folder(construction=[make(**{col: value})])
                    self.refused(d, "construction.csv row 2 column " + col)

    def test_a_number_that_is_not_finite(self):
        for value in ("nan", "inf", "-inf"):
            for name, make, cols in (("construction.csv", layouts.partition, ("x1", "y1", "x2", "y2")),
                                     ("construction.csv", layouts.built, ("x_ft", "y_ft", "z_ft")),
                                     ("moves.csv", layouts.move, ("x_ft", "y_ft", "rot_deg"))):
                for col in cols:
                    with self.subTest(col=col, value=value):
                        tables = {name.split(".")[0]: [make(**{col: value})]}
                        self.refused(self.folder(**tables), "%s row 2 column %s" % (name, col))

    def test_a_height_above_the_floor_below_zero(self):
        d = self.folder(construction=[layouts.built(z_ft="-0.5")])
        self.refused(d, "construction.csv row 2 column z_ft")

    def test_a_bad_construction_row(self):
        for row, col in ((layouts.built(kind="shelf"), "kind"),
                         (layouts.built(label=""), "label"),
                         (layouts.built(room="LOFT"), "room"),
                         (layouts.built(phase="4"), "phase"),
                         (layouts.built(phase="-1"), "phase"),
                         (layouts.built(until_phase="4"), "until_phase"),
                         (layouts.built(phase="2", until_phase="1"), "until_phase"),
                         (layouts.partition(until_phase="3"), "until_phase"),
                         (layouts.partition(room="BAY N"), "room"),
                         (layouts.partition(y2="12.5"), "y2"),
                         (layouts.partition(x2="0.01"), "x2"),
                         (layouts.partition(clear_side="N"), "clear_side"),
                         (layouts.utility(clear_depth_ft="2"), "clear_side"),
                         (layouts.built(position_basis="guessed"), "position_basis"),
                         (layouts.built(por_ref=""), "por_ref")):
            with self.subTest(col=col, row=row):
                self.refused(self.folder(construction=[row]), "construction.csv row 2 column " + col)

    def test_a_bad_move_row(self):
        for row, col in ((layouts.move(number="9"), "number"),
                         (layouts.move(number="one"), "number"),
                         (layouts.move(phase="4"), "phase"),
                         (layouts.move(action="shift"), "action"),
                         (layouts.move(to_room="LOFT"), "to_room"),
                         (layouts.move(to_room="BAY N"), "to_room"),
                         (layouts.move(x_ft=""), "x_ft"),
                         (layouts.move(rot_deg="45"), "rot_deg"),
                         (layouts.move(position_source=""), "position_source")):
            with self.subTest(col=col, row=row):
                self.refused(self.folder(moves=[row], construction=[layouts.built()]), "moves.csv row 2 column " + col)

    def test_a_move_number_in_other_digit_characters(self):
        d = self.folder(moves=[layouts.move(number="\u00b2")], construction=[layouts.built()])
        reg = layouts.read_register(d)
        with self.assertRaises(ValueError):
            layouts.read(d, reg)

    def test_a_missing_column(self):
        for name in ("moves.csv", "construction.csv"):
            with self.subTest(name=name):
                d = self.folder()
                made_up.write(d, name, [], layout.COLUMNS[name][:-1])
                self.refused(d, "%s: missing column %s" % (name, layout.COLUMNS[name][-1]))


class AmbiguousNames(Case):
    """Names that would have the gates judge another item or room than the one the layout means."""

    def shared_number(self, moves):
        """A register holding a second, smaller item 1. The register reader refuses one, so it is built by hand."""
        d = self.folder(moves=moves, construction=[])
        reg = layouts.read_register(d)
        reg.equipment.append(dataclasses.replace(reg.equipment[1], number=1, name="stool", w=1.0, d=1.0))
        return d, reg

    def read_rooms(self, room, construction):
        """A register with one more room, `room`, beside the layout's `construction`. It is added by hand, since the
        register reader refuses a room given twice."""
        d = self.folder(moves=[], construction=construction)
        reg = layouts.read_register(d)
        reg.rooms.append(dataclasses.replace(reg.rooms[1], room=room,
                                             outline=[(44.0, 0.0), (50.0, 0.0), (50.0, 17.0), (44.0, 17.0)]))
        return d, reg

    def test_a_move_of_a_number_two_items_share(self):
        for row in (layouts.move(), layouts.gone(number="1"), layouts.move(number="01")):
            with self.subTest(action=row["action"], row=row["number"]):
                d, reg = self.shared_number([row])
                with self.assertRaises(layout.LayoutError) as e:
                    layouts.read(d, reg)
                self.assertIn("moves.csv row 2 column number", str(e.exception))
                self.assertIn("equipment.csv gives #1 more than once", str(e.exception))

    def test_a_shared_number_no_move_names(self):
        d, reg = self.shared_number([layouts.move(number="2")])
        self.assertEqual([m.number for m in layouts.read(d, reg).moves], [2])

    def test_a_partition_whose_half_is_already_a_room(self):
        for half, phase in (("BAY N", "2"), ("BAY S", "2"), ("BAY N", "0")):
            with self.subTest(half=half, phase=phase):
                d, reg = self.read_rooms(half, [layouts.partition(phase=phase)])
                with self.assertRaises(layout.LayoutError) as e:
                    layouts.read(d, reg)
                self.assertEqual(str(e.exception), "construction.csv row 2 column room: partitioning BAY would make "
                                                   "a room %s, which rooms.csv already has" % half)

    def test_a_room_named_like_a_half_of_a_room_left_whole(self):
        d, reg = self.read_rooms("BAY N", [])
        self.assertEqual(layouts.read(d, reg).construction, [])

    def test_a_room_id_rooms_csv_gives_twice(self):
        d, reg = self.read_rooms("BAY", [])
        with self.assertRaises(layout.LayoutError) as e:
            layouts.read(d, reg)
        self.assertEqual(str(e.exception), "rooms.csv: room BAY is given twice, so the room meant is not known")

    def test_a_room_named_as_the_corridor_or_the_exterior(self):
        for name in ("outside", "exterior"):
            with self.subTest(name=name):
                d, reg = self.read_rooms(name, [])
                with self.assertRaises(layout.LayoutError) as e:
                    layouts.read(d, reg)
                self.assertEqual(str(e.exception), "rooms.csv: room %s has the id openings.csv gives the corridor or "
                                                   "the exterior" % name)

    def test_an_opening_with_the_id_of_the_corridor(self):
        d = self.folder()
        layouts.table(d, "openings.csv", add=[layouts.door(id="corridor")])
        with self.assertRaises(layout.LayoutError) as e:
            layouts.read(d)
        self.assertEqual(str(e.exception), "openings.csv: opening corridor has the id the door paths give the corridor")

    def test_openings_to_the_corridor_and_the_exterior_still_read(self):
        d = self.folder()
        layouts.table(d, "openings.csv", add=[layouts.door(room_b="exterior")])
        self.assertEqual(len(layouts.read(d).moves), 2)


class Figures(Case):
    def test_blank_figures_are_to_be_determined(self):
        lay = layouts.read(self.folder())
        self.assertEqual(lay.ehs, dict.fromkeys(register.EHS_FIGURES))

    def test_a_figure_carries_the_authority_passed_in(self):
        d = self.folder()
        made_up.edit(d, "ehs.csv", EGRESS, value_ft="3.25", source="Safety Office letter 2030-01-15")
        figure = layouts.read(d).ehs["egress_lane_width"]
        self.assertEqual((figure.value, figure.basis, figure.source),
                         (3.25, "Safety Office", "Safety Office letter 2030-01-15"))
        self.assertEqual(layout.read_ehs_figures(d, made_up.AUTHORITY)["egress_lane_width"], figure)

    def test_a_bad_figure_row(self):
        for cells, col in (({"value_ft": "3.25"}, "source"),
                           ({"source": "letter"}, "value_ft"),
                           ({"value_ft": "0", "source": GIVEN}, "value_ft"),
                           ({"value_ft": "nan", "source": GIVEN}, "value_ft"),
                           ({"value_ft": "3", "source": "5 ft letter"}, "source"),
                           ({"figure": "aisle_width"}, "figure")):
            with self.subTest(cells=cells):
                d = self.folder()
                made_up.edit(d, "ehs.csv", EGRESS, **cells)
                self.refused_figure(d, "ehs.csv row 2 column " + col)

    def refused_figure(self, d, where):
        # read_ehs_figures alone: the register reader reads ehs.csv too and may stop first
        with self.assertRaises(layout.LayoutError) as e:
            layout.read_ehs_figures(d, made_up.AUTHORITY)
        self.assertIn(where, str(e.exception))

    def test_a_missing_figure(self):
        d = self.folder()
        made_up.write(d, "ehs.csv", made_up.TABLES["ehs.csv"][:EXIT_DEPTH])
        self.assertEqual(self.refused(d, "ehs.csv: no row for exit_front_depth"),
                         "ehs.csv: no row for exit_front_depth (leave its value blank while it is TBD, Safety Office)")

    def test_a_figure_given_twice(self):
        d = self.folder()
        rows = made_up.TABLES["ehs.csv"]
        made_up.write(d, "ehs.csv", rows + [rows[EGRESS]])
        self.refused(d, "ehs.csv row 5 column figure: egress_lane_width is given twice")

    def test_the_exit_depth_source_rule_holds_through_a_layout_read(self):
        for source in ("TBD (Safety Office)", "letter 2030-01-15", "Safety Office letter",
                       "Safety Office estimate 2030-01-15"):
            with self.subTest(source=source):
                d = self.folder()
                reg = layouts.read_register(d)
                made_up.edit(d, "ehs.csv", EXIT_DEPTH, value_ft="3.25", source=source)
                with self.assertRaises(layout.LayoutError) as e:
                    layouts.read(d, reg)
                self.assertIn("ehs.csv row 4 column source", str(e.exception))
        d = self.folder()
        made_up.edit(d, "ehs.csv", EXIT_DEPTH, value_ft="3.25", source="Safety Office letter 2030-01-15")
        self.assertEqual(layouts.read(d).ehs["exit_front_depth"].value, 3.25)


class PhaseStates(Case):
    def test_moves_and_construction_come_in_from_their_phase(self):
        _, _, s = self.states(self.folder())
        self.assertEqual([self.items(s[n])[1].room for n in layouts.PHASES], ["BAY", "STORE", "STORE", "STORE"])
        self.assertEqual([[c.id for c in s[n].construction] for n in layouts.PHASES],
                         [[], ["K-2"], ["K-1", "K-2"], ["K-1", "K-2", "K-3"]])
        self.assertEqual([[f.id for f in s[n].register.fixed] for n in layouts.PHASES],
                         [["B1", "H1"], ["B1", "H1", "K-2"], ["B1", "H1", "K-2"], ["B1", "H1", "K-2"]])
        bench = s[1].register.fixed[-1]
        self.assertEqual((bench.room, bench.x, bench.y, bench.w, bench.clear_side, bench.clear_depth.value),
                         ("STORE", 41.0, 3.0, 2.0, "W", 2.5))

    def test_moves_apply_in_phase_order_whatever_their_file_order(self):
        d = self.folder(moves=[layouts.move(phase="2", x_ft="40"), layouts.move(phase="1", x_ft="34")])
        _, _, s = self.states(d)
        self.assertEqual([self.items(s[n])[1].x for n in layouts.PHASES], [8.0, 34.0, 40.0, 40.0])

    def test_an_item_that_leaves(self):
        _, _, s = self.states(self.folder())
        self.assertEqual([2 in self.items(s[n]) for n in layouts.PHASES], [True, True, True, False])
        self.assertEqual([s[n].out for n in layouts.PHASES], [[], [], [], [2]])

    def test_a_move_after_an_item_left(self):
        d = self.folder(moves=[layouts.gone("1", "1"), layouts.move(phase="2")])
        reg = layouts.read_register(d)
        lay = layouts.read(d, reg)
        with self.assertRaisesRegex(layout.LayoutError, "#1 moves in Phase 2 after it has left the suite"):
            layout.state(reg, lay, 2)

    def test_a_measurement_in_the_register(self):
        d = self.folder()
        made_up.edit(d, "equipment.csv", 0, w_ft="6.2", footprint_basis="measured")
        _, _, s = self.states(d)
        self.assertEqual({self.items(s[n])[1].w for n in layouts.PHASES}, {6.2})

    def test_forming_a_state_changes_neither_the_register_nor_the_layout(self):
        d = self.folder()
        reg = layouts.read_register(d)
        lay = layouts.read(d, reg)
        before = copy.deepcopy((reg, lay))
        for n in layouts.PHASES:
            self.assertIsNot(layout.state(reg, lay, n).register, reg)
        self.assertEqual((reg, lay), before)

    def test_an_interim_item_stands_up_to_its_last_phase(self):
        for last, stands in (("2", [False, True, True, False]), ("1", [False, True, False, False])):
            with self.subTest(last=last):
                d = self.folder(construction=[layouts.built(until_phase=last)])
                _, _, s = self.states(d)
                self.assertEqual(["K-2" in [f.id for f in s[n].register.fixed] for n in layouts.PHASES], stands)
                self.assertEqual(["K-2" in [c.id for c in s[n].construction] for n in layouts.PHASES], stands)


class Partitions(Case):
    def test_a_partitioned_room_is_two_rooms_from_its_phase(self):
        _, _, s = self.states(self.folder())
        self.assertEqual([r.room for r in s[1].register.rooms], ["BAY", "STORE"])
        self.assertEqual(s[1].split, {})
        self.assertEqual(s[1].partition_conflicts, [])
        north, south, _ = s[2].register.rooms
        self.assertEqual((north.room, south.room), layout.halves("BAY"))
        self.assertEqual(s[2].split, {"BAY": ("BAY N", "BAY S")})
        self.assertEqual((layout.area(north.outline), layout.area(south.outline)), (31 * 5, 31 * 12))
        self.assertEqual((north.height.value, south.height.value), (11.0, 11.0))

    def test_items_fixed_items_and_openings_go_to_the_half_holding_their_centre(self):
        _, _, s = self.states(self.folder())
        self.assertEqual(self.items(s[2])[1].room, "STORE")
        self.assertEqual(self.items(s[0])[1].room, "BAY")
        self.assertEqual({f.id: f.room for f in s[2].register.fixed}, {"B1": "BAY N", "H1": "BAY N", "K-2": "STORE"})
        self.assertEqual({o.id: o.room_a for o in s[2].register.openings}, {"D1": "BAY S", "D2": "BAY S"})
        self.assertEqual(s[2].partition_conflicts, [])

    def test_a_move_naming_a_half_keeps_it(self):
        d = self.folder(moves=[layouts.move(phase="2", to_room="BAY N", x_ft="10", y_ft="15")])
        _, _, s = self.states(d)
        self.assertEqual(self.items(s[2])[1].room, "BAY N")

    def test_an_item_across_the_wall(self):
        for y, half in (("11.7", "BAY S"), ("12.3", "BAY N"), ("10.4", "BAY S")):
            with self.subTest(y=y):
                d = self.folder(moves=[], construction=[layouts.partition()])
                made_up.edit(d, "equipment.csv", 0, y_ft=y)
                _, _, s = self.states(d)
                self.assertEqual(self.items(s[2])[1].room, half)
                self.assertEqual(self.conflicts(s[2]), [("#1", "K-1", half)])

    def test_a_built_item_across_the_wall(self):
        d = self.folder(construction=[layouts.partition(), layouts.built(room="BAY S", phase="2", x_ft="12", y_ft="11.5")])
        _, _, s = self.states(d)
        self.assertEqual(self.conflicts(s[2]), [("K-2", "K-1", "BAY S")])

    def test_a_built_item_names_a_half_from_the_partitions_phase(self):
        d = self.folder(construction=[layouts.partition(), layouts.built(room="BAY", phase="2", x_ft="12", y_ft="3")])
        reg = layouts.read_register(d)
        lay = layouts.read(d, reg)
        with self.assertRaisesRegex(layout.LayoutError, "K-2 is in BAY in Phase 2, which has no room BAY"):
            layout.state(reg, lay, 2)

    def test_a_door_across_the_wall(self):
        d = self.folder(construction=[layouts.partition(y1="9", y2="9")])
        _, _, s = self.states(d)
        self.assertEqual(self.conflicts(s[2])[-2:], [("D1", "K-1", "BAY S"), ("D2", "K-1", "BAY S")])

    def test_an_early_move_naming_the_unsplit_room_goes_to_a_half(self):
        d = self.folder(moves=[layouts.move(to_room="BAY", x_ft="10", y_ft="15")])
        _, _, s = self.states(d)
        self.assertEqual([self.items(s[n])[1].room for n in layouts.PHASES], ["BAY", "BAY", "BAY N", "BAY N"])

    def test_a_move_to_a_room_the_phase_does_not_have(self):
        for phase, to_room, formed in (("2", "BAY", 2), ("1", "BAY N", 1)):
            with self.subTest(to_room=to_room):
                d = self.folder(moves=[layouts.move(phase=phase, to_room=to_room)])
                reg = layouts.read_register(d)
                lay = layouts.read(d, reg)
                with self.assertRaises(layout.LayoutError) as e:
                    layout.state(reg, lay, formed)
                self.assertEqual(str(e.exception), "#1 moves to %s in Phase %s, which has no room %s"
                                 % (to_room, phase, to_room))

    def test_a_built_item_in_a_room_partitioned_later(self):
        d = self.folder(construction=[layouts.partition(), layouts.built(room="BAY", x_ft="12", y_ft="3")])
        reg = layouts.read_register(d)
        lay = layouts.read(d, reg)
        self.assertEqual(layout.state(reg, lay, 1).register.fixed[-1].room, "BAY")
        with self.assertRaises(layout.LayoutError) as e:
            layout.state(reg, lay, 2)
        self.assertEqual(str(e.exception), "K-2 is in BAY in Phase 2, which has no room BAY")


class WallGeometry(Case):
    """What counts as reaching a partition's wall: BAY is cut at y = 12 ft by a 0.4 ft wall; item 1 is 6 x 3 ft."""

    def at(self, item=None, wall=None):
        """Phase 2 with item 1 edited by `item` and the wall by `wall`."""
        d = self.folder(moves=[], construction=[layouts.partition(**(wall or {}))])
        made_up.edit(d, "equipment.csv", 0, **(item or {}))
        return self.states(d)[2][2]

    def test_both_faces_of_the_wall(self):
        for y, hit in (("13.6", True), ("10.4", True), ("13.8", False), ("10.2", False),
                       ("13.7", False), ("10.3", False)):    # the last two only touch a face
            with self.subTest(y=y):
                self.assertEqual(bool(self.conflicts(self.at({"y_ft": y}))), hit)

    def test_a_centre_on_the_cut_goes_north(self):
        self.assertEqual(self.items(self.at({"y_ft": "12"}))[1].room, "BAY N")

    def test_a_wall_shorter_than_its_room_and_one_drawn_east_to_west(self):
        for x1, x2, x, hit in (("0", "10", "20", False), ("20", "31", "8", False),
                               ("31", "0", "8", True), ("31", "0", "20", True)):
            with self.subTest(x1=x1, x2=x2, x=x):
                s = self.at({"x_ft": x, "y_ft": "12"}, {"x1": x1, "x2": x2})
                self.assertEqual("#1" in [c.what for c in s.partition_conflicts], hit)

    def test_the_footprint_turns_with_the_item(self):
        for rot, hit in (("0", False), ("90", True)):
            with self.subTest(rot=rot):
                self.assertEqual(bool(self.conflicts(self.at({"y_ft": "14.5", "rot_deg": rot}))), hit)

    def test_a_built_items_depth_runs_along_y(self):
        for w, depth, hit in (("4", "1", False), ("1", "4", True)):
            with self.subTest(w=w, depth=depth):
                d = self.folder(moves=[], construction=[layouts.partition(), layouts.built(
                    room="BAY N", phase="2", x_ft="12", y_ft="13.5", w_ft=w, d_ft=depth)])
                self.assertEqual(bool(self.conflicts(self.states(d)[2][2])), hit)

    def test_the_split_room_as_an_openings_second_room(self):
        d = self.folder(moves=[], construction=[layouts.partition(y1="9", y2="9")])
        made_up.edit(d, "openings.csv", 0, room_a="STORE", room_b="BAY")
        s = self.states(d)[2][2]
        self.assertEqual((s.register.openings[0].room_a, s.register.openings[0].room_b), ("STORE", "BAY S"))
        self.assertIn(("D1", "K-1", "BAY S"), self.conflicts(s))

    def test_a_door_goes_by_its_middle_whichever_end_is_first(self):
        for y1, y2, half in (("10", "13", "BAY S"), ("13", "10", "BAY S"), ("11", "15", "BAY N"),
                             ("15", "11", "BAY N"), ("10", "14", "BAY N")):    # the last is centred on the cut
            with self.subTest(y1=y1, y2=y2):
                d = self.folder(moves=[], construction=[layouts.partition()])
                made_up.edit(d, "openings.csv", 1, y1=y1, y2=y2)
                s = self.states(d)[2][2]
                self.assertEqual(s.register.openings[1].room_a, half)
                self.assertIn(("D2", "K-1", half), self.conflicts(s))

    def test_only_the_partitioned_rooms_items_and_openings_conflict(self):
        d = self.folder(moves=[], construction=[layouts.partition(x2="44")])
        made_up.edit(d, "equipment.csv", 1, y_ft="12")    # in STORE, on the line of the wall
        self.assertEqual(self.conflicts(self.states(d)[2][2]), [])
        d = self.folder(moves=[], construction=[layouts.partition(x2="44")])
        made_up.edit(d, "openings.csv", 1, room_a="STORE", x1="44", x2="44", y1="10", y2="14")
        self.assertEqual(self.conflicts(self.states(d)[2][2]), [])

    def test_a_wall_of_the_least_length_and_one_drawn_either_way(self):
        for x1, x2 in (("31", "0"), ("0", "0.05"), ("2", "2.05")):
            with self.subTest(x1=x1, x2=x2):
                lay = layouts.read(self.folder(construction=[layouts.partition(x1=x1, x2=x2)]))
                self.assertEqual(lay.construction[0].position.value, ((float(x1), 12.0), (float(x2), 12.0)))
        self.refused(self.folder(construction=[layouts.partition(y2="11.5")]), "construction.csv row 2 column y2")

    def test_the_halves_keep_the_rooms_measurements(self):
        d = self.folder()
        made_up.edit(d, "rooms.csv", 0, head_height_ft="9", head_basis="measured", head_source="tape")
        reg, _, s = self.states(d)
        old = reg.room("BAY")
        for half in s[2].register.rooms[:2]:
            self.assertEqual((half.outline_dim, half.height, half.ceiling, half.head_height),
                             (old.outline_dim, old.height, old.ceiling, old.head_height))

    def test_a_slanted_side_wall_is_cut_where_the_partition_crosses(self):
        d = self.folder(moves=[], construction=[layouts.partition()])
        made_up.edit(d, "rooms.csv", 0, outline="0 0; 31 0; 14 17; 0 17")
        north, south = self.states(d)[2][2].register.rooms[:2]
        self.assertEqual(sorted(north.outline), [(0, 12), (0, 17), (14, 17), (19, 12)])
        self.assertEqual(sorted(south.outline), [(0, 0), (0, 12), (19, 12), (31, 0)])

    def test_the_area_of_a_clockwise_outline(self):
        self.assertEqual(layout.area([(0, 0), (0, 2), (3, 2), (3, 0)]), 6)


class ValuesCarried(Case):
    def test_a_move_naming_a_half_keeps_it_against_its_centre(self):
        d = self.folder(moves=[layouts.move(phase="2", to_room="BAY N", x_ft="10", y_ft="10")])
        _, _, s = self.states(d)
        self.assertEqual(self.items(s[2])[1].room, "BAY N")

    def test_a_turned_move_and_its_position(self):
        d = self.folder(moves=[layouts.move(rot_deg="90", position_basis="measured", position_source="tape 2",
                                            note="n")])
        _, lay, s = self.states(d)
        e = self.items(s[1])[1]
        self.assertEqual((e.rot, e.position.value, e.position.basis, e.position.source),
                         (90, (38.0, 13.0), "measured", "tape 2"))
        self.assertEqual(lay.moves[0].note, "n")

    def test_a_built_item_reaches_the_state_whole(self):
        d = self.folder(construction=[layouts.built_panel(z_ft="1")])
        _, lay, s = self.states(d)
        f = s[1].register.fixed[-1]
        self.assertEqual((f.id, f.kind, f.label, f.shape, f.w, f.d, f.h, f.z),
                         ("K-4", "fixed", "BB-9", "box", 2.0, 1.5, 3.5, 1.0))
        self.assertEqual(f.position, lay.construction[0].position)
        self.assertEqual(f.position.value, (41.0, 3.0))
        self.assertEqual(f.clear_width.value, 5.0)

    def test_a_move_needs_its_por_ref(self):
        self.refused(self.folder(moves=[layouts.move(por_ref="")]), "moves.csv row 2 column por_ref")

    def test_only_a_built_item_needs_a_label(self):
        d = self.folder(construction=[layouts.partition(label=""), layouts.utility(label="")])
        self.assertEqual([c.label for c in layouts.read(d).construction], ["", ""])

    def test_a_state_says_its_phase(self):
        _, _, s = self.states(self.folder())
        self.assertEqual([s[n].phase for n in layouts.PHASES], list(layouts.PHASES))
