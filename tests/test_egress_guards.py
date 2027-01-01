"""Inputs that would leave a way out unchecked are refused (spec layout-phases, design D5)."""
import os
import unittest

from facility_pack import layout

from tests import lanes


class Refusals(unittest.TestCase):
    def test_the_fixture_reads(self):
        d = lanes.folder(self)
        reg = lanes.read_register(d)
        self.assertEqual([r.room for r in reg.rooms], list(lanes.ROOMS))
        self.assertEqual(lanes.read(d, reg).moves, [])

    def test_one_room_for_both_legs(self):
        d = lanes.folder(self)
        reg = lanes.read_register(d)
        rules = layout.GateRules(**dict(lanes.RULES, passage_room="LAB"))
        with self.assertRaisesRegex(ValueError, "rules.passage_room.*rules.lane_room.*'LAB'") as e:
            lanes.read(os.path.join(d, "no such folder"), reg, rules)
        self.assertIs(type(e.exception), ValueError)        # the caller's fault, not the layout files'

    def test_a_door_from_a_room_to_itself(self):
        d = lanes.folder(self, openings=lanes.doors() + [lanes.door("D9", "NORTH", "NORTH", (0, 22, 0, 26),
                                                                    exit="yes")])
        reg = lanes.read_register(d)
        os.remove(os.path.join(d, "construction.csv"))      # refused before any layout file is read
        with self.assertRaisesRegex(layout.LayoutError, "openings.csv: opening D9 .*NORTH"):
            lanes.read(d, reg)

    def test_any_self_loop_and_equal_names(self):
        loop = lanes.door("D9", "NORTH", "NORTH", (0, 22, 0, 26))
        for openings in (lanes.doors() + [loop], [dict(loop, exit="yes")] + lanes.doors()):
            d = lanes.folder(self, openings=openings)
            with self.assertRaisesRegex(layout.LayoutError, "opening D9 "):
                lanes.read(d)
        # two equal names that are not one object
        rules = layout.GateRules(**dict(lanes.RULES, passage_room="".join(["L", "AB"])))
        with self.assertRaisesRegex(ValueError, "two different rooms"):
            lanes.read(lanes.folder(self), rules=rules)


if __name__ == "__main__":
    unittest.main()
