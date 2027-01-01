"""check_facilities_drawing (spec document-evidence), on made-up drawings and authority."""
import unittest

from facility_pack.check_register import check_facilities_drawing

from tests.test_check_register_values import rules

AUTH = "Estates Office"
NO_AUTHORITY = "missing Estates Office authority"
NO_DRAWING = "missing identifiable drawing or sheet identifier"
NO_DETAIL = "missing specific detail, schedule, section, or callout"
NOT_DISTINCT = "drawing/sheet identifier and detail must be distinct locators"


def scaled(percent, name):
    return ("cites the ±%s %% scaled intake floor-plan excerpt (%s) rather than a Estates Office drawing"
            % (percent, name))


class Checking(unittest.TestCase):
    def gives(self, expected, source, **changes):
        with self.subTest(source=source, **changes):
            self.assertEqual(check_facilities_drawing(source, rules(**changes)), expected)

    def drawing(self, expected, drawing, **changes):
        """`drawing` is all that can be the drawing or sheet; the detail beside it is good."""
        self.gives(expected, "Estates Office, %s, detail 5" % drawing, **changes)

    def detail(self, expected, detail, **changes):
        """`detail` is all that can be the detail; the drawing beside it is good. It ends the source."""
        self.gives(expected, "Estates Office, drawing 7731, %s" % detail, **changes)


class Order(Checking):
    def test_a_complete_citation(self):
        self.gives(None, "Estates Office drawing Q-734, detail 5")
        self.gives(None, "  Estates Office drawing 7731, door schedule item 12  ")

    def test_empty(self):
        for source in (None, "", "   ", "\n\t"):
            self.gives("empty source", source)

    def test_authority_comes_before_the_locators(self):
        self.gives(NO_AUTHORITY, "nothing at all")
        self.gives(NO_AUTHORITY, "drawing 7731, detail 5")

    def test_drawing_comes_before_detail(self):
        self.gives(NO_DRAWING, "Estates Office")
        self.gives(NO_DRAWING, "Estates Office, detail 5")

    def test_detail_comes_before_distinctness(self):
        self.gives(NO_DETAIL, "Estates Office, drawing 7731")


class ScaledPlan(Checking):
    def test_each_file_in_any_case(self):
        self.gives(scaled("7", "sketch-plan.svg"), "Estates Office drawing Q-734, detail 5, sketch-plan.svg")
        self.gives(scaled("7", "sketch-plan.svg"), "SKETCH-PLAN.SVG")
        self.gives(scaled("7", "Overview_Plan.jpg"), "Estates Office drawing Q-734, detail 5, overview_plan.JPG")

    def test_inside_a_longer_name(self):
        self.gives(scaled("7", "sketch-plan.svg"), "old-sketch-plan.svg.bak")

    def test_the_first_listed_file_is_named(self):
        self.gives(scaled("7", "sketch-plan.svg"), "Overview_Plan.jpg and sketch-plan.svg")

    def test_the_scale_is_written_with_g(self):
        for scale, percent in ((0.07, "7"), (0.125, "12.5"), (0.25, "25"), (1 / 30, "3.33333"), (2e4, "2e+06")):
            self.gives(scaled(percent, "sketch-plan.svg"), "sketch-plan.svg", scale=scale)

    def test_the_callers_list_decides(self):
        self.gives(None, "Estates Office drawing Q-734, detail 5, sketch-plan.svg", scaled_plan_files=())
        self.gives(scaled("7", "wing.dwg"), "WING.DWG", scaled_plan_files=("wing.dwg",))


class Authority(Checking):
    def test_any_case(self):
        self.gives(None, "ESTATES OFFICE drawing 7731, detail 5")
        self.gives(None, "drawing 7731, detail 5, estates office")

    def test_whole_words_only(self):
        for name in ("Estates Officer", "NewEstates Office", "Estates  Office", "Estates"):
            self.gives(NO_AUTHORITY, "%s drawing 7731, detail 5" % name)

    def test_the_name_is_not_a_pattern(self):
        self.gives(None, "Est. Office drawing 7731, detail 5", drawing_authority="Est. Office")
        self.gives("missing Est. Office authority", "Estx Office drawing 7731, detail 5",
                   drawing_authority="Est. Office")

    def test_the_callers_authority(self):
        self.gives("missing Works Bureau authority", "Estates Office drawing 7731, detail 5",
                   drawing_authority="Works Bureau")
        self.gives(None, "Works Bureau drawing 7731, detail 5", drawing_authority="Works Bureau")


