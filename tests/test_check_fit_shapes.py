"""The fit check on made-up outlines chosen so that each part of its geometry decides a result: slanted walls,
thin slits, and rooms tried in every quarter turn, starting vertex and direction."""
import unittest

from facility_pack import check_fit
from facility_pack.register import Dim, Equipment, Fixed, Register, Room

SQUARE = [(0, 0), (40, 0), (40, 40), (0, 40)]
# a room with a slot 4 wide and 8 deep cut into its far wall
NOTCH = [(2, 2), (18, 2), (18, 20), (13, 20), (13, 12), (9, 12), (9, 20), (2, 20)]


def check(boxes, fixed=(), rooms=(("A", SQUARE),), room="A", position="measured"):
    """check() on equipment given as (x0, y0, x1, y1) boxes, numbered from 1."""
    rooms = [Room(n, o, Dim(o, "measured", "tape"), Dim(9.0, "measured", "tape"), "open") for n, o in rooms]
    items = [Equipment(n, "box", room, "box", (x0 + x1) / 2, (y0 + y1) / 2, 0, x1 - x0, y1 - y0, 1.0,
                       Dim(None, "measured", "tape"), Dim(None, position, "tape"), Dim(1.0, "measured", "tape"), "")
             for n, (x0, y0, x1, y1) in enumerate(boxes, 1)]
    return check_fit.check(Register(rooms, [], items, list(fixed), None, None))


def fixed(name, x, y, w, d, h=6.0, z=0.0, side="", depth=None, width=None, position="measured"):
    return Fixed(name, "cabinet", "", "A", "box", x, y, w, d, h, z, Dim(None, position, "tape"), side,
                 None if depth is None else Dim(depth, "spec", "maker"),
                 None if width is None else Dim(width, "spec", "row"))


class Outlines(unittest.TestCase):
    def verdicts(self, walls, cases):
        """Each (box, fits) of a 20 by 20 frame, turned with the outline and read from every vertex both ways."""
        for turn in range(4):
            for start in range(len(walls)):
                for way in (1, -1):
                    outline = (walls[start:] + walls[:start])[::way]
                    for _ in range(turn):
                        outline = [(20 - y, x) for x, y in outline]
                    for box, fits in cases:
                        x0, y0, x1, y1 = box
                        for _ in range(turn):
                            x0, y0, x1, y1 = 20 - y1, x0, 20 - y0, x1
                        failures, _ = check([(x0, y0, x1, y1)], rooms=(("A", outline),))
                        self.assertEqual(not failures, fits, (box, turn, start, way))

    def test_a_wall_of_a_slot_through_a_footprint(self):
        self.verdicts([(20, 13), (12, 13), (12, 9), (20, 9), (20, 0), (0, 0), (0, 20), (20, 20)],
                      [((14, 9, 15, 17), False)])
        self.verdicts([(0, 20), (9, 20), (9, 12), (13, 12), (13, 20), (20, 20), (20, 0), (0, 0)],
                      [((9, 17, 17, 19), False)])

    def test_a_corner_just_past_a_slanted_wall(self):
        walls = [(0, 0), (20, 0), (0, 20), (0, 10), (-12, 10), (-12, 8), (0, 8)]
        self.verdicts(walls, [((5, 5, 10 + 0.012 * 2 ** 0.5, 10), False)])

    def test_slanted_walls(self):
        walls = [(0, 0), (16, 0), (16, 4), (8, 12), (0, 8)]
        self.verdicts(walls, [((1, 1, 7, 7), True), ((9, 2, 11, 8), True), ((12, 1, 15, 4), True),
                              ((2, 6, 6, 9), True), ((7, 9, 9, 10), True), ((11, 8, 13, 10), False),
                              ((1, 10, 3, 12), False), ((13, 9, 15, 11), False), ((10, 2, 14, 7), False),
                              ((1, 6, 5, 11), False)])

    def test_slanted_slits(self):
        self.verdicts([(0, 0), (20, 0), (20, 20), (0, 20), (0, 12), (8, 10), (0, 8)], [((10, 9, 18, 11), True)])
        self.verdicts([(0, 0), (20, 0), (20, 20), (0, 20), (0, 19), (3, 18), (0, 17)], [((6, 10, 16, 15), True)])
        self.verdicts([(0, 0), (20, 0), (20, 20), (0, 20), (0, 11), (6, 10), (0, 9)], [((2, 4, 10, 16), False)])

    def test_the_tolerance_at_every_wall(self):
        self.verdicts(NOTCH, [((1.991, 5, 5, 8), True), ((1.98, 5, 5, 8), False), ((5, 1.991, 8, 5), True),
                              ((5, 1.98, 8, 5), False), ((15, 5, 18.009, 8), True), ((15, 5, 18.02, 8), False),
                              ((5, 5, 8, 20.009), True), ((5, 5, 8, 20.02), False)])

    def test_exactly_the_tolerance_is_inside(self):
        for box in ((1.99, 5, 5, 8), (5, 1.99, 8, 5), (15, 5, 18.01, 8), (5, 5, 8, 20.01)):
            with self.subTest(box=box):
                self.assertEqual(check([box], rooms=(("A", NOTCH),))[0], [])

    def test_exactly_the_tolerance_with_float_roundoff(self):
        for near, box in ((2.02, (2.01, 5.02, 7.02, 7.02)), (2.02, (5.02, 2.01, 7.02, 7.02)),
                          (12.01, (15.01, 15.01, 17.01, 32.02))):
            far = round(near + 20, 2)
            with self.subTest(box=box):
                outline = [(near, near), (far, near), (far, far), (near, far)]
                self.assertEqual(check([box], rooms=(("A", outline),))[0], [])

    def test_a_slit_between_the_sample_points_is_still_a_failure(self):
        walls = [(0, 0), (20, 0), (20, 20), (0, 20), (0, 14), (14, 3), (0, 13)]
        failures, _ = check([(4, 4, 12, 12)], rooms=(("A", walls),))
        self.assertEqual([f["number"] for f in failures], [1])

    def test_an_outline_closed_with_its_first_point_again(self):
        walls = [(0, 0), (20, 0), (20, 20), (0, 20), (0, 0)]
        failures, _ = check([(18, 5, 21, 8)], rooms=(("A", walls),))
        self.assertEqual([f["number"] for f in failures], [1])

    def test_each_item_is_held_to_its_own_room(self):
        rooms = (("A", [(0, 0), (10, 0), (10, 10), (0, 10)]), ("B", [(10, 0), (30, 0), (30, 10), (10, 10)]))
        failures, _ = check([(12, 2, 14, 4), (2, 2, 4, 4)], rooms=rooms, room="B")
        self.assertEqual([(f["number"], f["room"]) for f in failures], [(2, "B")])


