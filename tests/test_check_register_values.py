"""The made-up values the evidence-check tests pass in, and what `EvidenceRules` refuses."""
import dataclasses
import unittest

from facility_pack.check_register import EvidenceRules, check_facilities_drawing, check_manufacturer_doc

VALUES = {
    "intake_files": ("intake-digest.md", "Survey_Notes.pdf"),
    "scaled_plan_files": ("sketch-plan.svg", "Overview_Plan.jpg"),
    "scale": 0.07,
    "record_name": "Site Ledger",
    "drawing_authority": "Estates Office",
    "non_sheet_ids": r"kx\d+",
    "own_acronyms": frozenset({"QRV"}),
}


def rules(**changes):
    return EvidenceRules(**dict(VALUES, **changes))


TEXTS = ("record_name", "drawing_authority", "non_sheet_ids")
NAMES = ("record_name", "drawing_authority")
LISTS = ("intake_files", "scaled_plan_files", "own_acronyms")
A_GOOD_ENTRY = {"intake_files": "digest.md", "scaled_plan_files": "sketch.svg", "own_acronyms": "QRV"}

NO_LOCATOR = "missing retrievable document locator (file name, document/part/catalog/serial ID, revision, or URL)"
NO_DRAWING = "missing identifiable drawing or sheet identifier"
A_DRAWING = "Estates Office sheet B-317, detail 4"


class Refusals(unittest.TestCase):
    def refused(self, message, **changed):
        with self.assertRaises(ValueError) as e:
            rules(**changed)
        self.assertEqual(str(e.exception), message)


class ValuesAreRequired(unittest.TestCase):
    def test_no_field_has_a_default(self):
        self.assertEqual([f.name for f in dataclasses.fields(EvidenceRules)],
                         ["intake_files", "scaled_plan_files", "scale", "record_name", "drawing_authority",
                          "non_sheet_ids", "own_acronyms"])
        for left_out in VALUES:
            with self.subTest(left_out=left_out), self.assertRaisesRegex(TypeError, left_out):
                EvidenceRules(**{k: v for k, v in VALUES.items() if k != left_out})

    def test_neither_check_has_default_rules(self):
        for check in (check_manufacturer_doc, check_facilities_drawing):
            for source in ("", A_DRAWING):
                with self.subTest(check=check.__name__, source=source), self.assertRaisesRegex(TypeError, "rules"):
                    check(source)


class RefusedTexts(Refusals):
    def test_blank(self):
        for name in TEXTS:
            for value in ("", "  ", "\t\n"):
                with self.subTest(name=name, value=value):
                    self.refused("%s is blank" % name, **{name: value})

    def test_a_name_must_begin_and_end_with_a_word_character(self):
        for name in NAMES:
            for value in (" Site Ledger", "Site Ledger ", "(Ledger", "Ledger)", ".Ledger", "Ledger.", "-", "Ledger\n"):
                with self.subTest(name=name, value=value):
                    self.refused("%s: %r does not begin and end with a letter or digit, so it would never match"
                                 % (name, value), **{name: value})

    def test_a_digit_an_underscore_one_letter_or_an_accented_letter_may_be_at_an_end(self):
        for name in NAMES:
            for value in ("_Ledger_", "4 Ledger 2", "L", "\u00c9tat Ledger\u00e9"):
                with self.subTest(name=name, value=value):
                    self.assertEqual(getattr(rules(**{name: value}), name), value)

    def test_a_space_at_an_end_of_the_id_pattern(self):
        for value in (" kx", "kx ", "kx\n", "\tkx"):
            with self.subTest(value=value):
                self.refused("non_sheet_ids: %r has a space at an end, so it would never match" % value,
                             non_sheet_ids=value)

    def test_an_id_pattern_that_does_not_compile(self):
        for value, why in (("[", "unterminated character set at position 0"),
                           ("kx(", "missing ), unterminated subpattern at position 2"),
                           # Wrapped as ^(?:...)$ this one would compile.
                           ("a)|(b", "unbalanced parenthesis at position 1"),
                           # Alone this one compiles, and wrapped it does not.
                           ("(?i)kx", "global flags not at the start of the expression at position 4")):
            with self.subTest(value=value):
                self.refused("non_sheet_ids: %r is not a pattern: %s" % (value, why), non_sheet_ids=value)


