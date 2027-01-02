"""The register reader (spec facility-register), on made-up rooms."""
import math
import os
import types
import unittest

from facility_pack import register

from tests import rooms as made_up

NOT_A_SIZE = ("0", "-1", "nan", "inf", "-inf", "0.0499")
NOT_A_LIMIT = (math.nan, math.inf, -math.inf, 0, -1.0, True, False, None, "4", 10 ** 400)


class Reading(unittest.TestCase):
    def setUp(self):
        self.d = made_up.folder(self)

    def read(self, folder=None, **changed):
        args = {"rooms": made_up.ROOMS, "panel": made_up.PANEL, "needs_zone": made_up.needs_zone,
                "authority": made_up.AUTHORITY, "head_rule": made_up.HEAD_RULE}
        args.update(changed)
        return register.read_register(folder or self.d, **args)

    def refused(self, where, **changed):
        """The read raises the register's error, and its message names `where`."""
        with self.assertRaises(register.RegisterError) as e:
            self.read(**changed)
        self.assertIn(where, str(e.exception))
        return str(e.exception)


class Valid(Reading):
    def test_an_installation_space_and_an_exterior_door(self):
        made_up.edit(self.d, "equipment.csv", 0, install_w_ft="7", install_d_ft="4.5", install_basis="spec",
                     install_source="maker")
        made_up.edit(self.d, "openings.csv", 1, room_b="exterior")
        reg = self.read()
        self.assertEqual(reg.equipment[0].install.value, (7.0, 4.5))
        self.assertEqual(reg.openings[1].room_b, "exterior")

    def test_reads_every_table(self):
        reg = self.read()
        self.assertEqual([r.room for r in reg.rooms], ["BAY", "STORE"])
        self.assertEqual(reg.room("STORE").outline[1], (44.0, 0.0))
        self.assertEqual([o.id for o in reg.openings], ["D1", "D2"])
        self.assertEqual([o.exit for o in reg.openings], [False, True])
        lathe, drum = reg.equipment
        self.assertEqual((lathe.number, lathe.extent()), (1, (6.0, 3.0)))
        self.assertEqual((drum.rot, drum.footprint.basis), (90, "estimated"))
        board, reel = reg.fixed
        self.assertEqual((board.clear_side, board.clear_depth.value, board.clear_width.value), ("S", 4.5, 5.0))
        self.assertEqual((reel.clear_side, reel.clear_depth, reel.clear_width), ("", None, None))
        self.assertEqual(reg.corridor_width.value, 7.0)
        self.assertIsNone(reg.panel_working_width)

    def test_the_authority_figure_carries_the_name_passed_in(self):
        made_up.edit(self.d, "ehs.csv", 1, value_ft="4.25", source="Safety Office letter 2030-01-15")
        figure = self.read().panel_working_width
        self.assertEqual((figure.value, figure.basis, figure.source),
                         (4.25, "Safety Office", "Safety Office letter 2030-01-15"))

    def test_the_smallest_size_and_a_zero_height_above_the_floor_are_read(self):
        made_up.edit(self.d, "equipment.csv", 0, w_ft="0.05")
        made_up.edit(self.d, "fixed.csv", 1, z_ft="0")
        reg = self.read()
        self.assertEqual((reg.equipment[0].w, reg.fixed[1].z), (0.05, 0.0))

    def test_rooms_may_be_a_list(self):
        self.assertEqual(len(self.read(rooms=list(made_up.ROOMS)).rooms), 2)


class RequiredArguments(Reading):
    def test_every_argument_is_required(self):
        args = {"rooms": made_up.ROOMS, "panel": made_up.PANEL, "needs_zone": made_up.needs_zone,
                "authority": made_up.AUTHORITY, "head_rule": made_up.HEAD_RULE}
        for left_out in args:
            with self.subTest(left_out=left_out), self.assertRaisesRegex(TypeError, left_out):
                register.read_register(self.d, **{k: v for k, v in args.items() if k != left_out})

    def test_a_room_the_caller_did_not_allow(self):
        self.refused("rooms.csv row 3 column room", rooms=("BAY",))


