"""A damaged CSV file is refused by every file the readers open (specs facility-register and layout-phases), on made-up
rooms. The broken files are written as raw text, since the fixtures' writer would repair them."""
import io
import os
import unittest

from facility_pack import layout, register

from tests import layouts
from tests import rooms as made_up


def raw(d, name, text):
    with open(os.path.join(d, name), "w", newline="", encoding="utf-8") as f:
        f.write(text)


def content(d, name):
    with open(os.path.join(d, name), newline="", encoding="utf-8") as f:
        return f.read()


def change(d, name, old, new):
    """Replace the one `old` in the file's text with `new`."""
    text = content(d, name)
    assert text.count(old) == 1, "%r is %d times in %s" % (old, text.count(old), name)
    raw(d, name, text.replace(old, new))


class Case(unittest.TestCase):
    def setUp(self):
        self.d = layouts.folder(self)

    def refused(self, read, error, where):
        """`read` raises exactly `error`, and its message names `where`."""
        with self.assertRaises(register.RegisterError) as e:
            read()
        self.assertIs(type(e.exception), error)
        self.assertIn(where, str(e.exception))
        return str(e.exception)


class RegisterFiles(Case):
    def read(self):
        return layouts.read_register(self.d)

    def bad(self, where):
        return self.refused(self.read, register.RegisterError, where)

    def test_a_quote_a_later_row_closes(self):
        # the same column in both rows, so the merged row has as many cells as the header
        change(self.d, "openings.csv", "D1,BAY,STORE,31,6,31,10,4,door,no,measured,tape,",
               'D1,BAY,STORE,31,6,31,10,4,door,no,measured,"tape,')
        change(self.d, "openings.csv", "double door,yes,measured,tape,", 'double door,yes,measured,tape",')
        self.bad("openings.csv row 2 column source: the cell holds a line break")

    def test_a_quote_a_later_row_closes_in_another_column(self):
        change(self.d, "openings.csv", "D1,BAY,STORE,31,", 'D1,BAY,STORE,"31,')
        change(self.d, "openings.csv", "D2,BAY,outside,0,6,", 'D2,BAY,outside,0",6,')
        self.bad("openings.csv row 2 column ")

    def test_a_quote_left_open(self):
        change(self.d, "openings.csv", "D2,BAY,", '"D2,BAY,')
        self.bad("openings.csv row 3: ")

    def test_a_quote_followed_by_text(self):
        change(self.d, "rooms.csv", ",tile,", ',"ti"le,')
        self.bad("rooms.csv row 3: ")

    def test_a_row_cut_short(self):
        change(self.d, "fixed.csv", "1,3,measured,tape,,,,,,,", "1,3,measured,tape")
        self.bad("fixed.csv row 3 column clear_side: ")

    def test_a_blank_extra_cell(self):
        change(self.d, "fixed.csv", "1,3,measured,tape,,,,,,,", "1,3,measured,tape,,,,,,,,")
        self.bad("fixed.csv row 3 column clear_width_source: more cells than the header")

    def test_a_quote_opened_in_the_header(self):
        # at an optional column, so no required column goes missing; the last row closes it
        change(self.d, "rooms.csv", "ceiling,head_height_ft", 'ceiling,"head_height_ft')
        text = content(self.d, "rooms.csv")
        raw(self.d, "rooms.csv", text[:-len("\r\n")] + '"\r\n')
        self.bad("rooms.csv row 1 column ")

    def test_a_blank_first_line_is_taken_for_the_header(self):
        raw(self.d, "rooms.csv", "\r\n" + content(self.d, "rooms.csv"))
        self.bad("rooms.csv: missing column room")

    def test_a_column_with_no_name_is_named_by_its_number(self):
        change(self.d, "corridor.csv", "basis,source,note\r\n", "basis,source,note,\r\n")
        self.bad("corridor.csv row 2 column 6: the row ends before this column")
        change(self.d, "corridor.csv", "tape,\r\n", "tape,,,\r\n")
        self.bad("corridor.csv row 2 column 6: more cells than the header")

    def test_the_corridor_file(self):
        change(self.d, "corridor.csv", "tape,", "tape")
        self.bad("corridor.csv row 2 column note: ")

    def test_the_panel_width_read_of_ehs(self):
        change(self.d, "ehs.csv", "exit_front_depth,,,,", "exit_front_depth,,,")
        self.refused(lambda: register.read_panel_width(self.d, made_up.AUTHORITY), register.RegisterError,
                     "ehs.csv row 4 column note: ")

    def test_an_ehs_row_with_a_comma_too_many(self):
        change(self.d, "ehs.csv", "exit_front_depth,,,,", "exit_front_depth,,,,,")
        self.bad("ehs.csv row 4 column note: more cells than the header: a comma too many")

    def test_a_note_on_two_lines(self):
        for end in ("\n", "\r\n", "\r"):
            with self.subTest(end=end):
                self.d = layouts.folder(self)
                change(self.d, "corridor.csv", "tape,", 'tape,"paced twice%sthen taped"' % end)
                self.assertIn("remove the line break", self.bad("corridor.csv row 2 column note: "))

    def test_a_line_break_at_the_edge_of_a_cell(self):
        # the cell's text would be stripped to the same value; it is refused all the same
        for cell in ('"tape\r\n"', '"\ntape"'):
            with self.subTest(cell=cell):
                self.d = layouts.folder(self)
                change(self.d, "corridor.csv", "tape,", cell + ",")
                self.bad("corridor.csv row 2 column source: the cell holds a line break")


