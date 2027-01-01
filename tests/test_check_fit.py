"""The fit check (spec fit-check), on made-up rooms."""
import os
import subprocess
import sys
import unittest

from facility_pack import check_fit, register
from facility_pack.register import Dim, Equipment, Fixed, Register, Room

from tests import rooms as made_up

HALL = [(0, 0), (31, 0), (31, 17), (0, 17)]
# a 20 by 12 room with a slot 4 wide and 6 deep cut into its north wall
NOTCHED = [(0, 0), (20, 0), (20, 12), (12, 12), (12, 6), (8, 6), (8, 12), (0, 12)]


def room(name, outline=HALL, basis="measured", head=None):
    return Room(name, outline, Dim(outline, "measured", "tape"), Dim(11.0, basis, "guess of " + name), "open",
                None if head is None else Dim(head, "measured", "tape"))


def equipment(number, x, y, w=1.0, d=1.0, name="crate", rot=0, footprint="measured", position="measured",
              in_room="A"):
    return Equipment(number, name, in_room, "box", x, y, rot, w, d, 3.0, Dim((w, d), footprint, "tape"),
                     Dim((x, y), position, "tape"), Dim(3.0, "measured", "tape"), "")


def fixed(name, x, y, w=1.0, d=1.0, kind="cabinet", label="", z=0.0, h=6.0, position="measured", side="",
          depth=None, width=None):
    return Fixed(name, kind, label, "A", "box", x, y, w, d, h, z, Dim((x, y), position, "survey of " + name), side,
                 None if depth is None else Dim(depth, "spec", "maker"),
                 None if width is None else Dim(width, "spec", "row"))


def panel(position="estimated"):
    # on the wall, face 3.5: its confirmed zone is x 13.25 to 16.75 and its stated one x 12 to 18, both y 12 to 16
    return fixed("P1", 15.0, 16.5, w=3.5, kind="breaker board", z=3.0, position=position, side="S", depth=4.0,
                 width=6.0)


class Footprint(unittest.TestCase):
    def test_a_turned_item_swaps_its_sides(self):
        self.assertEqual(check_fit.footprint(equipment(1, 10, 8, w=6, d=2)), (7, 7, 13, 9))
        self.assertEqual(check_fit.footprint(equipment(1, 10, 8, w=6, d=2, rot=90)), (9, 5, 11, 11))

    def test_a_fixed_item(self):
        self.assertEqual(check_fit.footprint(fixed("F1", 10, 8, w=6, d=2)), (7, 7, 13, 9))


class Inside(unittest.TestCase):
    def outside(self, box, outline, past):
        self.assertFalse(check_fit.inside(box, outline))
        self.assertAlmostEqual(check_fit.outside_by(box, outline), past)

    def within(self, box, outline=HALL):
        self.assertTrue(check_fit.inside(box, outline))
        self.assertEqual(check_fit.outside_by(box, outline), 0.0)

    def test_within_and_against_the_walls(self):
        self.within((3, 3, 5, 5))
        self.within((0, 0, 31, 17))

    def test_past_each_wall(self):
        for box in ((-0.5, 3, 2, 5), (29, 3, 31.5, 5), (3, -0.5, 5, 2), (3, 15, 5, 17.5)):
            with self.subTest(box=box):
                self.outside(box, HALL, 0.5)

    def test_the_tolerance(self):
        self.within((29, 3, 31.009, 5))
        self.within((29, 3, 31.01, 5))          # 31.01 - 31 is a little above 0.01 in floating point
        self.outside((29, 3, 31.02, 5), HALL, 0.02)

    def test_the_tolerance_at_a_notch(self):
        # into the slot from its side, then past its closed end with the box's edges on the slot's: no corner outside
        for box in ((1, 7, 8.009, 9), (1, 7, 8.01, 9), (8, 1, 12, 6.009), (8, 1, 12, 6.01)):
            with self.subTest(box=box):
                self.within(box, NOTCHED)
        for box in ((1, 7, 8.02, 9), (8, 1, 12, 6.02)):
            with self.subTest(box=box):
                self.outside(box, NOTCHED, 0.02)

    def test_a_footprint_across_a_notch(self):
        # every corner is in the room and so is the centre, but the slot runs through the body
        self.outside((6, 7, 20, 9), NOTCHED, 2.0)

    def test_the_figure_of_a_footprint_over_the_end_of_a_notch(self):
        # both corners of the slot's end are inside the body: the deepest sampled point is on the slot's centre line
        self.outside((7, 3, 13, 9), NOTCHED, 2.0)

    def test_a_footprint_filling_a_notch(self):
        # the corners lie on the walls and no wall runs through the body: only the centre is outside
        self.outside((8, 6, 12, 12), NOTCHED, 2.0)

    def test_a_footprint_beside_a_notch(self):
        self.within((1, 7, 8, 9), NOTCHED)
        self.within((6, 1, 14, 6), NOTCHED)

    def test_a_footprint_wholly_outside(self):
        self.outside((33, 3, 35, 5), HALL, 4.0)


