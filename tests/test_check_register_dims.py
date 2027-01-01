"""check_dim_evidence and iter_register_dims (spec dimension-evidence), on made-up values, register and layout."""
import csv
import os
import unittest

from facility_pack import layout, register
from facility_pack.check_register import check_dim_evidence, iter_register_dims
from facility_pack.register import Dim

from tests import layouts
from tests.test_check_register_values import rules

DRAWING_KINDS = ("opening", "building", "fixed", "placement")
KINDS = ("equipment",) + DRAWING_KINDS

DATASHEET = "Acme Q-7 datasheet, qz7-manual.pdf"    # a manufacturer's document and no drawing
DRAWING = "Estates Office drawing Q-734, detail 5"    # a drawing and no manufacturer's document
MEASURED = "tape, Dana, 2031-04-02"

NO_DATE = "missing calendar date (YYYY-MM-DD)"
NO_OWN_FIELD = ("missing calendar date (YYYY-MM-DD) of the measurement: the date written is not in a field of its own, "
                "as in `tape, <observer>, <date>`")
NO_OBSERVER = "missing observer (person name or initials)"
NO_AUTHORITY = "missing Estates Office authority"
NO_DETAIL = "missing specific detail, schedule, section, or callout"
NO_KIND = "missing document kind (e.g. data sheet, spec sheet, manual, site requirements, catalog, nameplate)"
NO_LOCATOR = "missing retrievable document locator (file name, document/part/catalog/serial ID, revision, or URL)"

MEASURED_MESSAGE = "%s: a measured value must carry a calendar date and its observer (%s), not %r"
EQUIPMENT_MESSAGE = ("%s: a spec value must cite a retrievable manufacturer datasheet or document "
                     "with maker and model (%s), not %r")


def dim(basis, source):
    return Dim(4.5, basis, source)


class Checking(unittest.TestCase):
    def gives(self, expected, basis, source, kind, label="item X", **changes):
        with self.subTest(basis=basis, source=source, kind=kind, **changes):
            self.assertEqual(check_dim_evidence(dim(basis, source), kind, label, rules(**changes)), expected)


class NotChecked(Checking):
    def test_no_value(self):
        for kind in KINDS + ("room",):
            self.assertIsNone(check_dim_evidence(None, kind, "room SHOP outline", rules()))

    def test_an_estimate(self):
        for kind in KINDS + ("room",):
            for source in ("tape", "", None):
                self.gives(None, "estimated", source, kind)

    def test_any_other_basis(self):
        for basis in ("Measured", "MEASURED", "Spec", "SPEC", "measured ", " spec", "", None, "guess",
                      "Safety Office"):
            for kind in KINDS + ("room",):
                self.gives(None, basis, "tape", kind)


class Measured(Checking):
    def test_a_value_that_fails(self):
        got = check_dim_evidence(dim("measured", "tape"), "building", "room SHOP outline", rules())
        start = "room SHOP outline: a measured value must carry a calendar date and its observer"
        self.assertTrue(got.startswith(start), got)
        self.assertEqual(got, MEASURED_MESSAGE % ("room SHOP outline", NO_DATE, "tape"))

    def test_the_whole_message(self):
        for source, problem in ((None, "empty source"), ("  ", "empty source"), ("tape, 2031-04-02", NO_OBSERVER),
                                ("tape, Dana, due 2031-04-02", NO_OWN_FIELD),
                                ("tape, Dana, 2031-04-02, 2031-02-30", "invalid calendar date '2031-02-30'")):
            self.gives(MEASURED_MESSAGE % ("opening D9 height", problem, source), "measured", source, "opening",
                       "opening D9 height")

    def test_every_kind_takes_the_measured_check(self):
        # the kind is not looked at, so one the spec check would refuse does no harm
        for kind in KINDS + ("room", "", None):
            self.gives(None, "measured", MEASURED, kind)
            for source in (DATASHEET, DRAWING):
                got = check_dim_evidence(dim("measured", source), kind, "item X", rules())
                with self.subTest(kind=kind, source=source):
                    self.assertTrue(got.startswith("item X: a measured value must carry"), got)

    def test_the_callers_rules_reach_the_check(self):
        source = "tape, QRV, 2031-04-02"
        self.gives(MEASURED_MESSAGE % ("item X", NO_OBSERVER, source), "measured", source, "equipment")
        self.gives(None, "measured", source, "equipment", own_acronyms=frozenset())


