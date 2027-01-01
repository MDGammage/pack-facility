"""The plan geometry of clear zones (spec fit-check), on made-up items."""
import unittest

from facility_pack import zones
from facility_pack.register import Dim, Fixed


def item(side="S", w=6.0, d=2.0, width=None, depth=3.0):
    """A fixed item centred at (10, 8). `width` is a panel's clear_width_ft; None makes an item that is not a panel."""
    return Fixed("P1", "breaker board", "", "BAY", "box", 10.0, 8.0, w, d, 6.0, 0.0,
                 Dim((10.0, 8.0), "estimated", "sketch"), side, Dim(depth, "spec", "maker"),
                 None if width is None else Dim(width, "spec", "row"))


def figure(value):
    return Dim(value, "Safety Office", "Safety Office letter 2030-01-15")


class Inside(unittest.TestCase):
    SQUARE = [(0, 0), (4, 0), (4, 4), (0, 4)]

    def test_a_point_in_and_out_of_a_room(self):
        self.assertTrue(zones._inside((2, 2), self.SQUARE))
        for point in ((5, 2), (-1, 2), (2, 5), (2, -1)):
            with self.subTest(point=point):
                self.assertFalse(zones._inside(point, self.SQUARE))


class Widths(unittest.TestCase):
    def test_the_face_is_the_side_along_the_wall(self):
        for side, width in (("N", 6.0), ("S", 6.0), ("E", 2.0), ("W", 2.0)):
            with self.subTest(side=side):
                self.assertEqual(zones.face_width(item(side)), Dim(width, "estimated", "sketch"))

    def test_confirmed_is_the_face_until_the_authority_gives_more(self):
        panel = item(width=9.0)
        face = Dim(6.0, "estimated", "sketch")
        self.assertEqual(zones.confirmed_width(panel, None), face)
        self.assertEqual(zones.confirmed_width(panel, figure(5.0)), face)
        self.assertEqual(zones.confirmed_width(panel, figure(7.0)), figure(7.0))

    def test_the_authority_figure_widens_only_a_panel(self):
        self.assertEqual(zones.confirmed_width(item(), figure(7.0)).value, 6.0)
        self.assertEqual(zones.stated_width(item(), figure(7.0)).value, 6.0)
        self.assertEqual(zones.stated_width(item(), None).value, 6.0)

    def test_stated_is_the_wider_of_face_and_row_while_no_figure_is_given(self):
        self.assertEqual(zones.stated_width(item(width=9.0), None), Dim(9.0, "spec", "row"))
        self.assertEqual(zones.stated_width(item(width=5.0), None), Dim(6.0, "estimated", "sketch"))

    def test_the_figure_replaces_the_row_once_given(self):
        self.assertEqual(zones.stated_width(item(width=9.0), figure(7.0)), figure(7.0))
        self.assertEqual(zones.stated_width(item(width=9.0), figure(5.0)).value, 6.0)


class Rectangle(unittest.TestCase):
    def test_each_clear_side(self):
        # the item spans x 7 to 13 and y 7 to 9; the zone is 3 deep and 5 wide
        for side, box in (("W", (4, 5.5, 7, 10.5)), ("E", (13, 5.5, 16, 10.5)),
                          ("S", (7.5, 4, 12.5, 7)), ("N", (7.5, 9, 12.5, 12))):
            with self.subTest(side=side):
                self.assertEqual(zones.zone_rect(item(side), Dim(5.0, "spec", "row")), box)


if __name__ == "__main__":
    unittest.main()