class Overlap(unittest.TestCase):
    def test_the_smaller_of_the_two_axis_overlaps(self):
        self.assertEqual(check_fit.overlap((0, 0, 4, 4), (3, 1, 8, 8)), 1)
        self.assertEqual(check_fit.overlap((0, 0, 4, 4), (1, 3.5, 8, 8)), 0.5)

    def test_touching_and_apart(self):
        for other in ((4, 0, 6, 4), (3.995, 0, 6, 4), (0, 4, 4, 6), (9, 9, 10, 10), (9, 0, 10, 4)):
            with self.subTest(other=other):
                self.assertEqual(check_fit.overlap((0, 0, 4, 4), other), 0.0)


def facility(figure=None):
    rooms = [room("A", basis="estimated"), room("B", head=9.0), room("C", basis="estimated", head=9.0)]
    items = [equipment(9, 3.0, -0.25, name="rack"),
             equipment(1, 5.0, 5.0, w=6.0, d=3.0, name="lathe", footprint="estimated"),
             equipment(2, 8.8754, 5.0, w=4.0, d=2.0, name="bench", position="estimated"),
             equipment(3, 30.5, 10.0, w=2.0, d=2.0, name="drum"),
             equipment(6, 17.0123, 14.0),
             equipment(4, 15.0, 13.0, name="cart"),
             equipment(7, 17.8, 13.0),
             equipment(5, 12.5, 13.0, w=0.8)]
    standing = [fixed("F1", 5.0, 7.0, w=2.0, d=2.0, position="estimated"),
                fixed("F2", 5.0, 5.0, kind="drop", z=3.0),
                fixed("F3", 5.0, 5.0, kind="drain", h=0.1),
                fixed("F4", 25.0, 3.0, w=2.0, d=2.0),
                fixed("F5", 25.5, 3.0, w=2.0, d=2.0),
                fixed("K1", 20.0, 9.0, kind="crane rail", z=9.5),
                fixed("W1", 1.0, 16.0, kind="Shower", z=7.0),
                panel(),
                fixed("W2", 2.0, 16.0, kind="fixture", label="EyeWash station", z=4.0)]
    return Register(rooms, [], items, standing, None, figure)