class SpecEquipment(Checking):
    def test_a_manufacturers_document(self):
        self.gives(None, "spec", DATASHEET, "equipment")

    def test_the_whole_message(self):
        for source in (None, ""):
            self.gives(EQUIPMENT_MESSAGE % ("#3 saw footprint", "empty source", source), "spec", source, "equipment",
                       "#3 saw footprint")

    def test_a_drawing_and_a_measurement_are_no_document(self):
        for source in (DRAWING, MEASURED):
            self.gives(EQUIPMENT_MESSAGE % ("#3 saw height", NO_KIND, source), "spec", source, "equipment",
                       "#3 saw height")

    def test_the_callers_rules_reach_the_check(self):
        source = "Acme Q-7 datasheet, Survey_Notes.pdf"
        self.gives(EQUIPMENT_MESSAGE % ("item X", NO_LOCATOR, source), "spec", source, "equipment")
        self.gives(None, "spec", source, "equipment", intake_files=())


class SpecDrawing(Checking):
    def test_a_drawing(self):
        for kind in DRAWING_KINDS:
            self.gives(None, "spec", DRAWING, kind)

    def test_the_whole_message_of_each_kind(self):
        for kind, message in (
            ("opening", "item X: a spec opening value must cite an identifiable Estates Office drawing and detail "
                        "(%s), not %r"),
            ("building", "item X: a spec building value must cite an identifiable Estates Office drawing and detail "
                         "(%s), not %r"),
            ("fixed", "item X: a spec fixed value must cite an identifiable Estates Office drawing and detail "
                      "(%s), not %r"),
            ("placement", "item X: a spec placement value must cite an identifiable Estates Office drawing and detail "
                          "(%s), not %r"),
        ):
            for source, problem in ((None, "empty source"), (DATASHEET, NO_AUTHORITY),
                                    ("Estates Office, drawing 7731", NO_DETAIL)):
                self.gives(message % (problem, source), "spec", source, kind)

    def test_the_callers_authority_is_named(self):
        self.gives("item X: a spec fixed value must cite an identifiable Works Desk drawing and detail "
                   "(missing Works Desk authority), not %r" % DRAWING, "spec", DRAWING, "fixed",
                   drawing_authority="Works Desk")


class UnknownKind(unittest.TestCase):
    def test_a_spec_value_of_another_kind(self):
        for kind, message in (("room", "unknown subject_kind: 'room'"), ("", "unknown subject_kind: ''"),
                              (None, "unknown subject_kind: None"), ("Equipment", "unknown subject_kind: 'Equipment'"),
                              ("open", "unknown subject_kind: 'open'"),
                              ("corridor", "unknown subject_kind: 'corridor'"),
                              (("fixed",), "unknown subject_kind: ('fixed',)")):
            for source in (DRAWING, DATASHEET, ""):
                with self.subTest(kind=kind, source=source), self.assertRaises(ValueError) as e:
                    check_dim_evidence(dim("spec", source), kind, "item X", rules())
                self.assertEqual(str(e.exception), message)


def measured(value, source):
    return Dim(value, "measured", source)


def spec(value, source):
    return Dim(value, "spec", source)


def estimated(value, source):
    return Dim(value, "estimated", source)


BAY = [(0.0, 0.0), (31.0, 0.0), (31.0, 17.0), (0.0, 17.0)]
STORE = [(31.0, 0.0), (44.0, 0.0), (44.0, 17.0), (31.0, 17.0)]


def filled(case):
    """The made-up register and layout with every value the readers can give filled, each source its own."""
    d = filled_folder(case)
    reg = layouts.read_register(d)
    return reg, layouts.read(d, reg)


