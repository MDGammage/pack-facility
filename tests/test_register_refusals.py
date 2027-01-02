"""What the register reader and the fit check refuse (change facility-refuse-broken-input), on made-up rooms."""
import unittest

from facility_pack import check_fit, layout, measure_list, register

from tests import layouts
from tests import rooms as made_up
from tests.test_check_fit import equipment, fixed, room
from tests.test_register import Reading

GIVEN = "Safety Office letter 2030-01-15"


def again(name, row, **cells):
    """The made-up table `name` with its row number `row` once more at the end, changed by `cells`."""
    return made_up.TABLES[name] + [dict(made_up.TABLES[name][row], **cells)]


class RepeatedRows(Reading):
    def test_a_second_row_of_one_room(self):
        for again_as in ("BAY", " BAY "):
            with self.subTest(room=again_as):
                made_up.write(self.d, "rooms.csv", again("rooms.csv", 0, room=again_as))
                self.assertIn("BAY is given twice", self.refused("rooms.csv row 4 column room"))

    def test_a_second_item_of_one_number(self):
        for number in ("1", "01", " 1 ", "١"):        # the last is the Arabic-Indic digit one
            with self.subTest(number=number):
                made_up.write(self.d, "equipment.csv", again("equipment.csv", 1, number=number))
                self.assertIn("#1 is given twice", self.refused("equipment.csv row 4 column number"))

    def test_a_second_fixed_item_of_one_id(self):
        for fid in ("B1", " B1 "):
            with self.subTest(id=fid):
                made_up.write(self.d, "fixed.csv", again("fixed.csv", 1, id=fid))
                self.assertIn("B1 is given twice", self.refused("fixed.csv row 4 column id"))

    def test_ids_that_differ_are_read(self):
        made_up.write(self.d, "fixed.csv", again("fixed.csv", 1, id="b1"))
        made_up.write(self.d, "equipment.csv", again("equipment.csv", 1, number="10"))
        reg = self.read()
        self.assertEqual([f.id for f in reg.fixed], ["B1", "H1", "b1"])
        self.assertEqual([e.number for e in reg.equipment], [1, 2, 10])

    def test_a_fixed_item_with_an_items_mark(self):
        for fid in ("#1", "#cabinet", " #9"):
            with self.subTest(id=fid):
                made_up.edit(self.d, "fixed.csv", 1, id=fid)
                self.refused("fixed.csv row 3 column id")

    def test_a_number_sign_inside_a_fixed_id_is_read(self):
        made_up.edit(self.d, "fixed.csv", 1, id="H#1")
        self.assertEqual(self.read().fixed[1].id, "H#1")

    def test_a_number_no_integer_can_be_read_from(self):
        for number in ("²", "①", "1²"):
            with self.subTest(number=number):
                made_up.edit(self.d, "equipment.csv", 0, number=number)
                self.assertIn("not a whole number", self.refused("equipment.csv row 2 column number"))


class NoSize(Reading):
    def outline(self, text):
        """The made-up register with BAY's outline `text` and nothing that has to stand in it."""
        made_up.edit(self.d, "rooms.csv", 0, outline=text)

    def test_outlines_that_enclose_nothing(self):
        for text in ("0 0; 10 0; 20 0", "0 0; 10 10; 20 20", "5 5; 5 5; 5 5", "0 0; 31 0; 0 0",
                     "0 0; 31 0; 31 0.04; 0 0.04", "0 0; 31 0; 31 0.05; 0 0.05",      # 0.05 wide: the diagonal is longer
                     "0 0; 10 0; 5 0.099", "0 0; 5 0.099; 10 0",
                     "5 0.099; 0 0; 10 0",                   # the longest distance is not from the first point
                     "0 0; 1e200 1e200; 2e200 2e200",        # the products overflow
                     "0 0; 10 10; 0 10; 10 0"):              # crosses itself: the two halves' areas cancel
            with self.subTest(outline=text):
                self.outline(text)
                self.assertIn("no size", self.refused("rooms.csv row 2 column outline"))

    def test_outlines_at_the_smallest_size_are_read(self):
        # area over the longest distance is 0.05 for the triangle, far from the origin too, either way round
        for text in ("0 0; 10 0; 5 0.1", "0 0; 5 0.1; 10 0",
                     "1000.1 2000.2; 1010.1 2000.2; 1005.1 2000.3",
                     "0 0; 31 0; 31 0.051; 0 0.051",
                     "100000000.1 200000000.2; 100000031.1 200000000.2; 100000031.1 200000000.26; "
                     "100000000.1 200000000.26",             # area from the first point keeps its digits
                     "0 0; 31 0; 31 17; 0 17; 0 0",                       # a closing point
                     "0 0; 31 0; 31 0; 31 17; 0 17"):                     # a repeated point
            with self.subTest(outline=text):
                self.outline(text)
                self.assertEqual(len(self.read().rooms[0].outline), len(text.split(";")))

    def test_an_opening_with_no_length(self):
        for x2, y2 in (("31", "6"), ("31", "6.049"), ("31.03", "6.039"), ("31", "6.049996")):
            with self.subTest(end=(x2, y2)):
                made_up.edit(self.d, "openings.csv", 0, x2=x2, y2=y2)
                self.assertIn("no size", self.refused("openings.csv row 2 column x2"))

    def test_an_opening_at_the_smallest_length_is_read(self):
        for x2, y2 in (("31", "6.05"), ("31", "5.95"), ("31.03", "6.04"), ("31", "6.0499999")):
            with self.subTest(end=(x2, y2)):
                made_up.edit(self.d, "openings.csv", 0, x2=x2, y2=y2)
                self.assertEqual(self.read().openings[0].p2, (float(x2), float(y2)))