class PrefixedDrawing(Checking):
    def test_drawing_dwg_and_sheet(self):
        for word in ("drawing", "dwg", "sheet", "DRAWING", "Dwg", "Sheet"):
            for between in (" ", "", " no ", " no. ", " number ", " #: ", ": ", " # ", " no.: ", " no : "):
                self.drawing(None, "%s%s7731" % (word, between))

    def test_ids(self):
        for ident in ("77", "a7", "7731-b", "77.31", "77/31", "77_31", "zz7zz"):
            self.drawing(None, "drawing " + ident)

    def test_not_a_prefixed_drawing(self):
        for text in ("drawing west", "drawings 7731", "redrawing 7731", "spreadsheet 7731", "map 7731", "7731", "drawing 7"):
            self.drawing(NO_DRAWING, text)

    def test_plan_with_a_number_word(self):
        for between in (" no ", " no. ", " number ", " # ", " #: ", " #", " no: ", " no : "):
            self.drawing(None, "plan%s7731" % between)
        self.drawing(None, "Plan  No. 7731")

    def test_plan_with_a_lettered_code(self):
        for code in ("q7", "qz-7", "qz.7", "qzvw7", "q7-b/2_c"):
            self.drawing(None, "plan " + code)

    def test_plan_otherwise(self):
        for text in ("plan 7731", "plan: q7", "planq7", "plan qzvwx7", "plan qz 7", "floorplan q7",
                     "plan number west", "plan number7731"):
            self.drawing(NO_DRAWING, text)

    def test_a_number_word_run_on_belongs_to_the_id(self):
        # Were the word read apart from the digits, the two ids would differ.
        for ident in ("no7731", "number7731"):
            self.gives(NOT_DISTINCT, "Estates Office, drawing %s, detail %s" % (ident, ident))
        self.gives(NOT_DISTINCT, "Estates Office, plan no7731, detail no7731")

    def test_a_trailing_mark_is_no_part_of_the_id(self):
        self.gives(NOT_DISTINCT, "Estates Office, drawing 7731., detail 7731")

    def test_a_bare_iso_date_is_no_sheet(self):
        # A date runs into the prefixed form only as far as its hyphens, so the whole of it is the id.
        for date in ("2031-04-09", "2031-4-9"):
            self.drawing(NO_DRAWING, "drawing " + date)
        self.drawing(None, "drawing 2031-04-09a")
        self.drawing(None, "drawing 2031")

    def test_a_placeholder_start_is_no_sheet(self):
        for ident in ("TBD-7", "tbd7", "TBA-7", "tba7"):
            self.drawing(NO_DRAWING, "drawing " + ident)


class SheetCode(Checking):
    def test_codes(self):
        for code in ("Q734", "QZ-734", "QZV.734", "Q7341", "QZ-7341", "QZ-734.25", "H7.3", "H7.31", "HK12.345"):
            self.drawing(None, code)

    def test_not_codes(self):
        for code in ("q-734", "QZVW734", "Q73", "Q-73", "Q-73456", "Q-7.31", "H7.3456", "Q_734",
                     "Q 734", "7Q734"):
            self.drawing(NO_DRAWING, code)

    def test_the_decimal_part_belongs_to_the_code(self):
        self.gives(NOT_DISTINCT, "Estates Office, QZ-734.25, detail qz-734.25")