def filled_folder(case):
    """The folder `filled` reads."""
    d = layouts.folder(case,
                       moves=[layouts.move(position_source="m1"),
                              layouts.gone(),
                              layouts.move(number="2", phase="2", x_ft="39", y_ft="12", position_basis="spec",
                                           position_source="m2")],
                       construction=[layouts.partition(position_source="k1"),
                                     layouts.built(position_source="k2", clear_source="k2d"),
                                     layouts.utility(),
                                     layouts.built_panel(position_source="k4", clear_source="k4d",
                                                         clear_width_source="k4w")])
    layouts.table(d, "rooms.csv", {
        0: dict(outline_source="r1o", height_source="r1h", head_height_ft="9", head_basis="spec", head_source="r1s"),
        1: dict(outline_source="r2o", height_source="r2h", head_height_ft="8", head_basis="measured",
                head_source="r2s")})
    layouts.table(d, "openings.csv", {
        0: dict(source="o1w", height_ft="7", height_basis="spec", height_source="o1h"),
        1: dict(source="o2w", height_ft="8", height_basis="estimated", height_source="o2h")})
    layouts.table(d, "equipment.csv", {
        0: dict(footprint_source="e1f", position_source="e1p", height_source="e1h", install_w_ft="9",
                install_d_ft="6", install_basis="spec", install_source="e1i"),
        1: dict(footprint_source="e2f", position_source="e2p", height_source="e2h", install_w_ft="4",
                install_d_ft="5", install_basis="estimated", install_source="e2i")})
    layouts.table(d, "fixed.csv", {0: dict(position_source="b1", clear_source="b1d", clear_width_source="b1w"),
                                   1: dict(position_source="h1")})
    layouts.table(d, "corridor.csv", {0: dict(source="c1")})
    source = "Safety Office letter 2030-01-15"
    layouts.table(d, "ehs.csv", {0: dict(value_ft="3", source=source), 1: dict(value_ft="4", source=source),
                                 2: dict(value_ft="6", source=source)})
    return d


OF_REGISTER = [
    (("room", "BAY", "outline"), "room BAY outline", "building", measured(BAY, "r1o")),
    (("room", "BAY", "height"), "room BAY ceiling height", "building", estimated(11.0, "r1h")),
    (("room", "BAY", "head_height"), "room BAY sprinkler head height", "building", spec(9.0, "r1s")),
    (("room", "STORE", "outline"), "room STORE outline", "building", measured(STORE, "r2o")),
    (("room", "STORE", "height"), "room STORE ceiling height", "building", measured(10.0, "r2h")),
    (("room", "STORE", "head_height"), "room STORE sprinkler head height", "building", measured(8.0, "r2s")),
    (("opening", "D1", "clear_width"), "opening D1 clear_width", "opening", measured(4.0, "o1w")),
    (("opening", "D1", "height"), "opening D1 height", "opening", spec(7.0, "o1h")),
    (("opening", "D2", "clear_width"), "opening D2 clear_width", "opening", measured(4.0, "o2w")),
    (("opening", "D2", "height"), "opening D2 height", "opening", estimated(8.0, "o2h")),
    (("corridor", "corridor_width", "value"), "corridor corridor_width", "building", measured(7.0, "c1")),
    (("equipment", 1, "footprint"), "#1 lathe footprint", "equipment", measured((6.0, 3.0), "e1f")),
    (("equipment", 1, "height"), "#1 lathe height", "equipment", measured(5.0, "e1h")),
    (("equipment", 1, "install"), "#1 lathe install", "equipment", spec((9.0, 6.0), "e1i")),
    (("equipment", 1, "position"), "#1 lathe position", "placement", measured((8.0, 7.0), "e1p")),
    (("equipment", 2, "footprint"), "#2 drum footprint", "equipment", estimated((2.0, 2.0), "e2f")),
    (("equipment", 2, "height"), "#2 drum height", "equipment", estimated(3.0, "e2h")),
    (("equipment", 2, "install"), "#2 drum install", "equipment", estimated((4.0, 5.0), "e2i")),
    (("equipment", 2, "position"), "#2 drum position", "placement", estimated((37.0, 8.0), "e2p")),
    (("fixed", "B1", "position"), "fixed B1 (breaker board) position", "fixed", measured((20.0, 16.25), "b1")),
    (("fixed", "B1", "clear_depth"), "fixed B1 (breaker board) clear_depth", "fixed", spec(4.5, "b1d")),
    (("fixed", "B1", "clear_width"), "fixed B1 (breaker board) clear_width", "fixed", spec(5.0, "b1w")),
    (("fixed", "H1", "position"), "fixed H1 (hose reel) position", "fixed", measured((29.0, 16.25), "h1")),
]