class Records(unittest.TestCase):
    def test_a_zone_of_an_item_that_is_no_panel(self):
        _, report = check([(9, 7, 11, 9)], [fixed("Z1", 10, 10, 2, 1, side="S", depth=3.0)])
        self.assertEqual(report["encroachments"], [{"item": "#1", "fixed": "Z1", "inches": 24.0}])
        self.assertEqual(report["tbd"], [])

    def test_a_low_floor_standing_item_still_blocks(self):
        _, report = check([(5, 5, 8, 8)], [fixed("F1", 5, 5, 2, 2, h=0.5)])
        self.assertEqual(report["overlaps"], [{"a": "#1", "b": "F1", "overlap_ft": 1.0}])

    def test_overlaps_within_the_tolerance_are_not_reported(self):
        _, report = check([(5, 5, 8, 8), (5, 7.995, 8, 11), (7.995, 5, 11, 8)])
        pairs = [(o["a"], o["b"]) for o in report["overlaps"]]
        self.assertNotIn(("#1", "#2"), pairs)
        self.assertNotIn(("#1", "#3"), pairs)

    def test_estimates_behind_an_undetermined_case_are_to_be_measured(self):
        zone = fixed("Z1", 10, 10, 2, 1, z=3.0, side="S", depth=3.0, width=6.0, position="estimated")
        _, report = check([(12, 7, 13, 9)], [zone], position="estimated")
        self.assertEqual([x["item"] for x in report["undetermined"]], ["#1"])
        self.assertEqual(report["to_measure"], [{"what": "#1 position", "conflicts": 1},
                                                {"what": "Z1 position", "conflicts": 1}])

    def test_estimates_of_the_second_fixed_item_are_found(self):
        zones = [fixed("Z0", 30, 30, 1, 1),
                 fixed("Z1", 10, 10, 2, 1, h=1.0, z=3.0, side="S", depth=3.0, position="estimated")]
        _, report = check([(9, 7, 11, 9)], zones, position="estimated")
        self.assertEqual(report["to_measure"], [{"what": "#1 position", "conflicts": 1},
                                                {"what": "Z1 position", "conflicts": 1}])

    def test_a_width_equal_to_the_face_keeps_the_face_basis(self):
        _, report = check([], [fixed("Z1", 10, 10, 4, 1, z=3.0, side="S", depth=3.0, width=4.0)])
        self.assertEqual([(x["width_ft"], x["basis"]) for x in report["tbd"]], [(4, "measured")])


if __name__ == "__main__":
    unittest.main()