class ReadsAsToday(Case):
    def test_a_quoted_note_on_one_line(self):
        change(self.d, "corridor.csv", "tape,", 'tape,"paced twice, then taped, once; said ""ok"", then left"')
        self.assertEqual(layouts.read_register(self.d).corridor_width.value, 7.0)

    def test_blank_lines_are_skipped_and_not_counted(self):
        change(self.d, "openings.csv", "D1,", "\r\nD1,")
        change(self.d, "openings.csv", "D2,", "\r\nD2,")
        raw(self.d, "openings.csv", content(self.d, "openings.csv") + "\r\n\r\n")
        self.assertEqual([o.id for o in layouts.read_register(self.d).openings], ["D1", "D2"])
        change(self.d, "openings.csv", ",double door,", ",hatch,")
        self.refused(lambda: layouts.read_register(self.d), register.RegisterError, "openings.csv row 3 column kind")

    def test_a_trailing_comma_on_every_line(self):
        before = layouts.read_register(self.d)
        for name in made_up.TABLES:
            raw(self.d, name, content(self.d, name).replace("\r\n", ",\r\n"))
        self.assertEqual(layouts.read_register(self.d), before)


class LayoutFiles(Case):
    def setUp(self):
        super().setUp()
        self.reg = layouts.read_register(self.d)

    def bad(self, where):
        return self.refused(lambda: layouts.read(self.d, self.reg), layout.LayoutError, where)

    def test_an_unquoted_comma(self):
        # the built bench's row is full, so the comma of P-4, 2 overflows it
        change(self.d, "construction.csv", "P-4,", "P-4, 2,")
        self.bad("construction.csv row 3 column clear_width_source: more cells than the header")

    def test_a_row_cut_short(self):
        change(self.d, "moves.csv", "2,3,out,,,,,,,P-2,", "2,3,out")
        self.bad("moves.csv row 3 column to_room: ")

    def test_a_quote_left_open(self):
        change(self.d, "moves.csv", "2,3,out", '2,3,"out')
        self.bad("moves.csv row 3: ")

    def test_a_note_on_two_lines(self):
        change(self.d, "moves.csv", "P-1,", 'P-1,"set down\r\nby the door"')
        self.bad("moves.csv row 2 column note: the cell holds a line break")

    def test_a_quote_a_later_row_closes(self):
        change(self.d, "moves.csv", "P-1,", 'P-1,"')
        change(self.d, "moves.csv", "P-2,", 'P-2,"')
        self.bad("moves.csv row 2 column note: the cell holds a line break")

    def test_a_quote_opened_in_the_header(self):
        change(self.d, "moves.csv", ",note\r\n", ',"note\r\n')
        raw(self.d, "moves.csv", content(self.d, "moves.csv")[:-len("\r\n")] + '"\r\n')
        self.bad("moves.csv row 1 column ")

    def test_the_layout_read_of_ehs(self):
        change(self.d, "ehs.csv", "exit_front_depth,,,,", "exit_front_depth,,,")
        self.refused(lambda: layout.read_ehs_figures(self.d, made_up.AUTHORITY), layout.LayoutError,
                     "ehs.csv row 4 column note: ")


class TwoStrayQuotes(unittest.TestCase):
    """Two stray quotes anywhere in a file of full rows: the file is refused, or it reads the same records. Cells are
    compared as the readers take them, through `_Row.text`, and with the quotes taken out, since one inside an unquoted
    cell is part of its text. Where rows already hold quoted cells, text can move between the cells of one row, but no
    row is lost."""
    COLUMNS = ["id", "kind", "note"]
    OPTIONAL = ["h", "basis"]

    def records(self, text, columns):
        _, rows = register._table(io.StringIO(text, newline=""), "made-up.csv", register._Row, columns)
        return [(r.n, {k.replace('"', ""): r.text(k, required=False).replace('"', "") for k in r.row}) for r in rows]

    def test_no_row_runs_into_another_among_quoted_cells(self):
        columns = self.COLUMNS + self.OPTIONAL
        # two stray quotes in these rows can leave one record with the header's cell count and few commas in any cell
        cells = [["a1", "", "", '","', ""], ["a2", '""', '"x,"', '""', '","']]
        for end in ("\r\n", "\n", "\r"):
            text = "".join(",".join(line) + end for line in [columns] + cells)
            self.assertEqual(len(self.records(text, columns)), len(cells))
            for i in range(len(text) + 1):
                for j in range(i, len(text) + 1):
                    broken = text[:i] + '"' + text[i:j] + '"' + text[j:]
                    try:
                        read = self.records(broken, columns)
                    except register.RegisterError:
                        continue
                    self.assertEqual(len(read), len(cells), repr(broken))

    def check(self, columns, cells):
        for end in ("\r\n", "\n"):
            text = "".join(",".join(line) + end for line in [columns] + cells)
            whole = self.records(text, columns)
            self.assertEqual(len(whole), len(cells))
            refused = 0
            for i in range(len(text) + 1):
                for j in range(i, len(text) + 1):
                    broken = text[:i] + '"' + text[i:j] + '"' + text[j:]
                    try:
                        read = self.records(broken, columns)
                    except register.RegisterError:
                        refused += 1
                        continue
                    self.assertEqual(read, whole, repr(broken))
            self.assertGreater(refused, 0)

    def test_without_the_optional_columns(self):
        self.check(self.COLUMNS, [["a1", "door", "x"], ["a2", "", ""], ["a3", "gate", "y"]])

    def test_with_the_optional_columns(self):
        self.check(self.COLUMNS + self.OPTIONAL,
                   [["a1", "door", "x", "7", "m"], ["a2", "", "", "", ""], ["a3", "gate", "y", "8", "s"]])


if __name__ == "__main__":
    unittest.main()