class RefusedLists(Refusals):
    def test_not_a_list(self):
        for name in LISTS:
            entry = A_GOOD_ENTRY[name]
            for kind, value in (("str", entry), ("empty str", ""), ("bytes", b"QRV"), ("generator", (e for e in [entry])),
                                ("iterator", iter([entry])), ("dict", {entry: 1}), ("None", None), ("int", 3)):
                with self.subTest(name=name, kind=kind):
                    self.refused("%s is a text or another thing that is not a list" % name, **{name: value})

    def test_a_blank_entry(self):
        for name in LISTS:
            for blank in ("", "  ", "\t"):
                with self.subTest(name=name, blank=blank):
                    self.refused("%s has a blank entry" % name, **{name: (A_GOOD_ENTRY[name], blank)})

    def test_a_padded_entry(self):
        for name in LISTS:
            good = A_GOOD_ENTRY[name]
            for value in (" " + good, good + " ", good + "\n", "\t" + good):
                with self.subTest(name=name, value=value):
                    self.refused("%s: %r has a space at an end, so it would never match" % (name, value),
                                 **{name: (good, value)})


class RefusedAcronyms(Refusals):
    def test_more_than_one_word(self):
        for value in ("QR V", "QR\tV", "Q. R."):
            with self.subTest(value=value):
                self.refused("own_acronyms: %r is not one word, so it would never match" % value,
                             own_acronyms=("QRV", value))

    def test_not_upper_case(self):
        for value in ("qrv", "Qrv", "QRv", "123", "&"):
            with self.subTest(value=value):
                self.refused("own_acronyms: %r is not upper case, so it would never match" % value,
                             own_acronyms=("QRV", value))

    def test_a_mark_at_an_end(self):
        for value in (".QRV", "QRV.", "(QRV", "QRV)", "-QRV", "QRV-", "Q.", "QR.V.", "Q.RV."):
            with self.subTest(value=value):
                self.refused("own_acronyms: %r has a mark at an end, so it would never match" % value,
                             own_acronyms=("QRV", value))

    def test_words_that_are_taken(self):
        for value in ("Q", "QRV", "Q-V", "Q&V", "QR7", "_QRV_", "Q.R.", "Q.R.V.", "Q.R.V"):
            with self.subTest(value=value):
                self.assertEqual(rules(own_acronyms=(value,)).own_acronyms, (value,))


class RefusedIntakeFiles(Refusals):
    def assert_refused_file(self, name):
        with self.subTest(name=name):
            self.refused("intake_files: %r could not be excluded from a citation" % name,
                         intake_files=("digest.md", name))

    def assert_taken_file(self, name):
        with self.subTest(name=name):
            self.assertEqual(rules(intake_files=(name,)).intake_files, (name,))

    def test_no_extension_or_one_with_a_mark_in_it(self):
        for name in ("digest", ".md", "digest.", "digest.md-copy", "digest.m d", "digest.md~", "digest.(md)"):
            self.assert_refused_file(name)

    def test_a_name_that_is_not_read_whole(self):
        for name in ("intake digest.md", "_digest.md", "-digest.md", "(digest).md", "notes/digest.md",
                     "notes&digest.md", "r\u00e9sum\u00e9.md",
                     "digest.md notes.md", "digest.md&v2.md"):  # the start alone is a file name
            self.assert_refused_file(name)

    def test_a_name_in_which_a_drawing_check_reads_a_shorter_file(self):
        for extension in ("pdf", "dwg", "dxf", "tif", "tiff", "png", "jpg", "jpeg", "PDF"):
            self.assert_refused_file("sitelog.%s.md" % extension)
        self.assert_refused_file("sitelog.png-old.md")
        self.assert_refused_file("abc.pdf.md")      # three characters are enough for a drawing file's stem

    def test_names_that_are_taken(self):
        for name in ("a.md", "7.md", "digest.v2.md", "intake_digest-3.MD", "Survey_Notes.pdf", "sitelog.tiff",
                     "sitelog.pdfx.md", "ab.pdf.md"):       # a drawing file's stem has three characters or more
            self.assert_taken_file(name)


