"""An argument of the layout reader that would switch a check off is refused (spec layout-phases, design D2)."""
import math
import os
import types
import unittest

from facility_pack import layout

from tests import layouts
from tests import rooms as made_up

NOT_ABOVE_ZERO = (math.nan, math.inf, -math.inf, 0, -1.0, True, False, None, "4", 10 ** 400)
BAD = {
    "phases": ((), [], (1, 2), (0, 2), (0, 0), (1, 0), (0, True), (False, 1), (0, 1.0), (0, "1"), None, "0123",
               range(4), {0: 0}),
    "undecided": (None, [2], {2}, "2", {"2": "q"}, {True: "q"}, {2.0: "q"}, {2: ""}, {2: "  "}, {2: None}, {2: 3},
                  {1: "q", 2: ""}),
    "scale": NOT_ABOVE_ZERO + (1, 1.5),
    "headroom_ft": NOT_ABOVE_ZERO,
    "sprinkler_clear_ft": NOT_ABOVE_ZERO,
    "lane_doors": (None, "D1", ("D1",), ("D1", "D1"), ("D1", ""), ("D1", "  "), ("D1", 2), ("D1", "D2", "D3"),
                   {"D1", "D2"}),
    "passage_walls": (None, "AB", ("BAY",), ("BAY", "BAY"), ("BAY", " "), (1, 2), {"BAY", "STORE"}),
    "passage_room": (None, "", "  ", 5),
    "lane_room": (None, "", "  ", 5),
}


class Guards(unittest.TestCase):
    def setUp(self):
        d = layouts.folder(self)
        self.reg = layouts.read_register(d)
        self.absent = os.path.join(d, "no such folder")

    def guarded(self, name, **changed):
        """The read raises a plain ValueError naming `name`, before any file is read."""
        with self.assertRaises(ValueError) as e:
            layouts.read(self.absent, self.reg, **changed)
        # RegisterError is a ValueError too: the guard's own is the plain one
        self.assertIs(type(e.exception), ValueError)
        self.assertIn(name, str(e.exception))

    def test_every_argument_is_required(self):
        d = layouts.folder(self)
        args = layouts.arguments()
        for left_out in args:
            with self.subTest(left_out=left_out), self.assertRaisesRegex(TypeError, left_out):
                layout.read_layout(d, self.reg, **{k: v for k, v in args.items() if k != left_out})

    def test_gate_figures_have_no_default(self):
        for left_out in layouts.RULES:
            with self.subTest(left_out=left_out), self.assertRaisesRegex(TypeError, left_out):
                layout.GateRules(**{k: v for k, v in layouts.RULES.items() if k != left_out})

    def test_phases(self):
        for value in BAD["phases"]:
            with self.subTest(value=value):
                self.guarded("phases", phases=value)

    def test_undecided_items(self):
        for value in BAD["undecided"]:
            with self.subTest(value=value):
                self.guarded("undecided", undecided=value)

    def test_gate_figures(self):
        for name in layouts.RULES:
            for value in BAD[name]:
                with self.subTest(name=name, value=value):
                    self.guarded("rules." + name, rules=layout.GateRules(**dict(layouts.RULES, **{name: value})))

    def test_no_gate_figures_at_all(self):
        self.guarded("rules.", rules=None)

    def test_panel_rules(self):
        for depth, width in ((math.nan, 3.5), (4.0, 0), (None, 3.5)):
            with self.subTest(depth=depth, width=width):
                self.guarded("panel.", panel=made_up.Panel(depth, width, "part"))

    def test_the_authority(self):
        for name in ("", "  ", None):
            with self.subTest(name=name):
                authority = types.SimpleNamespace(name=name)
                self.guarded("authority.name", authority=authority)
                with self.assertRaises(ValueError) as e:
                    layout.read_ehs_figures(self.absent, authority)
                self.assertIs(type(e.exception), ValueError)

    def test_what_passes(self):
        d = layouts.folder(self, moves=[], construction=[])
        for changed in ({"undecided": {}}, {"phases": list(layouts.PHASES)}, {"phases": (0,)},
                        {"rules": layout.GateRules(**dict(layouts.RULES, lane_doors=["D1", "D2"],
                                                          passage_walls=["N1", "S1"], headroom_ft=7, scale=0.5))}):
            with self.subTest(changed=changed):
                self.assertEqual(layouts.read(d, self.reg, **changed).moves, [])