class DrawingFile(Checking):
    def test_extensions(self):
        for ext in ("pdf", "dwg", "dxf", "tif", "tiff", "png", "jpg", "jpeg", "PDF", "Dwg"):
            self.drawing(None, "plot." + ext)

    def test_other_extensions(self):
        for name in ("plot.docx", "plot.xlsx", "plot.htm", "plot.svg", "plot.md", "plot.pdfx", "plot"):
            self.drawing(NO_DRAWING, name)

    def test_the_stem_has_three_characters(self):
        self.drawing(None, "abc.pdf")
        self.drawing(NO_DRAWING, "ab.pdf")

    def test_the_name_starts_at_a_word_boundary(self):
        self.drawing(NO_DRAWING, "_abc.pdf")

    def test_a_placeholder_stem(self):
        words = (
            "anon", "anonymous", "blank", "ditto", "missing", "n.a", "nil", "none", "null",
            "pending", "same", "tba", "tbd", "todo", "unattributed", "unconfirmed", "undetermined",
            "unidentified", "unk", "unknown", "unnamed", "unrecorded", "unspecified", "x.x", "xxx",
        )
        for word in words:
            self.drawing(NO_DRAWING, word + ".pdf")
            self.drawing(NO_DRAWING, word.upper() + ".pdf")
        self.drawing(None, "pending-7.pdf")


class ExcludedFile(Checking):
    def test_an_intake_file_is_no_drawing(self):
        self.drawing(NO_DRAWING, "Survey_Notes.pdf")
        self.drawing(NO_DRAWING, "SURVEY_NOTES.PDF")
        self.drawing(None, "Survey_Notes.pdf", intake_files=())
        self.drawing(None, "old-Survey_Notes.pdf")

    def test_a_sheet_code_in_its_name(self):
        self.drawing(NO_DRAWING, "plot-Q734.pdf", intake_files=("plot-Q734.pdf",))
        self.drawing(NO_DRAWING, "Q734.md", intake_files=("Q734.md",))
        self.drawing(None, "Q734.md")

    def test_its_name_after_a_keyword(self):
        # A prefixed id needs a digit after its first character, hence two digits here.
        self.drawing(NO_DRAWING, "drawing 55-notes.pdf", intake_files=("55-notes.pdf",))
        self.drawing(None, "drawing 55-notes.pdf")
        changes = {"intake_files": ("5-notes.pdf",)}
        for text in ("detail 5-notes.pdf", "DETAIL 5-NOTES.PDF", "detail 5-notes.pdf.", "detail 5-notes.pdf-",
                     "door schedule 5-notes.pdf"):
            self.detail(NO_DETAIL, text, **changes)
        self.detail(None, "detail 5-notes.pdf")
        # With an underscore after it the word is no longer read as that file.
        self.detail(None, "detail 5-notes.pdf_", **changes)


class NonSheetIds(Checking):
    def test_refused_after_each_keyword(self):
        for text in ("drawing kx123", "drawing KX123", "dwg KX123", "sheet Kx123", "plan no. KX123",
                     "plan kx123", "drawing no. KX123"):
            self.drawing(NO_DRAWING, text)

    def test_only_after_a_keyword(self):
        self.drawing(None, "KX123")
        self.drawing(None, "drawing KX123, KX123")
        self.drawing(None, "drawing KX123, drawing 7731")

    def test_the_pattern_matches_the_whole_id(self):
        for ident in ("kx123a", "akx123"):
            self.drawing(None, "drawing " + ident)
        for ident in ("kx12a", "17731", "akx12"):
            self.drawing(None, "drawing " + ident, non_sheet_ids=r"kx\d+|77\d\d")
        for ident in ("kx12", "7731"):
            self.drawing(NO_DRAWING, "drawing " + ident, non_sheet_ids=r"kx\d+|77\d\d")

    def test_a_code_run_on_from_its_keyword_counts(self):
        self.drawing(None, "DWG734", non_sheet_ids=r"\d{3}")
        self.drawing(NO_DRAWING, "DWG 734", non_sheet_ids=r"\d{3}")