class Guards(Reading):
    """An argument that would switch a check off is refused, and before any file is read."""

    def guarded(self, **changed):
        with self.assertRaises(ValueError) as e:
            self.read(folder=os.path.join(self.d, "no such folder"), **changed)
        # RegisterError is a ValueError too: the guard's own is the plain one
        self.assertIs(type(e.exception), ValueError)

    def test_panel_limits(self):
        for field in ("depth_ft", "width_ft"):
            for value in NOT_A_LIMIT:
                with self.subTest(field=field, value=str(value)[:20]):
                    self.guarded(panel=made_up.PANEL._replace(**{field: value}))

    def test_allowed_rooms(self):
        for value in ("BAY STORE", "", (), [], ("BAY", ""), ("BAY", "  "), ("BAY", None), (1,), None,
                      {"BAY", "STORE"}):
            with self.subTest(value=value):
                self.guarded(rooms=value)

    def test_authority_name(self):
        for value in ("", "   ", None, 7):
            with self.subTest(value=value):
                self.guarded(authority=made_up.AUTHORITY._replace(name=value))

    def test_authority_name_of_the_width_reader(self):
        made_up.edit(self.d, "ehs.csv", 1, value_ft="4.25", source="letter")
        for value in ("", "   ", None):
            with self.subTest(value=value), self.assertRaises(ValueError) as e:
                register.read_panel_width(self.d, made_up.AUTHORITY._replace(name=value))
            self.assertIs(type(e.exception), ValueError)

    def test_a_missing_or_misshapen_panel(self):
        partial = types.SimpleNamespace(depth_ft=made_up.PANEL.depth_ft, section=made_up.PANEL.section)
        for panel in (None, object(), partial):
            with self.subTest(panel=panel):
                self.guarded(panel=panel)

    def test_a_missing_or_misshapen_authority(self):
        for authority in (None, object(), "Safety Office"):
            with self.subTest(authority=authority):
                self.guarded(authority=authority)
                with self.assertRaises(ValueError):
                    register.read_panel_width(self.d, authority)

    def test_a_classification_with_no_answer(self):
        for answer in (None, 0, 1, "", "yes"):
            for asked in ("breaker board", "hose reel"):    # a filled clear side, and a blank one
                def needs_zone(kind, label):
                    return answer if kind == asked else made_up.needs_zone(kind, label)

                with self.subTest(answer=answer, kind=asked), self.assertRaises(ValueError) as e:
                    self.read(needs_zone=needs_zone)
                self.assertIs(type(e.exception), ValueError)


class Sizes(Reading):
    """F3: a size, width or depth that is not finite and above 0."""

    def cells(self):
        return (("rooms.csv", 0, "height_ft"), ("openings.csv", 0, "clear_width_ft"), ("equipment.csv", 0, "w_ft"),
                ("equipment.csv", 0, "d_ft"), ("equipment.csv", 0, "h_ft"), ("fixed.csv", 0, "w_ft"),
                ("fixed.csv", 0, "d_ft"), ("fixed.csv", 0, "h_ft"), ("fixed.csv", 0, "clear_depth_ft"),
                ("fixed.csv", 0, "clear_width_ft"))

    def test_sizes_and_depths(self):
        for name, row, col in self.cells():
            for value in NOT_A_SIZE:
                with self.subTest(file=name, column=col, value=value):
                    d = made_up.folder(self)
                    made_up.edit(d, name, row, **{col: value})
                    self.refused("%s row %d column %s" % (name, row + 2, col), folder=d)

    def test_optional_and_authority_sizes(self):
        extra = (("rooms.csv", 0, "head_height_ft", {"head_basis": "measured", "head_source": "tape"}),
                 ("openings.csv", 0, "height_ft", {"height_basis": "measured", "height_source": "tape"}),
                 ("equipment.csv", 0, "install_w_ft",
                  {"install_d_ft": "4", "install_basis": "spec", "install_source": "maker"}),
                 ("corridor.csv", 0, "value_ft", {}),
                 ("ehs.csv", 1, "value_ft", {"source": "Safety Office letter 2030-01-15"}))
        for name, row, col, with_it in extra:
            for value in NOT_A_SIZE:
                with self.subTest(file=name, column=col, value=value):
                    d = made_up.folder(self)
                    made_up.edit(d, name, row, **{col: value}, **with_it)
                    self.refused("%s row %d column %s" % (name, row + 2, col), folder=d)

    def test_positions_must_be_finite_numbers(self):
        cells = (("openings.csv", ("x1", "y1", "x2", "y2")), ("equipment.csv", ("x_ft", "y_ft", "rot_deg")),
                 ("fixed.csv", ("x_ft", "y_ft", "z_ft")))
        for name, cols in cells:
            for col in cols:
                for value in ("nan", "inf", "abc"):
                    with self.subTest(file=name, column=col, value=value):
                        d = made_up.folder(self)
                        made_up.edit(d, name, 0, **{col: value})
                        self.refused("%s row 2 column %s" % (name, col), folder=d)

    def test_a_depth_on_an_item_that_is_not_a_panel(self):
        for value in NOT_A_SIZE:
            with self.subTest(value=value):
                d = made_up.folder(self)
                made_up.edit(d, "fixed.csv", 1, clear_side="S", clear_depth_ft=value, clear_basis="spec",
                             clear_source="maker")
                self.refused("fixed.csv row 3 column clear_depth_ft", folder=d)

    def test_an_outline_that_is_not_three_points(self):
        for outline in ("0 0; 31 0", "0 0; 31 0; 31 17 4", "0 0; 31; 31 17", "0 0; a 0; 31 17"):
            with self.subTest(outline=outline):
                d = made_up.folder(self)
                made_up.edit(d, "rooms.csv", 0, outline=outline)
                self.refused("rooms.csv row 2 column outline", folder=d)

    def test_outline_points_must_be_finite(self):
        made_up.edit(self.d, "rooms.csv", 0, outline="0 0; nan 0; 31 17")
        self.refused("rooms.csv row 2 column outline")

    def test_a_body_below_the_floor(self):
        made_up.edit(self.d, "fixed.csv", 1, z_ft="-0.001")
        self.refused("fixed.csv row 3 column z_ft")

    def test_a_head_above_the_ceiling(self):
        made_up.edit(self.d, "rooms.csv", 0, head_height_ft="12", head_basis="measured", head_source="tape")
        self.assertIn(made_up.HEAD_RULE, self.refused("head_height_ft"))


