"""A short partition lists the openings a wall run on to its room's walls would list, and a partition leaves each side
of its room in one piece (spec layout-phases)."""
import unittest

from facility_pack import check_layout, layout

from tests import layouts, rooms

# BAY is 31 x 17 ft, with D1 in its east wall and D2, to `outside`, in its west wall.
NE_NOTCHED = "0 0; 31 0; 31 8; 20 8; 20 17; 0 17"          # an L: a step at y = 8, east of x = 20
SLOPED_EAST = "0 0; 32 0; 30 17; 0 17"
SLANTED = "0 0; 31 0; 14 17; 0 17"
U_ROOM = "0 0; 31 0; 31 17; 20 17; 20 6; 11 6; 11 17; 0 17"
# Two walls cross at (12, 6), between the heights of the vertices; the second outline is the first turned upside down.
BOW_TIE = "0 0; 30 0; 0 10; 20 10"
BOW_TIE_DOWN = "0 10; 30 10; 0 0; 20 0"


def _east_x(y):
    """The x of the sloped east wall at `y`."""
    return 32 - 2 * y / 17


class Case(unittest.TestCase):
    def folder(self, x1=0, x2=31, y=12, outline=None, openings=None, thick=0.4):
        """BAY with one partition at `y` from x1 to x2; `openings` maps a door id to its cells."""
        wall = layouts.partition(x1=repr(x1), x2=repr(x2), y1=repr(y), y2=repr(y), thickness_ft=repr(thick))
        d = layouts.folder(self, moves=[], construction=[wall])
        if outline:
            rooms.edit(d, "rooms.csv", 0, outline=outline)
        if openings:
            rows = [dict(r) for r in rooms.TABLES["openings.csv"]]
            for row in rows:
                row.update({k: str(v) for k, v in openings.get(row["id"], {}).items()})
            rooms.write(d, "openings.csv", rows)
        return d

    def read(self, d):
        reg = layouts.read_register(d)
        return reg, layouts.read(d, reg)

    def cut(self, d):
        """The ids of the openings the conflict gate reports as cut in Phase 2, which the phase's failures list too."""
        reg, lay = self.read(d)
        found = check_layout.conflicts(layout.state(reg, lay, 2), lay)
        ids = [f.a for f in found if f.kind == "opening"]
        failures = check_layout.phases(reg, lay)[2].failures
        self.assertEqual([f.a for f in failures if getattr(f, "kind", "") == "opening"], ids)
        return ids

    def failures(self, d):
        return [r.failures for r in check_layout.phases(*self.read(d))]


def span(y1, y2):
    return {"y1": y1, "y2": y2}