class Negation(Checking):
    def test_a_negated_drawing(self):
        for text in ("no drawing 7731", "No dwg 7731", "without sheet 7731", "WITHOUT  plan q7"):
            self.drawing(NO_DRAWING, text)

    def test_a_negated_detail(self):
        for text in ("no detail 5", "No schedule 5", "without door schedule detail 5", "WITHOUT  note 5"):
            self.detail(NO_DETAIL, text)

    def test_a_negated_pair_is_read_from_its_first_word(self):
        # Were the pair not read whole, its second word would serve alone and the "no" would be missed.
        for text in ("no door detail 5", "no door detail: 5", "no door detail : 5", "no door detail #: 5"):
            self.detail(NO_DETAIL, text)

    def test_what_is_no_negation(self):
        for text in ("piano drawing 7731", "no, drawing 7731", "not drawing 7731", "no new drawing 7731"):
            self.drawing(None, text)
        self.detail(None, "piano detail 5")

    def test_a_negated_keyword_does_not_refuse_a_code_or_file(self):
        for text in ("no drawing Q-734", "no plot.pdf"):
            self.drawing(None, text)


class DetailKeywords(Checking):
    def test_each_first_word(self):
        for word in ("door", "room", "panel", "opening", "window", "finish", "ceiling", "sprinkler",
                     "equipment", "fixture", "partition", "wall", "frame"):
            self.detail(None, "%s schedule detail 5" % word)

    def test_each_second_word(self):
        # "door schedule detail 5" above stands for "schedule".
        for word in ("detail", "section", "elevation", "callout"):
            self.detail(None, "door %s item 5" % word)

    def test_each_word_between_a_pair_and_its_id(self):
        for between in (" detail ", " item ", " line ", " row ", " mark ", " no ", " no. ", " number ", " #: ",
                        ": ", " "):
            self.detail(None, "door detail%s5" % between)

    def test_each_word_between_schedule_and_its_id(self):
        for between in (" item ", " line ", " row ", " mark ", " no ", " no. ", " number ", " #: ", ": ", " : ",
                        " "):
            self.detail(None, "schedule%s5" % between)

    def test_each_single_keyword(self):
        for word in ("detail", "section", "elevation", "callout", "grid line", "gridline", "grid", "column line",
                     "wall type", "partition type", "door mark", "room mark", "keynote", "note", "DETAIL"):
            self.detail(None, "%s 5" % word)

    def test_each_word_between_a_single_keyword_and_its_id(self):
        for between in (" no ", " no. ", " number ", " #: ", ": ", " : ", " # "):
            self.detail(None, "detail%s5" % between)

    def test_not_keywords(self):
        for text in ("details 5", "subdetail 5", "schedules 5", "column 5", "wall 5", "door 5", "type 5",
                     "mark 5", "item 5", "detail", "detail5"):
            self.detail(NO_DETAIL, text)

    def test_a_word_run_on_is_not_split(self):
        for text in ("door detail5", "door detail noK", "door detail numberK", "schedule noK", "schedule numberK",
                     "schedule5", "detail noK", "detail numberK"):
            self.detail(NO_DETAIL, text)

    def test_a_single_letter_after_a_slash(self):
        for text in ("detail 5/K", "detail K/m"):
            self.detail(NO_DETAIL, text)
        for text in ("detail 5/KM", "detail 5/K7", "detail 5/7"):
            self.detail(None, text)