OF_LAYOUT = [
    (("move", "1@1", "position"), "move #1 (Phase 1) position", "placement", estimated((38.0, 13.0), "m1")),
    (("move", "2@2", "position"), "move #2 (Phase 2) position", "placement", spec((39.0, 12.0), "m2")),
    (("construction", "K-1", "position"), "construction K-1 (partition) position", "building",
     estimated(((0.0, 12.0), (31.0, 12.0)), "k1")),
    (("construction", "K-2", "position"), "construction K-2 (fixed) position", "fixed", estimated((41.0, 3.0), "k2")),
    (("construction", "K-2", "clear_depth"), "construction K-2 (fixed) clear_depth", "fixed", spec(2.5, "k2d")),
    (("construction", "K-4", "position"), "construction K-4 (fixed) position", "fixed", estimated((41.0, 3.0), "k4")),
    (("construction", "K-4", "clear_depth"), "construction K-4 (fixed) clear_depth", "fixed", spec(4.5, "k4d")),
    (("construction", "K-4", "clear_width"), "construction K-4 (fixed) clear_width", "fixed", spec(5.0, "k4w")),
]


class WalkOfAFullRegister(unittest.TestCase):
    def test_the_register_alone(self):
        reg, _ = filled(self)
        self.assertEqual(list(iter_register_dims(reg)), OF_REGISTER)
        self.assertEqual(list(iter_register_dims(reg, None)), OF_REGISTER)

    def test_with_its_layout(self):
        reg, lay = filled(self)
        self.assertEqual(list(iter_register_dims(reg, lay)), OF_REGISTER + OF_LAYOUT)
        self.assertEqual(list(iter_register_dims(reg, lay=lay)), OF_REGISTER + OF_LAYOUT)

    def test_the_authoritys_figures_are_held_but_not_yielded(self):
        reg, lay = filled(self)
        source = "Safety Office letter 2030-01-15"
        self.assertEqual(reg.panel_working_width, Dim(4.0, "Safety Office", source))
        self.assertEqual(lay.ehs, {"egress_lane_width": Dim(3.0, "Safety Office", source),
                                   "panel_working_width": Dim(4.0, "Safety Office", source),
                                   "exit_front_depth": Dim(6.0, "Safety Office", source)})
        got = list(iter_register_dims(reg, lay))
        self.assertEqual([x for x in got if x[3].basis == "Safety Office" or x[3].source == source], [])


