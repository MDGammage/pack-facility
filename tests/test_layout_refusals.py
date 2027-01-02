"""What the layout reader refuses (change facility-refuse-broken-input), on made-up rooms."""
import unittest

from facility_pack import check_layout, layout, measure_list, register

from tests import layouts
from tests import rooms as made_up
from tests.test_layout import Case

BOX = ("x_ft", "y_ft", "w_ft", "d_ft", "h_ft", "z_ft")
LINE = ("x1", "y1", "x2", "y2", "thickness_ft")
PLACE = ("position_basis", "position_source")
ZONELESS = dict.fromkeys(("clear_side",) + register.ZONE_CELLS, "")


def blank(**row):
    """A built item with no clear zone, changed by `row`."""
    return layouts.built(**dict(ZONELESS, **row))


class UnusedCells(Case):
    def test_each_cell_a_construction_kind_does_not_use(self):
        for make, cols in ((layouts.partition, BOX), (blank, LINE), (layouts.utility, BOX + LINE + PLACE)):
            for col in cols:
                with self.subTest(kind=make().get("kind"), col=col):
                    self.refused(self.folder(construction=[make(**{col: "junk"})]),
                                 "construction.csv row 2 column %s:" % col)

    def test_each_cell_an_out_move_does_not_use(self):
        for col in ("to_room", "x_ft", "y_ft", "rot_deg") + PLACE:
            with self.subTest(col=col):
                self.refused(self.folder(moves=[dict(layouts.gone(), **{col: "0"})]),
                             "moves.csv row 2 column %s:" % col)

    def test_the_message_says_which_cell_makes_the_row_what_it_is(self):
        self.assertIn("the row's action", self.refused(
            self.folder(moves=[dict(layouts.gone(), x_ft="1")]), "moves.csv row 2 column x_ft:"))
        d = self.folder(construction=[])
        made_up.write(d, "construction.csv", [dict(blank(x1="1"), action="")],
                      layout.COLUMNS["construction.csv"] + ["action"])
        self.assertIn("the row's kind", self.refused(d, "construction.csv row 2 column x1:"))

    def test_a_built_item_typed_as_a_utility_fails_at_its_first_box_cell(self):
        for row in (layouts.built(kind="utility"), layouts.built_panel(kind="utility")):
            with self.subTest(label=row["label"]):
                self.refused(self.folder(construction=[row]), "construction.csv row 2 column x_ft:")

    def test_a_move_typed_as_out_fails_at_its_destination(self):
        self.refused(self.folder(moves=[layouts.move(action="out")]), "moves.csv row 2 column to_room:")

    def test_the_accepted_neighbours(self):
        d = self.folder(moves=[dict(layouts.gone(), to_room="   ", note="scrapped")], construction=[])
        made_up.write(d, "construction.csv",
                      [dict(layouts.partition(x_ft=" "), vendor="x"), blank(x1="  "),
                       layouts.utility(until_phase="3")],
                      layout.COLUMNS["construction.csv"] + ["vendor"])
        lay = layouts.read(d)
        self.assertEqual([c.until_phase for c in lay.construction], [None, None, 3])


class CollidingRows(Case):
    def test_a_second_move_of_one_item_in_one_phase(self):
        for number in ("1", "01", " 1 "):
            with self.subTest(number=number):
                d = self.folder(moves=[layouts.move(), layouts.move(number=number, x_ft="40")], construction=[])
                self.assertIn("#1 is moved twice in Phase 1", self.refused(d, "moves.csv row 3 column number:"))

    def test_moves_that_do_not_collide(self):
        d = self.folder(moves=[layouts.move(), layouts.gone("1", "1"), layouts.move(phase="2"),
                               layouts.move(number="2")], construction=[])
        self.assertEqual(len(layouts.read(d).moves), 4)

    def test_a_second_construction_row_of_one_id(self):
        for first, second in ((blank(), blank(phase="2")), (blank(), layouts.utility(id=" K-2 ")),
                              (layouts.partition(), layouts.utility(id="K-1"))):
            with self.subTest(first=first["kind"], second=second["kind"]):
                d = self.folder(construction=[first, second])
                self.assertIn("is given twice", self.refused(d, "construction.csv row 3 column id:"))

    def test_a_built_item_or_partition_with_a_fixed_items_id(self):
        for make in (blank, layouts.partition):
            for ident in ("B1", "H1", " H1 "):
                with self.subTest(kind=make()["kind"], id=ident):
                    d = self.folder(construction=[make(id=ident)])
                    self.assertIn("fixed.csv", self.refused(d, "construction.csv row 2 column id:"))

    def test_a_fixed_id_padded_in_a_register_built_by_hand(self):
        d = self.folder(construction=[blank(id="H1")])
        reg = layouts.read_register(d)
        reg.fixed[1].id = " H1 "
        with self.assertRaisesRegex(layout.LayoutError, "construction.csv row 2 column id:"):
            layouts.read(d, reg)

    def test_a_built_items_id_with_an_items_mark(self):
        for ident in ("#1", "#bench", " #9"):
            with self.subTest(id=ident):
                self.refused(self.folder(construction=[blank(id=ident)]), "construction.csv row 2 column id:")

    def test_ids_that_stay_accepted(self):
        d = self.folder(construction=[layouts.utility(id="H1"), layouts.utility(id="#1", phase="2"),
                                      layouts.partition(id="#2"), blank(id="h1")])
        self.assertEqual([c.id for c in layouts.read(d).construction], ["H1", "#1", "#2", "h1"])

    def test_a_second_partition_of_one_room(self):
        for phase in ("1", "2", "3"):
            with self.subTest(phase=phase):
                d = self.folder(construction=[layouts.partition(),
                                              layouts.partition(id="K-9", phase=phase, y1="5", y2="5")])
                self.refused(d, "construction.csv row 3 column room:")

    def test_a_partition_in_each_of_two_rooms(self):
        d = self.folder(construction=[layouts.partition(),
                                      layouts.partition(id="K-9", room="STORE", x1="31", x2="44")])
        self.assertEqual(len(layouts.read(d).construction), 2)