class DetailId(Checking):
    def test_anything_with_a_digit(self):
        for ident in ("5", "5a", "K7", "k-7", "5.2", "5_b", "2031", "2031-04-09a"):
            self.detail(None, "detail " + ident)

    def test_a_bare_iso_date(self):
        for date in ("2031-04-09", "2031-4-9", "2031-04-09."):
            self.detail(NO_DETAIL, "detail " + date)

    def test_placeholders(self):
        for ident in ("XX", "TBD-5", "tbd5", "TBA-5", "tba5", "TBD", "unknown", "none"):
            self.detail(NO_DETAIL, "detail " + ident)

    def test_marks_without_digits(self):
        for mark in ("K", "K.", "KZ", "F-G", "FH-JK", "F-JK"):
            self.detail(None, "detail " + mark)

    def test_not_marks(self):
        for mark in ("k", "kz", "Kz", "KZW", "f-g", "FHM-J", "F-JKM", "K_", "K_M", "iii", "west"):
            self.detail(NO_DETAIL, "detail " + mark)

    def test_roman_numerals(self):
        for numeral in ("II", "III", "IV", "VI", "VII", "VIII", "IX", "XI", "XII"):
            self.detail(None, "detail " + numeral)
        for numeral in ("XIII", "XIV", "XVI"):
            self.detail(NO_DETAIL, "detail " + numeral)

    def test_refused_two_letter_marks(self):
        for mark in ("AM", "AN", "AS", "AT", "BY", "DO", "GO", "IF", "IN", "IS", "NA", "NO", "OF", "OK", "ON",
                     "OR", "PM", "SO", "TB", "TO", "UP"):
            self.detail(NO_DETAIL, "detail " + mark)


class Distinct(Checking):
    def test_the_same_id_twice(self):
        self.gives(NOT_DISTINCT, "Estates Office drawing 7731, detail 7731")
        self.gives(NOT_DISTINCT, "Estates Office drawing Q7, detail q7")
        self.gives(NOT_DISTINCT, "Estates Office drawing 7731, detail 7731.")
        self.gives(NOT_DISTINCT, "Estates Office Q-734, detail q-734")

    def test_one_place_read_twice(self):
        # The sheet code lies inside the detail: two ids, one place.
        self.gives(NOT_DISTINCT, "Estates Office, detail Q-734-b")

    def test_either_order(self):
        self.gives(None, "Estates Office, detail 5, drawing 7731")
        self.gives(None, "Estates Office, drawing 7731, detail 5")

    def test_one_distinct_pair_is_enough(self):
        self.gives(None, "Estates Office drawing 7731, detail 7731, detail 5")
        self.gives(None, "Estates Office drawing 55, detail 55, drawing 7731")


class WholeIds(Checking):
    """An id cut short would differ from, or match, the id beside it."""

    def same(self, drawing, detail):
        self.gives(NOT_DISTINCT, "Estates Office, %s, %s" % (drawing, detail))

    def test_a_prefixed_id_keeps_what_follows_its_digit(self):
        for ident in ("77.31", "77-31", "77_31", "77.x", "77-x", "77_x"):
            for drawing in ("drawing ", "plan no. "):
                self.same(drawing + ident, "detail " + ident)
        for ident in ("q7.x", "q7-x", "q7_x"):
            self.same("plan " + ident, "detail " + ident)

    def test_a_slash_belongs_to_a_prefixed_id(self):
        # The detail cannot hold the slash, so its id is the part before it and differs from the whole.
        for drawing, detail in (("drawing 77/31", "77"), ("drawing 77/x", "77"), ("plan no. 77/x", "77"), ("plan q7/x", "q7")):
            self.gives(None, "Estates Office, %s, detail %s" % (drawing, detail))

    def test_marks_before_the_digit_of_a_prefixed_id(self):
        for ident in ("q.x7", "q_x7", "q/x7", "q-x7"):
            self.drawing(None, "drawing " + ident)
            self.drawing(None, "plan no. " + ident)

    def test_the_shortest_and_longer_ids_after_plan_and_a_number_word(self):
        for ident in ("77", "qz-v7", "7731-qz-v"):
            self.drawing(None, "plan no. " + ident)

    def test_a_detail_id_after_each_kind_of_keyword(self):
        for keyword in ("door detail", "schedule", "detail"):
            for ident in ("77", "77.31", "77-31", "77_31"):
                self.same("drawing " + ident, "%s %s" % (keyword, ident))

    def test_a_drawing_file_is_known_by_its_whole_name(self):
        self.same("7731.pdf", "detail 7731.pdf")
        self.gives(None, "Estates Office, 7731.pdf, detail 7731")
        self.drawing(None, "xy.z.pdf")

    def test_the_detail_ids_case_is_not_told_apart(self):
        self.same("drawing q7", "detail Q7")

    def test_a_sheet_code_does_not_end_at_a_point(self):
        self.same("Q-734.x", "detail q-734")