class Panels(Reading):
    """F4: a panel keeps its clear zone."""

    BLANK = {"clear_side": "", "clear_depth_ft": "", "clear_basis": "", "clear_source": "", "clear_width_ft": "",
             "clear_width_basis": "", "clear_width_source": ""}

    def test_a_panel_with_no_zone_at_all(self):
        made_up.edit(self.d, "fixed.csv", 0, **self.BLANK)
        self.assertIn(made_up.PANEL.section, self.refused("fixed.csv row 2 column clear_side"))

    def test_a_blank_side_with_a_zone_cell_filled(self):
        for col in ("clear_depth_ft", "clear_basis", "clear_source", "clear_width_ft", "clear_width_basis",
                    "clear_width_source"):
            with self.subTest(column=col):
                d = made_up.folder(self)
                made_up.edit(d, "fixed.csv", 1, **{col: "5"})
                self.refused("fixed.csv row 3 column clear_side", folder=d)

    def test_a_panel_zone_below_the_rules(self):
        # each value is below its own limit only: 3.75 ft is a wide enough width, 3.25 ft is neither
        for col, value, least in (("clear_depth_ft", "3.75", "at least 4 ft (48 in., the test rule, part 9)"),
                                  ("clear_width_ft", "3.25", "at least 3.5 ft (42 in.)")):
            with self.subTest(column=col):
                d = made_up.folder(self)
                made_up.edit(d, "fixed.csv", 0, **{col: value})
                self.assertIn(least, self.refused("fixed.csv row 2 column %s" % col, folder=d))

    def test_a_panel_zone_exactly_at_the_rules(self):
        made_up.edit(self.d, "fixed.csv", 0, clear_depth_ft="4", clear_width_ft="3.5")
        board = self.read().fixed[0]
        self.assertEqual((board.clear_depth.value, board.clear_width.value), (4.0, 3.5))

    def test_a_panel_with_no_width(self):
        made_up.edit(self.d, "fixed.csv", 0, clear_width_ft="")
        self.refused("fixed.csv row 2 column clear_width_ft")

    def test_only_a_panel_has_a_width(self):
        for col, value in (("clear_width_ft", "4"), ("clear_width_basis", "spec"), ("clear_width_source", "maker")):
            with self.subTest(column=col):
                d = made_up.folder(self)
                made_up.edit(d, "fixed.csv", 1, clear_side="S", clear_depth_ft="2", clear_basis="spec",
                             clear_source="maker", **{col: value})
                self.refused("fixed.csv row 3 column %s" % col, folder=d)