class ShortPartition(Case):
    SHORT = ((0.005, 31), (5, 31), (0, 30.995), (0, 26), (5, 26), (26, 5))

    def same_as_full(self, expected, short, **room):
        """A wall from x1 to x2 of each of `short` lists as cut what a wall to both side walls lists, `expected`."""
        with self.subTest(wall="full", **room):
            self.assertEqual(self.cut(self.folder(**room)), expected)
        for x1, x2 in short:
            with self.subTest(x1=x1, x2=x2, **room):
                self.assertEqual(self.cut(self.folder(x1, x2, **room)), expected)

    def test_a_door_the_line_crosses_is_cut_wherever_the_wall_ends(self):
        self.same_as_full(["D1", "D2"], self.SHORT, y=8)

    def test_a_door_that_ends_on_the_line(self):
        for ys in (span(8, 12), span(12, 16)):
            self.same_as_full(["D1"], self.SHORT, openings={"D1": ys})

    def test_a_door_clear_of_the_wall(self):
        for ys in (span(6, 11.8), span(12.2, 16)):
            self.same_as_full([], self.SHORT, openings={"D1": ys})

    def test_a_door_just_off_the_side_wall(self):
        off = {"D1": dict(span(6, 14), x1=31.005, x2=31.005), "D2": dict(span(6, 14), x1=-0.005, x2=-0.005)}
        for x1, x2 in ((5, 26), (26, 5)):
            with self.subTest(x1=x1, x2=x2):
                self.assertEqual(self.cut(self.folder(x1, x2, openings=off)), ["D1", "D2"])

    def test_the_run_on_wall_reaches_the_tolerance_past_the_side_walls_and_no_farther(self):
        for off, expected in ((0.01, ["D1", "D2"]), (0.02, [])):
            east, west = round(31 + off, 2), -off
            doors = {"D1": dict(span(6, 14), x1=east, x2=east), "D2": dict(span(6, 14), x1=west, x2=west)}
            with self.subTest(off=off):
                self.assertEqual(self.cut(self.folder(5, 26, openings=doors)), expected)
        # 0.1 - 0.01 and 2.1 - 0.01 round above the decimals a door 0.01 ft off those walls is drawn at.
        for wall in (0.1, 2.1):
            west = round(wall - 0.01, 2)
            with self.subTest(wall=wall):
                d = self.folder(5, 26, outline="%r 0; 31 0; 31 17; %r 17" % (wall, wall),
                                openings={"D2": dict(span(6, 14), x1=west, x2=west)})
                self.assertEqual(self.cut(d), ["D2"])     # D1 is left clear of the wall

    def test_a_sloped_side_wall(self):
        room = {"outline": SLOPED_EAST, "openings": {"D1": {"x1": _east_x(8), "y1": 8, "x2": _east_x(16), "y2": 16}}}
        for x2 in (_east_x(12), 26):
            with self.subTest(x2=x2):
                self.assertEqual(self.cut(self.folder(0, x2, **room)), ["D1"])

    def test_a_line_along_a_step_of_the_outline(self):
        # East of x = 20 the line is the room's north wall. A door under it there is cut by a wall run on to x = 31.
        self.same_as_full(["D1", "D2"], ((0, 10), (5, 15)), y=8, outline=NE_NOTCHED,
                          openings={"D1": span(4, 8)})

    def test_a_wall_does_not_run_on_across_floor_that_is_not_the_rooms(self):
        # The line meets the outline again on a wing east of x = 25, past a recess that is outside the room.
        for y1, y2, outline in ((4, 8, "0 0; 31 0; 31 8; 25 8; 25 4; 20 4; 20 17; 0 17"),
                                (8, 12, "0 0; 20 0; 20 12; 25 12; 25 8; 31 8; 31 17; 0 17")):
            for x2 in (20, 10):
                with self.subTest(outline=outline, x2=x2):
                    door = {"D1": span(y1, y2)}
                    self.assertEqual(self.cut(self.folder(0, x2, y=8, outline=outline, openings=door)), ["D2"])

    def test_a_line_along_a_step_with_floor_to_the_north_only(self):
        self.same_as_full(["D1", "D2"], ((0, 10), (5, 15)), y=8, outline="0 0; 20 0; 20 8; 31 8; 31 17; 0 17",
                          openings={"D1": span(8, 12)})

    def test_the_run_on_wall_passes_a_point_where_the_outline_touches_itself(self):
        # East of (20, 8) the line is the north wall of floor that the line reaches at that point only.
        outline = "0 0; 31 0; 31 8; 20 8; 20 4; 5 4; 5 8; 20 8; 20 17; 0 17"
        self.assertEqual(self.cut(self.folder(0, 10, y=8, outline=outline, openings={"D1": span(4, 8)})), ["D1", "D2"])

    def test_a_wall_that_overshoots_still_lists_what_it_reaches(self):
        door = {"D1": dict(span(6, 14), x1=33, x2=33)}
        self.assertEqual(self.cut(self.folder(-5, 40, openings=door)), ["D1"])

    def test_a_wall_just_short_fails_the_phase_as_a_full_wall_does(self):
        full = self.failures(self.folder(y=8))
        self.assertIn("opening_cut", repr(full))
        for x1, x2 in ((0.005, 31), (0, 30.995)):
            with self.subTest(x1=x1, x2=x2):
                self.assertEqual(self.failures(self.folder(x1, x2, y=8)), full)

    def test_a_wall_short_of_a_door_is_cut_there_but_not_said_to_stand_in_it(self):
        # The cut is a failure still; the doorway gate goes by the wall's body, which leaves free depth at D1.
        for x2 in (30, 26):
            with self.subTest(x2=x2):
                found = self.failures(self.folder(0, x2, y=8))[2]
                kinds = [(getattr(f, "kind", ""), getattr(f, "a", ""), getattr(f, "b", "")) for f in found]
                self.assertEqual([a for kind, a, _ in kinds if kind == "opening"], ["D1", "D2"])
                self.assertEqual([b for kind, _, b in kinds if kind == "doorway"], ["D2"])


    def test_a_wall_runs_on_to_walls_that_cross_farther_up(self):
        # At y = 5.9 the floor is from x = 11.8 to 12.3; the walls cross at y = 6, short of the next vertex.
        door = {"D1": {"x1": 12.6, "y1": 5.8, "x2": 12, "y2": 6}, "D2": span(1, 2)}
        self.same_as_full(["D1"], ((5, 11.9),), y=5.9, outline=BOW_TIE, openings=door)

    def test_a_cut_fails_though_the_partition_has_an_undecided_items_id(self):
        # Item 2 is undecided. Neither a door nor a wall is that item, so nothing about the cut waits on it.
        wall = layouts.partition(id="#2", x1="5", x2="26", y1="8", y2="8")
        d = layouts.folder(self, moves=[], construction=[wall])
        self.assertEqual(self.cut(d), ["D1", "D2"])
        reg, lay = self.read(d)
        self.assertIn(2, lay.undecided)
        found = check_layout.conflicts(layout.state(reg, lay, 2), lay)
        self.assertEqual([(f.cls, f.question) for f in found if f.kind == "opening"], [("fail", "")] * 2)
        report = check_layout.phases(reg, lay)[2]
        self.assertEqual([f.a for f in report.waiting if getattr(f, "kind", "") == "opening"], [])

    def shared_id(self, ident, door, **stands):
        """BAY with a partition at y = 12 from x = 5 to 26, D1 renamed `ident` and drawn from `door`, and `stands` as a
        row's cells for what stands across the wall. The conflicts of Phase 2 and its report, as (kind, id, class,
        question): the report's are those it fails or waits on."""
        wall = layouts.partition(x1="5", x2="26", y1="12", y2="12")
        d = layouts.folder(self, moves=[], construction=[wall])
        rows = [dict(r) for r in rooms.TABLES["openings.csv"]]
        rows[0].update(id=ident, y1=str(door[0]), y2=str(door[1]))
        rooms.write(d, "openings.csv", rows)
        for name, (row, cells) in stands.items():
            rooms.edit(d, name + ".csv", row, **cells)
        reg, lay = self.read(d)
        report = check_layout.phases(reg, lay)[2]
        pick = lambda found: [(f.kind, f.a, f.cls, f.question) for f in found
                              if getattr(f, "kind", "") in ("partition", "opening")]
        return (pick(check_layout.conflicts(layout.state(reg, lay, 2), lay)),
                pick(report.failures), pick(report.waiting))

    def test_an_item_in_the_wall_still_waits_though_a_door_has_its_id(self):
        # The door is clear of the wall: what crosses it is item 2, which is undecided.
        wait = ("partition", "#2", "wait", "keep the drum?")
        found, failures, waiting = self.shared_id("#2", (13, 16), equipment=(1, dict(room="BAY", x_ft="12", y_ft="12")))
        self.assertEqual((found, failures, waiting), ([wait], [], [wait]))

    def test_an_item_and_a_door_with_one_id_are_each_judged_as_what_they_are(self):
        wait = ("partition", "#2", "wait", "keep the drum?")
        cut = ("opening", "#2", "fail", "")
        found, failures, waiting = self.shared_id("#2", (10, 14), equipment=(1, dict(room="BAY", x_ft="12", y_ft="12")))
        self.assertEqual((found, failures, waiting), ([wait, cut], [cut], [wait]))

    def test_a_fixed_item_in_the_wall_is_not_taken_for_a_door_of_its_id(self):
        crosses = ("partition", "D9", "fail", "")
        found, failures, waiting = self.shared_id(
            "D9", (13, 16), fixed=(1, dict(id="D9", x_ft="20", y_ft="12", z_ft="0", h_ft="3")))
        self.assertEqual((found, failures, waiting), ([crosses], [crosses], []))