class Check(unittest.TestCase):
    def setUp(self):
        self.failures, self.report = check_fit.check(facility())

    def test_equipment_outside_its_room_in_number_order(self):
        self.assertEqual([(f["case"], f["number"], f["name"], f["room"]) for f in self.failures],
                         [("outside_room", 3, "drum", "A"), ("outside_room", 9, "rack", "A")])
        self.assertEqual([round(f["past_ft"], 6) for f in self.failures], [0.5, 0.75])

    def test_overlaps_with_equipment_and_floor_standing_items_only(self):
        # not the drop on the wall, the drain, or the two fixed items that overlap each other
        self.assertEqual(self.report["overlaps"], [{"a": "#1", "b": "#2", "overlap_ft": 1.125},
                                                   {"a": "#1", "b": "F1", "overlap_ft": 0.5}])

    def test_equipment_in_the_confirmed_zone_is_an_encroachment(self):
        self.assertEqual(self.report["encroachments"], [{"item": "#4", "fixed": "P1", "inches": 12.0},
                                                        {"item": "#6", "fixed": "P1", "inches": 2.9}])

    def test_equipment_in_the_stated_strip_is_undetermined(self):
        self.assertEqual(self.report["undetermined"], [{"item": "#5", "fixed": "P1", "inches": 9.6},
                                                       {"item": "#7", "fixed": "P1", "inches": 8.4}])

    def test_estimates_to_measure_most_conflicts_first(self):
        self.assertEqual(self.report["to_measure"], [{"what": "P1 position", "conflicts": 4},
                                                     {"what": "#1 footprint", "conflicts": 2},
                                                     {"what": "#2 position", "conflicts": 1},
                                                     {"what": "F1 position", "conflicts": 1}])

    def test_assumed_heights(self):
        self.assertEqual(self.report["assumed_heights"], [
            {"case": "ceiling_height", "room": "A", "height_ft": 11.0, "source": "guess of A",
             "head_height_given": False},
            {"case": "ceiling_height", "room": "C", "height_ft": 11.0, "source": "guess of C",
             "head_height_given": True},
            {"case": "crane_height", "id": "K1", "kind": "crane rail", "z_ft": 9.5, "source": "survey of K1"}])

    def test_criteria_not_given(self):
        self.assertEqual(self.report["tbd"], [
            {"case": "working_space_width", "id": "P1", "kind": "breaker board", "room": "A", "width_ft": 6.0,
             "basis": "spec"},
            {"case": "station_approach", "id": "W1", "kind": "Shower", "room": "A"},
            {"case": "station_approach", "id": "W2", "kind": "fixture", "room": "A"}])

    def test_the_names_of_the_bodies(self):
        self.assertEqual(self.report["names"], {
            "#1": "#1 lathe", "#2": "#2 bench", "#3": "#3 drum", "#4": "#4 cart", "#5": "#5 crate",
            "#6": "#6 crate", "#7": "#7 crate", "#9": "#9 rack", "F1": "F1 cabinet", "F4": "F4 cabinet",
            "F5": "F5 cabinet"})

    def test_a_figure_from_the_authority_confirms_the_width(self):
        figure = Dim(7.0, "Safety Office", "Safety Office letter 2030-01-15")
        _, report = check_fit.check(facility(figure))
        self.assertEqual([x["item"] for x in report["encroachments"]], ["#4", "#6", "#7", "#5"])
        self.assertEqual(report["undetermined"], [])
        self.assertEqual([x["case"] for x in report["tbd"]], ["station_approach", "station_approach"])

    def test_the_check_prints_and_writes_nothing(self):
        # an audit hook sees a file opened or changed by any route, not only through builtins.open
        probe = ("import sys\n"
                 "sys.path.insert(0, 'python')\n"
                 "from tests import test_check_fit as t\n"
                 "reg = t.facility()\n"
                 "def no(event, args):\n"
                 "    if event == 'open' or event.startswith(('os.', 'shutil.', 'socket.', 'subprocess.')):\n"
                 "        raise AssertionError('the check did ' + event)\n"
                 "sys.addaudithook(no)\n"
                 "t.check_fit.check(reg)\n")
        run = subprocess.run([sys.executable, "-c", probe], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual((run.returncode, run.stdout, run.stderr), (0, "", ""))


class ZoneBoxes(unittest.TestCase):
    def test_confirmed_then_stated(self):
        self.assertEqual(check_fit.zone_boxes(panel(), None), [(13.25, 12, 16.75, 16), (12, 12, 18, 16)])


class ReadRegister(unittest.TestCase):
    def test_the_made_up_register_has_no_conflict(self):
        reg = register.read_register(made_up.folder(self), made_up.ROOMS, made_up.PANEL, made_up.needs_zone,
                                     made_up.AUTHORITY, made_up.HEAD_RULE)
        failures, report = check_fit.check(reg)
        self.assertEqual((failures, report["overlaps"], report["encroachments"], report["undetermined"]),
                         ([], [], [], []))
        self.assertEqual([x["id"] for x in report["tbd"]], ["B1"])


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class NoCad(unittest.TestCase):
    def test_the_three_modules_load_only_the_standard_library_and_the_pack(self):
        # imported and run: an import made inside a function is seen too
        probe = ("import collections, sys\n"
                 "sys.path.insert(0, 'python')\n"
                 "before = set(sys.modules)\n"
                 "from facility_pack import check_fit, register, zones\n"
                 "Panel = collections.namedtuple('Panel', 'depth_ft width_ft section')\n"
                 "Authority = collections.namedtuple('Authority', 'name attribution_example code_example')\n"
                 "reg = register.read_register(sys.argv[1], ('BAY', 'STORE'), Panel(4.0, 3.5, 'rule'),\n"
                 "                             lambda kind, label: 'breaker' in kind,\n"
                 "                             Authority('Safety Office', 'example', 'code'), 'rule H')\n"
                 "check_fit.check(reg)\n"
                 "new = {m.split('.')[0] for m in set(sys.modules) - before}\n"
                 "print(sorted(new - set(sys.stdlib_module_names) - {'facility_pack'}))\n")
        run = subprocess.run([sys.executable, "-I", "-c", probe, made_up.folder(self)], cwd=ROOT,
                             capture_output=True, text=True)
        self.assertEqual((run.returncode, run.stdout.strip()), (0, "[]"), run.stderr)


if __name__ == "__main__":
    unittest.main()