class Attribution(Reading):
    """The panel working width through the register read, the egress lane width through the layout read."""

    BAD = ("TBD", "letter", "letter 2030-01-15", "Safety Office letter", "Safety Office 2030-02-30",
           "Safety Officer 2030-01-15", "TBD (Safety Office) 2030-01-15", "Safety Office estimate 2030-01-15",
           "Safety Office assumption 2030-01-15", "Safety Office 2030-01-15, tbd")

    def test_a_panel_width_that_is_not_the_authoritys(self):
        for source in self.BAD:
            with self.subTest(source=source):
                made_up.edit(self.d, "ehs.csv", 1, value_ft="5", source=source)
                for read in (self.read, lambda: register.read_panel_width(self.d, made_up.AUTHORITY)):
                    with self.assertRaises(register.RegisterError) as e:
                        read()
                    message = str(e.exception)
                    self.assertIn("ehs.csv row 3 column source", message)
                    self.assertIn("does not attribute panel_working_width to Safety Office", message)
                    self.assertIn("e.g. " + made_up.AUTHORITY.attribution_example, message)

    def test_an_egress_width_that_is_not_the_authoritys(self):
        d = layouts.folder(self)
        reg = layouts.read_register(d)
        for source in self.BAD:
            with self.subTest(source=source):
                made_up.edit(d, "ehs.csv", 0, value_ft="3.25", source=source)
                with self.assertRaises(layout.LayoutError) as e:
                    layouts.read(d, reg)
                message = str(e.exception)
                self.assertIn("ehs.csv row 2 column source", message)
                self.assertIn("does not attribute egress_lane_width to Safety Office", message)

    def test_the_register_read_leaves_the_egress_width_to_the_layout_read(self):
        made_up.edit(self.d, "ehs.csv", 0, value_ft="3.25", source="TBD")
        self.assertIsNone(self.read().panel_working_width)

    def test_attributed_widths_are_read(self):
        d = layouts.folder(self)
        rows = [dict(r) for r in made_up.TABLES["ehs.csv"]]
        rows[0].update(value_ft="3.25", source=GIVEN)
        rows[1].update(value_ft="5", source=GIVEN)
        made_up.write(d, "ehs.csv", rows)
        reg = layouts.read_register(d)
        self.assertEqual(reg.panel_working_width.value, 5.0)
        self.assertEqual(layouts.read(d, reg).ehs["egress_lane_width"].value, 3.25)

    def test_a_decimal_comma_is_told_how_to_give_a_source(self):
        made_up.edit(self.d, "ehs.csv", 1, value_ft="3", source="5")
        message = self.refused("ehs.csv row 3 column source")
        self.assertIn("decimal comma", message)
        self.assertIn("begin the source with Safety Office", message)
        self.assertIn(made_up.AUTHORITY.attribution_example, message)


class ByHand(unittest.TestCase):
    """A register no reader made: the fit check refuses the ids that would lose or swap a value."""

    CASES = (
        ("rooms.csv: room A is given twice", {"rooms": [room("A"), room("A")]}),
        ("rooms.csv: room A is given twice", {"rooms": [room("A"), room(" A ")]}),
        ("equipment.csv: item #1 is given twice", {"equipment": [equipment(1, 5, 5), equipment(1, 10, 5)]}),
        ("fixed.csv: id F1 is given twice", {"fixed": [fixed("F1", 20, 5), fixed("F1", 25, 5)]}),
        ("fixed.csv: id F1 is given twice", {"fixed": [fixed("F1", 20, 5, z=3.0), fixed(" F1 ", 25, 5, z=3.0)]}),
        ("fixed.csv: id #1 begins with #", {"fixed": [fixed("#1", 20, 5)]}),
        ("fixed.csv: id  #x begins with #", {"fixed": [fixed(" #x", 20, 5, z=3.0)]}),
    )

    def register(self, rooms=None, equipment=(), fixed=()):
        return register.Register(rooms or [room("A")], [], list(equipment), list(fixed))

    def refused(self, call, said):
        with self.assertRaises(register.RegisterError) as e:
            call()
        self.assertIn(said, str(e.exception))

    def test_the_check_returns_no_finding(self):
        for said, parts in self.CASES:
            with self.subTest(said=said, parts=list(parts)):
                self.refused(lambda: check_fit.check(self.register(**parts)), said)

    def test_no_value_is_collected(self):
        d = layouts.folder(self)
        lay = layouts.read(d)
        for said, parts in self.CASES:
            with self.subTest(said=said, parts=list(parts)):
                self.refused(lambda: measure_list.collect(self.register(**parts), lay), said)

    def test_an_id_that_is_not_text_is_still_checked(self):
        item = fixed("F1", 20, 5)
        item.id = 5
        self.assertEqual(check_fit.check(self.register(fixed=[item]))[0], [])

    def test_ids_that_name_one_row_each_are_checked(self):
        reg = self.register(equipment=[equipment(1, 5, 5), equipment(11, 10, 5)],
                            fixed=[fixed("1", 20, 5), fixed("F#1", 25, 5)])
        self.assertEqual(check_fit.check(reg)[0], [])


if __name__ == "__main__":
    unittest.main()