class SidesInOnePiece(Case):
    def refused(self, x1=0, x2=31, **room):
        with self.subTest(x1=x1, x2=x2, **room):
            d = self.folder(x1, x2, **room)
            with self.assertRaises(layout.LayoutError) as caught:
                self.read(d)
            text = str(caught.exception)
            self.assertIn("construction.csv row 2 column room:", text)
            self.assertIn("BAY", text)
            self.assertIn("A partial wall meant this way is refused too", text)

    def reads(self, x1=0, x2=31, **room):
        with self.subTest(x1=x1, x2=x2, **room):
            self.read(self.folder(x1, x2, **room))

    def test_across_the_arms_of_a_u(self):
        reversed_u = "; ".join(reversed(U_ROOM.split("; ")))
        for outline in (U_ROOM, reversed_u):
            self.refused(0, 11, outline=outline)
            self.refused(0, 31, outline=outline)
        self.reads(y=3, outline=U_ROOM)

    def test_a_notch_from_the_north_that_ends_inside_the_wall(self):
        self.refused(outline="0 0; 31 0; 31 17; 18 17; 18 12.1; 14 12.1; 14 17; 0 17")

    def test_a_notch_from_the_south_that_ends_inside_the_wall(self):
        self.refused(outline="0 0; 14 0; 14 11.9; 18 11.9; 18 0; 31 0; 31 17; 0 17")

    def test_a_line_in_two_pieces_where_the_floor_beyond_each_face_is_in_one(self):
        # A 1 ft deep slot in the north wall, all of it inside a 2 ft wall.
        self.refused(outline="0 0; 31 0; 31 12.5; 20 12.5; 20 11.5; 18 11.5; 18 12.5; 0 12.5", thick=2.0)

    def test_a_notch_that_ends_on_a_face_of_the_wall_or_just_clear_of_it(self):
        # Every drawn-equal tie counts as reaching the face, whichever way its sum rounds; a 0.0005 ft gap does not.
        north = "0 0; 31 0; 31 17; 18 17; 18 {0!r}; 14 {0!r}; 14 17; 0 17"
        south = "0 0; 14 0; 14 {0!r}; 18 {0!r}; 18 0; 31 0; 31 17; 0 17"
        for outline, sign in ((north, 1), (south, -1)):
            for y in (2.2, 4.1, 8.3, 12.6):
                for thick in (0.2, 0.4, 0.6):
                    tip = round(y + sign * thick / 2, 2)
                    self.refused(y=y, thick=thick, outline=outline.format(tip))
                    self.reads(y=y, thick=thick, outline=outline.format(round(tip + sign * 0.0005, 4)))

    def test_pieces_that_touch_at_a_point_are_two(self):
        self.refused(outline="0 0; 31 0; 31 17; 18 17; 16 12; 14 17; 0 17")
        self.refused(outline="0 0; 31 0; 31 17; 18 17; 16 12.2; 14 17; 0 17")

    def test_an_outline_that_touches_itself(self):
        # Two blocks that meet only at (10, 10) are two pieces of floor.
        self.refused(0, 31, y=3, outline="0 0; 10 0; 10 10; 20 10; 20 17; 10 17; 10 10; 0 10")
        # Here the floor north and south of the line only touches at (20, 8), which is no second piece of it.
        self.reads(0, 31, y=8, outline="0 0; 31 0; 31 8; 20 8; 20 4; 5 4; 5 8; 20 8; 20 17; 0 17")

    def test_walls_that_cross_between_vertex_heights(self):
        # Beyond one face of the wall the floor is two triangles that meet only where the walls cross.
        for outline, y in ((BOW_TIE, 3), (BOW_TIE_DOWN, 7)):
            for x2 in (15, 21):
                self.refused(7, x2, y=y, outline=outline)

    def test_a_wall_drawn_out_and_back_is_no_piece_of_floor(self):
        self.reads(y=8, outline="0 0; 30 0; 30 17; 10 17; 10 20; 10 17; 0 17", thick=0.5)
        self.reads(y=2.25, outline="2 3; 4 2; 0 3; 4 4; 1 0; 4 2", thick=0.5)    # and between walls that cross

    def test_rooms_cut_once(self):
        self.reads(outline=NE_NOTCHED)
        self.reads(0, 10, y=8, outline=NE_NOTCHED)          # along the step
        self.reads(y=5, outline=NE_NOTCHED)
        self.reads(outline="0 0; 31 0; 31 12; 31 17; 0 17")       # a vertex on the line
        self.reads(outline="0 0; 31 0; 31 17; 18 17; 18 12.3; 14 12.3; 14 17; 0 17", y=5)

    def test_convex_rooms(self):
        for outline in (None, SLOPED_EAST, SLANTED):
            for y, thick in ((0.1, 0.4), (8, 0.4), (16.9, 0.4), (12, 20.0)):
                self.reads(outline=outline, y=y, thick=thick)


if __name__ == "__main__":
    unittest.main()