class AcceptedLists(unittest.TestCase):
    def test_empty_lists(self):
        for name in LISTS:
            for empty in ((), [], set(), frozenset()):
                with self.subTest(name=name, empty=empty):
                    self.assertEqual(getattr(rules(**{name: empty}), name), empty)

    def test_every_list_kind_is_taken_and_read_by_the_checks(self):
        for kind in (tuple, list, set, frozenset):
            with self.subTest(kind=kind.__name__):
                made = rules(**{name: kind([A_GOOD_ENTRY[name]]) for name in LISTS})
                for name in LISTS:
                    self.assertIs(type(getattr(made, name)), kind)
                self.assertEqual(check_facilities_drawing(A_DRAWING + ", sketch.svg", made),
                                 "cites the \u00b17 % scaled intake floor-plan excerpt (sketch.svg) rather than a "
                                 "Estates Office drawing")
                listed, empty = rules(intake_files=kind(["tally.pdf"])), rules(intake_files=kind([]))
                for check, source, reason in (
                        (check_manufacturer_doc, "Quillford ZT-8800 data sheet, tally.pdf", NO_LOCATOR),
                        (check_facilities_drawing, "Estates Office, tally.pdf, detail 4", NO_DRAWING)):
                    self.assertEqual(check(source, listed), reason)
                    self.assertIsNone(check(source, empty))


class Frozen(unittest.TestCase):
    def test_no_field_can_be_changed(self):
        made = rules()
        for name in VALUES:
            with self.subTest(name=name), self.assertRaises(dataclasses.FrozenInstanceError):
                setattr(made, name, VALUES[name])
            with self.subTest(name=name, deleted=True), self.assertRaises(dataclasses.FrozenInstanceError):
                delattr(made, name)


class EveryValueIsUsed(unittest.TestCase):
    """Each field but own_acronyms, which neither of these checks reads, changes a result or a message."""

    def differs(self, check, source, given, changed, **change):
        self.assertEqual(check(source, rules()), given)
        self.assertEqual(check(source, rules(**change)), changed)

    def test_intake_files(self):
        self.differs(check_manufacturer_doc, "Quillford ZT-8800 data sheet, Survey_Notes.pdf", NO_LOCATOR, None,
                     intake_files=())
        self.differs(check_facilities_drawing, "Estates Office, Survey_Notes.pdf, detail 4", NO_DRAWING, None,
                     intake_files=())

    def test_scaled_plan_files(self):
        self.differs(check_facilities_drawing, A_DRAWING + ", sketch-plan.svg",
                     "cites the \u00b17 % scaled intake floor-plan excerpt (sketch-plan.svg) rather than a "
                     "Estates Office drawing", None, scaled_plan_files=())

    def test_scale(self):
        message = ("cites the \u00b1%s %% scaled intake floor-plan excerpt (Overview_Plan.jpg) rather than a "
                   "Estates Office drawing")
        self.differs(check_facilities_drawing, A_DRAWING + ", Overview_Plan.jpg", message % "7", message % "12.5",
                     scale=0.125)

    def test_record_name(self):
        # Where the record's name is not stripped, "Ledger" reads as a maker.
        self.differs(check_manufacturer_doc, "Site Ledger, ZT-8800 data sheet, rev. 7", "missing maker", None,
                     record_name="Other Register")

    def test_drawing_authority(self):
        self.differs(check_facilities_drawing, A_DRAWING, None, "missing Works Bureau authority",
                     drawing_authority="Works Bureau")
        self.differs(check_facilities_drawing, "Works Bureau, sketch-plan.svg",
                     "cites the \u00b17 % scaled intake floor-plan excerpt (sketch-plan.svg) rather than a "
                     "Estates Office drawing",
                     "cites the \u00b17 % scaled intake floor-plan excerpt (sketch-plan.svg) rather than a "
                     "Works Bureau drawing", drawing_authority="Works Bureau")

    def test_non_sheet_ids(self):
        self.differs(check_facilities_drawing, "Estates Office drawing kx12, detail 4", NO_DRAWING, None,
                     non_sheet_ids=r"zz\d+")