class ReadersHoldTheBasis(unittest.TestCase):
    def test_every_basis_cell(self):
        d = filled_folder(self)
        tried = set()
        for name in sorted(n for n in os.listdir(d) if n.endswith(".csv")):
            path = os.path.join(d, name)
            with open(path, newline="", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                header, rows = reader.fieldnames, list(reader)
            def save():
                with open(path, "w", newline="", encoding="utf-8") as f:
                    writer = csv.DictWriter(f, header)
                    writer.writeheader()
                    writer.writerows(rows)
            for number, row in enumerate(rows):
                for column in header:
                    good = row[column]
                    if not column.endswith("basis") or not good:
                        continue
                    row[column] = "Measured"
                    save()
                    refused = (register.RegisterError, layout.LayoutError)
                    with self.subTest(file=name, row=number, column=column), self.assertRaises(refused):
                        layouts.read(d, layouts.read_register(d))
                    row[column] = good
                    save()
                    tried.add((name, column))
        self.assertEqual(len(tried), 17, sorted(tried))


class WalkWithValuesNone(unittest.TestCase):
    def test_the_optional_values(self):
        d = layouts.folder(self)    # item 2 leaves, and the utility K-3 has no position
        layouts.table(d, "corridor.csv", {0: dict(value_ft="", basis="", source="")})
        reg = layouts.read_register(d)
        lay = layouts.read(d, reg)
        self.assertIsNone(reg.corridor_width)
        self.assertEqual([m.position is None for m in lay.moves], [False, True])
        self.assertEqual([c.position is None for c in lay.construction], [False, False, True])
        self.assertEqual([x[0] for x in iter_register_dims(reg, lay)], [
            ("room", "BAY", "outline"), ("room", "BAY", "height"),
            ("room", "STORE", "outline"), ("room", "STORE", "height"),
            ("opening", "D1", "clear_width"), ("opening", "D2", "clear_width"),
            ("equipment", 1, "footprint"), ("equipment", 1, "height"), ("equipment", 1, "position"),
            ("equipment", 2, "footprint"), ("equipment", 2, "height"), ("equipment", 2, "position"),
            ("fixed", "B1", "position"), ("fixed", "B1", "clear_depth"), ("fixed", "B1", "clear_width"),
            ("fixed", "H1", "position"),
            ("move", "1@1", "position"),
            ("construction", "K-1", "position"),
            ("construction", "K-2", "position"), ("construction", "K-2", "clear_depth"),
        ])

    # The readers cannot leave the values below None, or give a utility or a partition what follows: built directly.

    def test_every_value_none(self):
        reg = register.Register(
            rooms=[register.Room("BAY", BAY, None, None, "open")],
            openings=[register.Opening("D1", "BAY", "outside", (0, 6), (0, 10), None, "door", True)],
            equipment=[register.Equipment(1, "lathe", "BAY", "box", 8, 7, 0, 6, 3, 5, None, None, None, "")],
            fixed=[register.Fixed("H1", "hose reel", "", "BAY", "box", 29, 16, 1, 1, 1, 3, None, "")])
        lay = layout.Layout(
            (0, 1), {}, layout.GateRules(**layouts.RULES),
            moves=[layout.Move(1, 1, "out", "", None, None, None, None, "P-1", "")],
            construction=[layout.Construction("K-3", "utility", "air", 1, "BAY", None, 0.0, None, None, "", None,
                                              "P-2")])
        self.assertEqual(list(iter_register_dims(reg, lay)), [])

    def test_only_a_partitions_position_is_of_the_building(self):
        items = [layout.Construction(ident, kind, "x", 1, "BAY", None, 0.0, None, estimated(1, "p"), "W",
                                     estimated(2, "d"), "P-1", None, estimated(3, "w"))
                 for ident, kind in (("K-1", "partition"), ("K-3", "utility"))]
        lay = layout.Layout((0, 1), {}, layout.GateRules(**layouts.RULES), construction=items)
        self.assertEqual([x[:3] for x in iter_register_dims(register.Register(), lay)], [
            (("construction", "K-1", "position"), "construction K-1 (partition) position", "building"),
            (("construction", "K-1", "clear_depth"), "construction K-1 (partition) clear_depth", "fixed"),
            (("construction", "K-1", "clear_width"), "construction K-1 (partition) clear_width", "fixed"),
            (("construction", "K-3", "position"), "construction K-3 (utility) position", "fixed"),
            (("construction", "K-3", "clear_depth"), "construction K-3 (utility) clear_depth", "fixed"),
            (("construction", "K-3", "clear_width"), "construction K-3 (utility) clear_width", "fixed"),
        ])

    def test_an_empty_register(self):
        self.assertEqual(list(iter_register_dims(register.Register())), [])


if __name__ == "__main__":
    unittest.main()