class Malformed(Reading):
    def test_a_missing_column(self):
        for name, table in made_up.TABLES.items():
            for dropped in table[0]:
                with self.subTest(file=name, column=dropped):
                    d = made_up.folder(self)
                    made_up.write(d, name, table, [c for c in table[0] if c != dropped])
                    self.refused("%s: missing column %s" % (name, dropped), folder=d)

    def test_a_value_outside_its_set(self):
        for name, col, value in (("rooms.csv", "height_basis", "guessed"), ("openings.csv", "kind", "hatch"),
                                 ("openings.csv", "exit", "maybe"), ("openings.csv", "room_a", "outside"),
                                 ("equipment.csv", "shape", "star"), ("equipment.csv", "rot_deg", "45"),
                                 ("equipment.csv", "number", "1a"), ("fixed.csv", "clear_side", "up"),
                                 ("fixed.csv", "room", "ANNEX"), ("fixed.csv", "shape", "star"),
                                 ("equipment.csv", "room", "ANNEX"), ("equipment.csv", "rot_deg", "180"),
                                 ("openings.csv", "room_b", "ANNEX")):
            with self.subTest(file=name, column=col):
                d = made_up.folder(self)
                made_up.edit(d, name, 0, **{col: value})
                self.refused("%s row 2 column %s" % (name, col), folder=d)

    def test_a_repeated_opening_id(self):
        made_up.edit(self.d, "openings.csv", 1, id="D1")
        self.refused("openings.csv row 3 column id")

    def test_a_repeated_figure(self):
        made_up.edit(self.d, "ehs.csv", 0, figure="panel_working_width")
        self.refused("ehs.csv row 3 column figure")
        made_up.write(self.d, "ehs.csv", made_up.TABLES["ehs.csv"])
        made_up.write(self.d, "corridor.csv", made_up.TABLES["corridor.csv"] * 2)
        self.refused("corridor.csv row 3 column figure")

    def test_a_misspelled_figure_that_carries_something(self):
        for carried in ({"value_ft": "5"}, {"source": "letter"}):
            with self.subTest(carried=carried):
                d = made_up.folder(self)
                made_up.edit(d, "ehs.csv", 1, figure="panel_width", **carried)
                self.refused("ehs.csv row 3 column figure", folder=d)

    def test_a_corridor_file_without_its_figure(self):
        made_up.edit(self.d, "corridor.csv", 0, figure="corridor_widht")
        self.refused("corridor.csv row 2 column figure")
        made_up.write(self.d, "corridor.csv", [], list(made_up.TABLES["corridor.csv"][0]))
        self.refused("corridor.csv: no row")

    def test_an_authority_figure_with_half_its_cells(self):
        made_up.edit(self.d, "ehs.csv", 1, source="letter")
        self.refused("ehs.csv row 3 column value_ft")
        made_up.edit(self.d, "ehs.csv", 1, value_ft="5")
        self.refused("ehs.csv row 3 column source")

    def test_more_cells_than_the_header(self):
        with open(os.path.join(self.d, "ehs.csv"), "w", encoding="utf-8") as f:
            f.write("figure,value_ft,source,por_ref,note\npanel_working_width,5,letter,,a note,and more\n")
        self.refused("ehs.csv row 2 column note")

    def test_half_of_an_optional_value(self):
        for name, cell, where in (("rooms.csv", "head_basis", "rooms.csv row 2 column head_height_ft"),
                                  ("openings.csv", "height_source", "openings.csv row 2 column height_ft"),
                                  ("equipment.csv", "install_basis", "equipment.csv row 2 column install_w_ft"),
                                  ("equipment.csv", "install_w_ft", "equipment.csv row 2 column install_d_ft"),
                                  ("equipment.csv", "install_d_ft", "equipment.csv row 2 column install_w_ft")):
            with self.subTest(file=name, filled=cell):
                d = made_up.folder(self)
                made_up.edit(d, name, 0, **{cell: "measured" if cell.endswith("basis") else "5"})
                self.refused(where, folder=d)

    def test_a_decimal_comma(self):
        made_up.edit(self.d, "ehs.csv", 1, value_ft="3", source="5")
        self.assertIn(made_up.AUTHORITY.code_example, self.refused("ehs.csv row 3 column source"))


class ExitDepthSource(unittest.TestCase):
    """`_Row.ehs_figure` holds a figure's source to the authority's attribution."""

    def figure(self, source):
        row = {"figure": "exit_front_depth", "value_ft": "6", "source": source}
        return register._Row("ehs.csv", 4, row).ehs_figure(made_up.AUTHORITY)

    def test_the_authority_with_a_full_date(self):
        dim = self.figure("Safety Office letter 2030-01-15")
        self.assertEqual((dim.value, dim.basis), (6.0, "Safety Office"))

    def test_anything_less_is_refused(self):
        for source in ("a visitor 2030-01-15", "Safety Office letter", "Safety Office 2030-02-30",
                       "Safety Officer 2030-01-15", "Safety Office 2030-01-15, TBD",
                       "letter from Safety Office 2030-01-15",
                       "Safety Office estimate 2030-01-15", "Safety Office assumption 2030-01-15"):
            with self.subTest(source=source), self.assertRaises(register.RegisterError) as e:
                self.figure(source)
            self.assertIn("ehs.csv row 4 column source", str(e.exception))
            self.assertIn("e.g. " + made_up.AUTHORITY.attribution_example, str(e.exception))


if __name__ == "__main__":
    unittest.main()