class HowTheValuesAreMatched(unittest.TestCase):
    def test_an_intake_file_is_excluded_whatever_the_case_of_its_name(self):
        for listed, written in (("Tally_Sheet.md", "Tally_Sheet.md"), ("tally_sheet.md", "Tally_Sheet.md"),
                                ("Tally_Sheet.md", "TALLY_SHEET.MD")):
            with self.subTest(listed=listed, written=written):
                # Left in the text, the file's name would read as a maker.
                self.assertEqual(check_manufacturer_doc("ZT-8800 data sheet, %s, rev. 7" % written,
                                                        rules(intake_files=(listed,))), "missing maker")

    def test_an_intake_file_at_the_end_of_a_url_is_no_locator(self):
        source = "Quillford ZT-8800 data sheet, https://quillford.example/files/Survey_Notes.pdf"
        self.assertEqual(check_manufacturer_doc(source, rules()), NO_LOCATOR)
        self.assertIsNone(check_manufacturer_doc(source, rules(intake_files=())))

    def test_another_file_with_an_intake_files_extension_is_left_in(self):
        self.assertIsNone(check_manufacturer_doc("Quillford ZT-8800 data sheet, leaflet.pdf", rules()))

    def test_a_name_that_only_contains_an_intake_files_name_is_another_file(self):
        for written in ("Tally.mdx", "_Tally.md"):
            with self.subTest(written=written):
                # Left in the text, it reads as the maker.
                self.assertIsNone(check_manufacturer_doc("ZT-8800 data sheet, %s, rev. 7" % written,
                                                         rules(intake_files=("Tally.md",))))

    def test_no_sheet_number_is_read_out_of_an_intake_files_name(self):
        # Two extensions, so that the second file's is read as well as the first's.
        made = rules(intake_files=("digest.md", "B-317.pdf"))
        for written in ("B-317.pdf", "B-317.PDF"):
            with self.subTest(written=written):
                self.assertEqual(check_facilities_drawing("Estates Office, %s, detail 4" % written, made), NO_DRAWING)

    def test_the_record_name_is_text_in_any_case_and_spacing(self):
        for name, written in (("Site Ledger", "SITE LEDGER"), ("Site Ledger", "Site\n   Ledger"),
                              ("Q+A Ledger", "Q+A Ledger")):
            with self.subTest(written=written):
                self.assertEqual(check_manufacturer_doc("%s, ZT-8800 data sheet, rev. 7" % written,
                                                        rules(record_name=name)), "missing maker")

    def test_the_authority_is_text_and_whole_words(self):
        self.assertIsNone(check_facilities_drawing("Q+A Office sheet B-317, detail 4",
                                                   rules(drawing_authority="Q+A Office")))
        for written in ("Estates Officer", "Interestates Office"):
            with self.subTest(written=written):
                self.assertEqual(check_facilities_drawing(written + " sheet B-317, detail 4", rules()),
                                 "missing Estates Office authority")

    def test_the_id_pattern_takes_a_whole_id_in_any_case(self):
        self.assertEqual(check_facilities_drawing("Estates Office drawing KX12, detail 4", rules()), NO_DRAWING)
        for sheet in ("kx12a", "akx12"):
            with self.subTest(sheet=sheet):
                self.assertIsNone(check_facilities_drawing("Estates Office drawing %s, detail 4" % sheet, rules()))


class AcceptedWeakValues(unittest.TestCase):
    """Values that weaken a check and are taken as they are (design D2)."""

    def test_a_scale_that_is_not_a_number_raises_only_when_the_reason_is_built(self):
        for scale in ("not surveyed", None):
            with self.subTest(scale=scale):
                made = rules(scale=scale)
                self.assertIsNone(check_facilities_drawing(A_DRAWING, made))
                with self.assertRaises(TypeError):
                    check_facilities_drawing(A_DRAWING + ", sketch-plan.svg", made)

    def test_a_scaled_plan_entry_need_not_be_a_file_name(self):
        self.assertEqual(check_facilities_drawing(A_DRAWING + ", the old plan", rules(scaled_plan_files=("old plan",))),
                         "cites the \u00b17 % scaled intake floor-plan excerpt (old plan) rather than a "
                         "Estates Office drawing")

    def test_a_pattern_that_matches_no_id(self):
        self.assertIsNone(check_facilities_drawing("Estates Office drawing kx12, detail 4",
                                                   rules(non_sheet_ids=r"(?!)")))

    def test_an_authority_that_is_an_ordinary_citation_word(self):
        self.assertIsNone(check_facilities_drawing("sheet B-317, detail 4", rules(drawing_authority="sheet")))