class Overlap(Checking):
    def test_a_drawing_holds_its_keyword_and_a_detail_its_keyword(self):
        self.gives(NOT_DISTINCT, "Estates Office, drawing 77-note 5")
        self.gives(NOT_DISTINCT, "Estates Office, detail 5-drawing 7731")

    def test_a_refused_match_does_not_end_the_reading(self):
        self.drawing(None, "no drawing 7711, drawing 7731")
        self.detail(None, "no detail 9, detail 5")


class Spacing(Checking):
    def test_marks_and_spaces_before_a_prefixed_id(self):
        for prefix in ("drawing", "drawing no", "drawing no.", "plan no", "plan no."):
            for between in (" #", "  : ", " :  ", "  # ", " #  ", "   "):
                self.drawing(None, "%s%s7731" % (prefix, between))
        self.drawing(None, "drawing  7731")
        self.drawing(None, "drawing  no. 7731")
        self.drawing(NO_DRAWING, "drawing  no. KX123")

    def test_marks_and_spaces_before_a_detail_id(self):
        for keyword in ("door detail", "door detail item", "schedule", "schedule item", "detail", "detail no."):
            for between in (":", " #", "  : ", " :  "):
                self.detail(None, "%s%s5" % (keyword, between))

    def test_a_mark_touching_its_keyword_takes_no_colon_after_it(self):
        for text in ("door detail#: 5", "schedule#: 5", "detail#: 5"):
            self.detail(NO_DETAIL, text)

    def test_keywords_of_two_words(self):
        for text in ("door  section item 5", "door detail  item 5", "schedule  item 5", "grid  line 5",
                     "column  line 5", "wall  type 5", "partition  type 5", "door  mark 5", "room  mark 5",
                     "grid  number 5"):
            self.detail(None, text)
        for text in ("doorsection item 5", "scheduleitem 5", "columnline 5", "walltype 5", "partitiontype 5",
                     "doormark 5", "roommark 5"):
            self.detail(NO_DETAIL, text)


class Edges(Checking):
    def test_a_letter_point_and_one_digit_is_no_code(self):
        self.drawing(NO_DRAWING, "K.7")

    def test_a_slash_then_a_letter_with_more_after_it(self):
        for text in ("detail 5/K.", "detail 5/K_", "detail 5/K-"):
            self.detail(None, text)

    def test_a_mark_with_a_hyphen_at_its_end(self):
        for text in ("detail KZ-", "detail NA-"):
            self.detail(NO_DETAIL, text)
        # One letter and its hyphen are read as a two-letter mark.
        self.detail(None, "detail K-")

    def test_only_four_two_and_two_digits_make_a_date(self):
        for ident in ("203-04-09", "12031-04-09", "2031--09", "2031-004-09", "2031-04-009", "2031-04-"):
            self.detail(None, "detail " + ident)

    def test_a_placeholder_is_refused_only_at_the_start(self):
        self.detail(None, "detail 7-TBD")

    def test_marks_after_an_excluded_file_are_no_part_of_its_name(self):
        for text in ("detail 5-notes.pdf-_", "detail 5-notes.pdf._"):
            self.detail(NO_DETAIL, text, intake_files=("5-notes.pdf",))

    def test_excluded_files_of_other_shapes(self):
        # An id that only starts inside the file's name is not that file.
        self.drawing(None, "drawing 55-notes.pdf/7731", intake_files=("55-notes.pdf",))
        self.drawing(NO_DRAWING, "plot-Q734.pdf", intake_files=("a-notes.md", "plot-Q734.pdf"))
        self.drawing(NO_DRAWING, "plot.Q734.md", intake_files=("plot.Q734.md",))
        self.detail(NO_DETAIL, "detail 7.md", intake_files=("7.md",))
        # Behind an underscore the whole name is not read, so the code in it counts.
        self.drawing(None, "_plot-Q734.md", intake_files=("plot-Q734.md",))


if __name__ == "__main__":
    unittest.main()
