"""Every room keeps a way out (spec egress-exits), on the made-up rooms of tests/lanes.py."""
import unittest

from facility_pack import check_layout, layout

from tests import lanes


def without(*ids):
    return [d for d in lanes.doors() if d["id"] not in ids]


def cut_off(room):
    return {"case": "room_without_route", "room": room}


def half(room):
    return {"case": "half_without_opening", "room": room}


class Exits(unittest.TestCase):
    def exits(self, **files):
        d = lanes.folder(self, **files)
        reg = lanes.read_register(d)
        return check_layout.exits(layout.state(reg, lanes.read(d, reg), 1))

    def test_every_room_reaches_the_exterior_through_other_rooms(self):
        self.assertEqual(self.exits(), [])

    def test_a_room_cut_off(self):
        self.assertEqual(self.exits(openings=without("D3")), [cut_off("NORTH")])

    def test_no_way_out_at_all(self):
        self.assertEqual(self.exits(openings=without("D2")), [cut_off(r) for r in lanes.ROOMS])

    def test_the_corridor_is_a_way_out(self):
        self.assertEqual(self.exits(openings=without("D2") + [lanes.exit_door(id="D5", room_b="outside")]), [])

    def test_an_opening_out_counts_whether_or_not_it_is_an_exit(self):
        plain = lanes.door("D5", "NORTH", "exterior", (0, 22, 0, 26))
        self.assertEqual(self.exits(openings=without("D3") + [plain]), [])

    def test_each_half_of_a_split_room_needs_its_own_opening_out(self):
        # NORTH's only door leads to HALL, from its south half
        construction = [lanes.partition("NORTH", 25, 0, 30)]
        self.assertEqual(self.exits(construction=construction), [half("NORTH N"), half("NORTH S")])
        south = lanes.door("D5", "NORTH", "outside", (0, 21, 0, 24))
        self.assertEqual(self.exits(construction=construction, openings=lanes.doors() + [south]), [half("NORTH N")])
        north = lanes.door("D6", "NORTH", "exterior", (0, 26, 0, 29))
        self.assertEqual(self.exits(construction=construction, openings=lanes.doors() + [south, north]), [])


    def test_the_halves_of_every_split_room(self):
        west = [lanes.door("D5", "SOUTH", "outside", (0, 2, 0, 4)), lanes.door("D6", "SOUTH", "outside", (0, 8, 0, 10))]
        construction = [lanes.partition("SOUTH", 6, 0, 30), lanes.partition("HALL", 18, 0, 30, id="K-9")]
        self.assertEqual(self.exits(construction=construction, openings=lanes.doors() + west),
                         [cut_off("NORTH"), half("HALL N"), half("HALL S")])


if __name__ == "__main__":
    unittest.main()