class PartitionOutsideItsRoom(Case):
    # BAY is 31 x 17 ft; the L has its notch north of y = 8 and east of x = 20
    L = "0 0; 31 0; 31 8; 20 8; 20 17; 0 17"
    SLANT = "0 0; 31 0; 14 17; 0 17"

    def wall(self, y, x1, x2, outline=None):
        d = self.folder(moves=[], construction=[layouts.partition(y1=str(y), y2=str(y), x1=str(x1), x2=str(x2))])
        if outline:
            made_up.edit(d, "rooms.csv", 0, outline=outline)
        return d

    def outside(self, y, x1, x2, outline=None):
        with self.subTest(y=y, x1=x1, x2=x2, outline=outline):
            d = self.wall(y, x1, x2, outline)
            self.assertIn("BAY", self.refused(d, "construction.csv row 2 column room:"))

    def stands(self, y, x1, x2, outline=None):
        with self.subTest(y=y, x1=x1, x2=x2, outline=outline):
            d = self.wall(y, x1, x2, outline)
            self.assertEqual(len(layouts.read(d).construction), 1)

    def test_beyond_the_room(self):
        self.outside(20, 0, 31)
        self.outside(-3, 0, 31)
        self.outside(12, 32, 40)
        self.outside(12, -9, -1)

    def test_along_a_wall(self):
        for y in (0, 17):
            self.outside(y, 0, 31)
            self.outside(y, -5, 36)
        self.outside(8, 20, 31, self.L)       # along the notch's south wall

    def test_in_the_notch(self):
        self.outside(12, 21, 30, self.L)
        self.outside(12, 20, 31, self.L)

    def test_a_wall_that_reaches_no_wall_of_the_room(self):
        self.stands(12, 5, 20)

    def test_the_band_is_round_at_a_corner_of_the_notch(self):
        # 0.006 ft south of the corner at (20, 8): within 0.01 ft of the corner itself from x = 19.992
        self.outside(7.994, 19.985, 31, self.L)
        self.stands(7.994, 19.975, 31, self.L)

    def test_across_the_notch_or_past_a_side_wall(self):
        self.stands(12, 10, 30, self.L)
        self.stands(12, -5, 36)
        self.stands(12, 30, 36)
        self.stands(12, 31, 0)

    def test_a_slanted_wall(self):
        self.outside(12, 20, 31, self.SLANT)     # the slant is at x = 19 here
        self.stands(12, 18, 31, self.SLANT)

    def test_either_side_of_the_tolerance(self):
        # from a side wall: the piece inside must be longer than 0.01 ft past the 0.01 ft band
        self.stands(12, 30.975, 36)
        self.stands(12, 0, 0.05)
        self.outside(12, 30.981, 36)
        self.outside(12, 30.99, 36)
        # from the north and south walls
        self.stands(16.98, 0, 31)
        self.stands(0.02, 0, 31)
        for y in ("16.99", "0.01", "16.995", "17.01"):
            self.outside(y, 0, 31)

    def test_a_corner_whose_round_band_reaches_past_the_wall_beside_it(self):
        # found by fuzzing: at the corner (1, 1) the band round the point reaches further than the band along the wall
        self.assertFalse(layout._stands_in(((0.998, 1.005), (1.01, 1.005)), [(0, 0), (1, 1), (0, 1), (3, 2)]))

    def test_a_repeated_or_closing_point_changes_nothing(self):
        closed = "0 0; 31 0; 31 0; 31 17; 0 17; 0 0"
        self.stands(12, 0, 31, closed)
        self.outside(20, 0, 31, closed)


class SuperscriptIds(Case):
    def test_an_id_with_a_superscript_is_ranked_as_text(self):
        self.assertEqual(check_layout._natural("K\u00b2"), (1, 0, "K\u00b2"))
        d = self.folder(construction=[layouts.partition(), 
                                      layouts.built(id="K\u00b2", room="BAY S", phase="2", x_ft="12", y_ft="11.5")])
        reg = layouts.read_register(d)
        lay = layouts.read(d, reg)
        ranked = {m.what for report in check_layout.phases(reg, lay) for m in report.measure}
        self.assertIn("K\u00b2 position", ranked)
        self.assertTrue(measure_list.collect(reg, lay))


if __name__ == "__main__":
    unittest.main()
