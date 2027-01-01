"""The manufacturer's-document check (spec document-evidence), on made-up makers, models and documents."""
import unittest

from facility_pack.check_register import check_manufacturer_doc

from tests.test_check_register_values import rules

EMPTY = "empty source"
KIND = "missing document kind (e.g. data sheet, spec sheet, manual, site requirements, catalog, nameplate)"
LOCATOR = "missing retrievable document locator (file name, document/part/catalog/serial ID, revision, or URL)"
NO_BOTH = "missing maker and model"
NO_MAKER = "missing maker"
NO_MODEL = "missing model"

SITE = "https://quillford.example"

# A maker with no model, and a model with no maker, each with a kind and a locator.
MAKER_ONLY = "Quillford data sheet flyer.pdf "
MODEL_ONLY = "ZT-8800 data sheet flyer.pdf "


def words(text):
    return text.split()


def capital(phrase):
    return " ".join(w[:1].upper() + w[1:] for w in phrase.split())


class Document(unittest.TestCase):
    def check(self, source, expected, **changes):
        with self.subTest(source=source, **changes):
            self.assertEqual(check_manufacturer_doc(source, rules(**changes)), expected)

    def located(self, locator, expected=None):
        """`locator` is the only thing that could serve as one."""
        self.check("Quillford ZT-8800 data sheet " + locator, expected)

    def url(self, rest, expected=None):
        self.located(SITE + rest, expected)


class Reasons(Document):
    def test_a_word_directly_after_model_is_no_maker(self):
        self.check("ZT-8800 model Quillford data sheet flyer.pdf", NO_MAKER)

    def test_a_complete_citation(self):
        self.check("Quillford ZT-8800 data sheet flyer.pdf", None)

    def test_an_empty_source(self):
        for source in ("", "   \n\t", None):
            self.check(source, EMPTY)

    def test_each_part_left_out(self):
        self.check("Quillford ZT-8800 flyer.pdf", KIND)
        self.check("Quillford ZT-8800", KIND)
        self.check("Quillford ZT-8800 data sheet", LOCATOR)
        self.check("ZT-8800 data sheet flyer.pdf", NO_MAKER)
        self.check("Quillford data sheet flyer.pdf", NO_MODEL)
        self.check("data sheet flyer.pdf", NO_BOTH)


class DocumentKinds(Document):
    PHRASES = (
        "site preparation requirements", "pre-installation requirements", "installation requirements",
        "installation requirement", "facility requirements", "facility requirement", "site requirements",
        "site requirement", "product specifications", "product specification", "technical specifications",
        "technical specification", "system specifications", "system specification", "machine specifications",
        "machine specification", "system data sheet", "system datasheet", "technical data sheet",
        "technical datasheet", "technical data", "installation manual", "operator's manual",
        "operators manual", "operator manual", "operating manual", "user's manual", "users manual",
        "user manual", "service manual", "owner's manual", "owners manual", "reference manual",
        "pre-installation guide", "site preparation guide", "installation guide", "user's guide",
        "user guide", "dimensional drawing", "installation drawing", "outline drawing", "ga drawing",
        "data sheet", "datasheet", "spec sheet", "cut sheet", "specifications", "specification", "catalogue",
        "catalog", "brochure", "nameplate", "manual",
    )

    def test_each_phrase_is_a_kind_and_is_no_maker(self):
        for phrase in self.PHRASES:
            for written in (phrase, capital(phrase), phrase.upper()):
                self.check("Quillford ZT-8800 %s flyer.pdf" % written, None)
                self.check("ZT-8800 %s flyer.pdf" % written, NO_MAKER)

    def test_each_phrase_is_removed_whole(self):
        # "model" makes the next word a model; a word left of the phrase would come between them.
        for phrase in self.PHRASES:
            self.check(MAKER_ONLY + "model %s Zorvane" % phrase, None)

    def test_a_phrase_is_read_as_whole_words(self):
        for word in ("datasheets", "manuals", "brochures", "nameplates", "catalogs", "submanual", "data",
                     "drawing", "guide", "requirements", "sheet"):
            self.check("Quillford ZT-8800 %s flyer.pdf" % word, KIND)


class Files(Document):
    def test_each_extension(self):
        for ext in words("pdf png jpg jpeg tif tiff doc docx xls xlsx htm html dwg dxf"):
            self.located("flyer." + ext)
            self.located("FLYER." + ext.upper())

    def test_what_is_no_file_locator(self):
        for name in ("ab.pdf", "flyer.zip", "flyer.md", "flyer.txt", "flyer.pdfx", "flyer"):
            self.located(name, LOCATOR)
        self.located("abc.pdf")

    def test_a_file_named_for_a_placeholder(self):
        for stem in words("anon anonymous blank ditto missing n.a nil none null pending same tba tbd todo "
                          "unattributed unconfirmed undetermined unidentified unk unknown unnamed unrecorded "
                          "unspecified x.x xxx"):
            self.located(stem + ".pdf", LOCATOR)
            self.located(stem.upper() + ".pdf", LOCATOR)

    def test_a_file_name_is_no_maker_or_model(self):
        self.check("data sheet Quillford.pdf ZT-8800", NO_MAKER)
        self.check("Quillford data sheet ZT-8800.pdf", NO_MODEL)


class FileNameCharacters(Document):
    def test_digits_dots_and_where_a_name_begins(self):
        self.located("123.pdf")
        self.located("q.b.pdf")
        self.check("data sheet aq 77.PDF.pdf", NO_BOTH)
        self.located("_quill.pdf", LOCATOR)

    def test_an_intake_name_followed_by_another_extension(self):
        for name in ("Survey_Notes.pdf.md", "SURVEY_NOTES.PDF.md"):
            self.located(name, LOCATOR)


class PrefixedIds(Document):
    def test_each_prefix(self):
        for prefix in words("doc document pub publication cat catalog catalogue dwg drawing bulletin form lit "
                            "literature p/n s/n"):
            self.located(prefix + " 4471")
            self.located(prefix.upper() + ": 4471")

    def test_each_way_of_writing_the_number(self):
        for written in ("Doc No. 4471", "Doc no 4471", "Doc number 4471", "Doc # 4471", "Doc#4471", "Doc.4471",
                        "Doc. 4471", "Doc:4471", "Doc #: 4471", "Doc No.4471", "Doc No: 4471", "Doc QK/44.7-b",
                        "P/N:4471", "S/N#4471"):
            self.located(written)

    def test_part_item_and_serial_need_a_number_word(self):
        for prefix in ("Part", "Item", "Serial"):
            for written in (" No.", " no", " number", " #", ". No."):
                self.located(prefix + written + " 4471")
            self.located(prefix + " 4471", LOCATOR)

    def test_an_id_has_a_digit_and_a_known_prefix(self):
        for written in ("Doc QKX", "Doc", "Docket 4471", "Sheet 4471", "Ref 4471", "Doc4471", "4471"):
            self.located(written, LOCATOR)

    def test_the_id_is_no_model(self):
        self.check("Quillford data sheet Doc ZT-8800", NO_MODEL)


class PrefixedIdSpacing(Document):
    def test_extra_spaces(self):
        for written in ("Doc  No. 4471", "Part  # 4471", "Serial  No 4471", "Doc   4471", "Doc  : 4471",
                        "Doc:  4471", "Doc:\n4471", "Part.  No. 4471"):
            self.located(written)

    def test_no_space(self):
        for written in ("Doc.No. 4471", "Part.No. 4471"):
            self.located(written)
        self.located("Docno. 4471", LOCATOR)

    def test_a_number_word_needs_its_separator(self):
        for written in ("P/N4471", "S/N4471", "Part #a7B."):
            self.check("data sheet " + written, LOCATOR)

    def test_a_prefix_is_a_whole_word(self):
        for written in ("Quilldoc 4471", "xp/n 4471", "Partno. 4471", "SerialNo. 4471"):
            self.located(written, LOCATOR)

    def test_the_characters_of_an_id(self):
        for written in ("Doc A7", "Doc 47", "Doc A.7", "Doc A_7", "Doc 4471_b"):
            self.located(written)
        self.located("Doc 7", LOCATOR)

    def test_the_whole_id_is_removed(self):
        # What is left of an id would read as the maker.
        for mark in "./_-":
            self.check(MODEL_ONLY + "Doc 4471%sBrim" % mark, NO_MAKER)
        self.check("Doc.# T7 Quillford ZT-8800 data sheet", None)


class Revisions(Document):
    def test_each_form(self):
        for written in ("Rev 07", "Revision 07", "Ed 2022", "Edition 2022", "Ver 3.7", "Version 3.7",
                        "rev. 2025-06", "REV.07", "Rev :3", "Rev. : 3", "Rev #3", "Rev K", "Rev. K", "Rev.K", "Rev KM",
                        "Edition C", "Version D"):
            self.located(written)

    def test_what_is_no_revision(self):
        for written in ("Rev NA", "Rev TB", "Rev NO", "Rev ABC", "Rev k", "Rev K.c", "Rev K/c", "Rev",
                        "reviewed 4", "verbal 4", "edge 4", "Rev4", "Rev: 3", "Rev#3"):
            self.located(written, LOCATOR)

    def test_the_code_is_no_model(self):
        self.check("Quillford data sheet Rev 07", NO_MODEL)


class RevisionCharacters(Document):
    def test_extra_spaces(self):
        self.located("Rev  07")
        self.located("Ver  # 3")

    def test_marks_inside_a_code(self):
        for written in ("Rev .4", "Rev _1", "Rev -4", "Rev A.1", "Rev A_1", "Rev A-1"):
            self.located(written)

    def test_the_whole_code_is_removed(self):
        # What is left of a code would read as the model, or as the maker.
        for written in ("Rev A.1", "Rev A_1", "Rev 7.T1", "Rev 7_T1", "Rev 7-T1"):
            self.check(MAKER_ONLY + written, NO_MODEL)
        for mark in "._-":
            self.check(MODEL_ONLY + "Rev 7%sBrim" % mark, NO_MAKER)


class UnderscoreIds(Document):
    def test_an_underscore_id(self):
        self.located("QZ_48213")
        self.located("Q_12345")
        self.located("QZ_4821-B")

    def test_what_is_no_underscore_id(self):
        for written in ("Q_1234", "quill_sheet", "12_34567", "_QZ48213"):
            self.located(written, LOCATOR)

    def test_the_id_is_no_model(self):
        self.check("Quillford data sheet QZ_48213", NO_MODEL)


class UnderscoreIdCharacters(Document):
    def test_which_characters_make_one(self):
        for written in ("qz_48213", "QZ_QZQZ4", "4821482_q", "4_qzqzq", "1_4821Q", "-Q48_448", "Quill_-4b1",
                        "Quill_4-b", "x_Qqz482", "QZ4_QZ_B"):
            self.located(written)

    def test_where_one_begins_and_ends(self):
        for written in (".A48b48_.", "_Aa482b__A48-"):
            self.check("data sheet " + written, LOCATOR)
        for written in ("x48_A_-", "QZQZ_QZ 48213Q"):
            self.located(written, LOCATOR)

    def test_the_whole_id_is_removed(self):
        for written in ("QZ_48213-B7", "QZ_48213_B7"):
            self.check(MAKER_ONLY.replace("flyer.pdf", written), NO_MODEL)

    def test_an_id_ends_at_the_end_of_a_word(self):
        for written in ("_qz- qz48213Q_-", "x.Quill1_-", "x-448-qz48213484_"):
            self.located(written, LOCATOR)
        for written in ("4824821_-4-qz_", "-482_-4qz_"):
            self.check("data sheet " + written, NO_BOTH)


class HyphenatedIds(Document):
    def test_four_segments(self):
        self.located("QX-12-34-AB")
        self.located("Q-1-2-3")

    def test_a_run_of_five_digits(self):
        self.located("QZ-48213")
        self.located("48213-QZ")

    def test_letters_and_digits_then_four_digits(self):
        self.located("QX12-4821")

    def test_two_runs_of_four_digits(self):
        self.located("4821-7730Q")

    def test_short_model_codes_and_other_words_are_none(self):
        for written in ("ZT-310-HQ", "K27-314", "ZQB-7300", "Z-640-HQ", "48213-7730", "QX-AB-CD-EF", "QX1-482"):
            self.located(written, LOCATOR)

    def test_the_only_id_is_the_locator_and_no_model(self):
        self.check("Quillford data sheet QZ-48213", NO_MODEL)

    def test_it_stays_a_model_beside_any_other_locator(self):
        for locator in ("flyer.pdf", "Doc 4471", "Rev 07", "QK_48213", SITE + "/files/qb.pdf"):
            self.check("Quillford QZ-48213 data sheet " + locator, None)

    def test_only_one_of_two_is_taken_and_it_is_the_last(self):
        self.check("Quillford QZ-48213 data sheet QY-51877", None)
        # The last one goes, so that "model" comes before the maker's name.
        self.check("data sheet QZ-48213 model QY-51877 Quillford", NO_MAKER)


class HyphenatedIdCharacters(Document):
    def test_each_form_in_small_letters(self):
        for written in ("qx-12-34-ab", "12-QX-AB-CD", "qx-ab-cd-12", "4-QX-AB-CD", "xa48213-b-b", "48213-qz",
                        "qx12-4821", "Q-4821-7730", "q-4821-7730", "1Q-4821-7730", "4821-7730qz", "QX12-4821AB"):
            self.located(written)

    def test_what_is_none(self):
        # An empty first or later segment, and digit runs one short.
        for written in ("_-AB-12-CD", "4821---x", "__-48213b", "x4bb--482134482", "48-4821bqz",
                        "1Quill4-1482", "-148-4821Q-a__", "-4821-1bQQ", "x4821-482"):
            self.check("data sheet " + written, LOCATOR)
        self.located("4821-7730Q1")
        self.located("x48213A-Q__", LOCATOR)
        self.check("data sheet _1-_4-48213Qx", LOCATOR)

    def test_the_whole_id_is_removed(self):
        for written in ("QX12-4821-Brim", "4821-7730Q-Brim", "QZ-48213-Brim"):
            self.check("ZT-8800 data sheet " + written, NO_MAKER)
        self.check("data sheet .482-48214-AQuill", NO_BOTH)


class Urls(Document):
    SECTIONS = words("about about-us aboutus blog career careers company contact contact-us contactus "
                     "cookie-policy cookies events imprint investor investors jobs legal login news newsroom "
                     "press privacy privacy-policy search signin signup terms terms-of-service terms-of-use")
    LEAVES = words("2d 3d 3d-printers 3d-printing additive-manufacturing all catalog catalogue categories "
                   "category datasheets default docs documentation downloads equipment hardware home index "
                   "industrial-3d-printing library machines main manuals metal overview polymer printers product "
                   "products resources services software solutions specs specifications support systems")
    PAGES = ("", ".html", ".htm", ".php", ".aspx", ".jsp")
    COLLECTIONS = words("datasheet datasheets document documents manual manuals publication publications spec "
                        "specification specifications specs techdocs")
    KEYS = words("asset assetid cat catalog catno doc docid document documentid download drawing dwg file fileid "
                 "filename id item itemid manual model modelid part partno partnumber pdf pn product productid "
                 "pub pubid publication serial sheet sku spec specid")
    EXTS = words("pdf doc docx xls xlsx dwg dxf png jpg jpeg tif tiff")

    def test_a_path_with_an_id(self):
        self.url("/range/qz48213")
        self.located("http://quillford.example/range/qz48213")
        self.located("HTTPS://QUILLFORD.EXAMPLE/range/qz48213")

    def test_a_bare_or_wordy_address(self):
        for rest in ("", "/", "/range", "/range/quillbook", "/#qz48213"):
            self.url(rest, LOCATOR)

    def test_a_host_has_a_dot_and_can_be_read(self):
        self.located("https://quillhost/range/qz48213", LOCATOR)
        self.located("https://[quill/range/qz48213", LOCATOR)

    def test_each_section_that_holds_no_document(self):
        for section in self.SECTIONS:
            self.url("/%s/qz48213" % section, LOCATOR)
            self.url("/%s/qz48213" % section.upper(), LOCATOR)
            self.url("/qz48213/" + section, LOCATOR)

    def test_each_landing_leaf(self):
        for leaf in self.LEAVES:
            self.url("/qz48213/" + leaf, LOCATOR)
            self.url("/qz48213/%s/" % leaf.upper(), LOCATOR)

    def test_each_page_ending(self):
        for ending in self.PAGES:
            self.url("/news%s/qz48213" % ending, LOCATOR)
            self.url("/qz48213/index" + ending, LOCATOR)
            self.url("/manuals%s/quillbook" % ending)
        self.url("/qz48213/index.xml")

    def test_a_year_or_2d_or_3d_is_no_id(self):
        for leaf in ("1999", "2024", "kit-2024", "2d-kit", "3D-kit", "4d-kit"):
            self.url("/range/" + leaf, LOCATOR)
        for leaf in ("1850", "v2024", "20245", "5d-kit", "a3d", "4-kit-3d"):
            self.url("/range/" + leaf)

    def test_each_collection_segment(self):
        for segment in self.COLLECTIONS:
            self.url("/%s/quillbook" % segment)
            self.url("/%s/range/quillbook" % segment.upper())
            self.url("/%s/abc" % segment)
            self.url("/%s/qb" % segment, LOCATOR)
        self.url("/quillbook/manual-x", LOCATOR)

    def test_each_query_key(self):
        for key in self.KEYS:
            self.url("/?%s=48213" % key)
            self.url("/?%s=48213" % key.upper())

    def test_a_query_key_with_marks(self):
        for key in ("doc_id", "part-no", "Part_Number"):
            self.url("/?%s=48213" % key)

    def test_a_query_value_of_words_and_a_mark(self):
        self.url("/?doc=QZ-blue")
        self.url("/?doc=q_bl")
        for value in ("quillbook", "a-b", "about-us", "3d-printing", "2024", "3d", "-blue", ""):
            self.url("/?doc=" + value, LOCATOR)
        for value in ("contact-us", "cookie-policy", "privacy-policy", "terms-of-service", "terms-of-use"):
            self.url("/?doc=" + value, LOCATOR)
        self.url("/?view=48213", LOCATOR)
        self.url("/?view=QZ-blue", LOCATOR)

    def test_a_query_serves_where_the_path_does_not(self):
        for path in ("", "/en", "/news/qz", "/range/index", "/range/quillbook"):
            self.url(path + "?docid=48213")

    def test_tracking_keys_are_not_read(self):
        for prefix in ("utm_", "mc_", "pk_", "hsa_", "ga_", "_"):
            self.url("/?%sx=quillbook.pdf" % prefix, LOCATOR)
            self.url("/?%sx=quillbook.pdf" % prefix.upper(), LOCATOR)
        self.url("/?x=quillbook.pdf")
        self.url("/?x=QUILLBOOK.PDF")

    def test_each_document_extension(self):
        for ext in self.EXTS:
            self.url("/files/quillbook." + ext)
            self.url("/files/QUILLBOOK." + ext.upper())
            self.url("/news/qb." + ext)
            self.url("/?x=lib/quillbook." + ext)

    def test_a_document_file_in_a_url_needs_a_name(self):
        for rest in ("/files/q.pdf", "/files/unknown.pdf", "/?x=q.pdf", "/?x=unknown.pdf", "/?x=lib/tbd.pdf",
                     "/files/quillbook.zip"):
            self.url(rest, LOCATOR)
        self.url("/files/qb.pdf")
        self.url("/?x=qb%2Epdf")
        self.url("/files/qb%2Epdf")

    def test_a_placeholder_leaf(self):
        for word in words("anon anonymous blank ditto missing n.a na nil none null pending same tba tbd todo "
                          "unattributed unconfirmed undetermined unidentified unk unknown unnamed unrecorded "
                          "unspecified xx xxx"):
            self.url("/qz48213/" + word, LOCATOR)
            self.url("/manuals/%s.html" % word.upper(), LOCATOR)

    def test_locale_segments_at_the_start(self):
        for locale in words("en-gb pt_BR en us uk gb de fr es it pt nl sv no da fi pl cs ja ko zh ru"):
            self.url("/" + locale, LOCATOR)
            self.url("/%s/range/qz48213" % locale)
            self.url("/%s?docid=48213" % locale)

    def test_an_intake_file_anywhere_in_a_url(self):
        for rest in ("/qz48213/Survey_Notes.pdf", "/qz48213/SURVEY_NOTES.PDF", "/qz48213/Survey%5FNotes.pdf",
                     "/Survey_Notes.pdf/qz48213", "/range/qz48213?x=intake-digest.md",
                     "/range/qz48213#intake-digest.md", "/old-intake-digest.md-copy/qz48213",
                     "/?docid=48213&x=Survey_Notes.pdf"):
            self.url(rest, LOCATOR)
        self.check("Quillford ZT-8800 data sheet %s/qz48213/Survey_Notes.pdf" % SITE, None, intake_files=())

    def test_punctuation_after_a_url_is_not_part_of_it(self):
        for end in (".", ":", "...", ")", ").", ".)", ",", ";"):
            self.url("/files/qb.pdf" + end)
            self.url("/qz48213/home" + end, LOCATOR)
        self.located("(see %s/files/qb.pdf)" % SITE)
        self.url("/files/qb_(2).pdf")

    def test_a_url_is_no_maker_or_model(self):
        self.check("data sheet flyer.pdf ZT-8800 https://Quillford.example/", NO_MAKER)
        self.check("Quillford data sheet %s/range/qz48213" % SITE, NO_MODEL)
        self.check("Quillford data sheet flyer.pdf https://ZT-8800.example/", NO_MODEL)


class UrlEdges(Document):
    def test_what_ends_a_url(self):
        # What follows the mark is not part of the URL, and reads as the maker.
        for mark in (",", ";", "<", ">", '"', "'", " ", "\n"):
            self.check("ZT-8800 data sheet %s/files/qb.pdf%sBrim" % (SITE, mark), None)

    def test_a_scheme_with_nothing_after_it_is_no_url(self):
        self.check("ZT-8800 data sheet flyer.pdf Https://", None)

    def test_no_host(self):
        self.located("https://u@", LOCATOR)

    def test_brackets(self):
        self.url("/?x=(qb.pdf)", LOCATOR)
        self.url("/manuals/q()")
        self.url("/files/qb).pdf")
        self.check("data sheet flyer.pdf ZT-8800 https:///)Brim", NO_MAKER)

    def test_a_year_with_a_capital_or_a_letter_beside_it(self):
        for leaf in ("V2024", "2024V", "2024v"):
            self.url("/range/" + leaf)

    def test_a_locale_segment_is_passed_over_only_at_the_start(self):
        self.url("/manuals/qz48213/en")

    def test_query_values_of_letters_and_a_mark(self):
        for value in ("qz-BLUE", "QZ-2024", "QZ-bl_ue", "QZ-bl-ue", "%20QZ-blue"):
            self.url("/?doc=" + value)
        for value in ("abc-", "ABOUT-US"):
            self.url("/?doc=" + value, LOCATOR)

    def test_a_query_is_decoded_before_it_is_split(self):
        self.url("/?x=a%26doc=48213")
        self.url("/?docid=48213&x=Survey%5FNotes.pdf", LOCATOR)

    def test_a_fragment_is_decoded(self):
        self.url("/range/qz48213#%53urvey_Notes.pdf", LOCATOR)

    def test_spaces_and_case_in_a_query(self):
        self.url("/?%20=quillbook.pdf", LOCATOR)
        self.url("/?%20utm_x=quillbook.pdf", LOCATOR)
        self.url("/?%20doc=48213")
        self.check("Quillford ZT-8800 data sheet %s/?x=SURVEY_NOTES.PDF" % SITE, LOCATOR)

    def test_a_placeholder_written_with_a_space(self):
        self.url("/?x=un%20known.pdf", LOCATOR)
        self.url("/files/un%20known.pdf", LOCATOR)


class PlaceholderWords(Document):
    def test_each_word_is_no_maker_and_no_model(self):
        for word in words("anon anonymous blank ditto missing na nil none null pending same tba tbd todo "
                          "unattributed unconfirmed undetermined unidentified unk unknown unnamed unrecorded "
                          "unspecified xx xxx"):
            self.check(MODEL_ONLY + capital(word), NO_MAKER)
            self.check(MAKER_ONLY + "model " + word.upper(), NO_MODEL)

    def test_words_that_begin_tbd_or_tba(self):
        for word in ("Tbdx", "TBA2", "tbd-later"):
            self.check(MODEL_ONLY + capital(word), NO_MAKER)
            self.check(MAKER_ONLY + "model " + word, NO_MODEL)


class Removed(Document):
    def test_an_intake_file_is_no_locator(self):
        for name in ("Survey_Notes.pdf", "survey_notes.PDF", "intake-digest.md"):
            self.located(name, LOCATOR)
        self.check("Quillford ZT-8800 data sheet Survey_Notes.pdf", None, intake_files=())
        self.located("Old-Survey_Notes.pdf")

    def test_an_intake_file_is_no_maker(self):
        self.check(MODEL_ONLY + "Survey_Notes.pdf", NO_MAKER)
        self.check(MODEL_ONLY + "Quillford-Digest.md", NO_MAKER, intake_files=("quillford-digest.md",))
        self.check(MODEL_ONLY + "Quillford-Digest.md", None)

    def test_the_record_clause(self):
        for clause in ("Site Ledger", "site   ledger", "SITE LEDGER", "Site Ledger, sources",
                       "Site Ledger §4", "Site Ledger §4.2.1", "Site Ledger #17", "Site Ledger, sources §4.2 #17"):
            self.check(MODEL_ONLY + clause, NO_MAKER)
            self.check(MAKER_ONLY + clause, NO_MODEL)
            self.located(clause, LOCATOR)

    def test_the_record_name_is_the_callers(self):
        self.check(MODEL_ONLY + "Site Ledger", None, record_name="Plant Book")
        self.check(MODEL_ONLY + "Site Ledgers", None)
        self.check(MAKER_ONLY + "Plant Book #17", NO_MODEL, record_name="Plant Book")


class RemovedLeavesASpace(Document):
    def test_an_id_is_read_across_what_was_taken_out(self):
        for taken in (SITE, "Site Ledger", "5 mm", "Survey_Notes.pdf"):
            self.check("Quillford ZT-8800 data sheet Doc %s 4471" % taken, None)

    def test_a_word_is_read_across_what_was_taken_out(self):
        for written in ("accessed manual 2024", "accessed 2024-03-15 2024", "p. N/A 12",
                        "accessed flyer.pdf 2024"):
            self.check(MAKER_ONLY + written, NO_MODEL)
        # Here the hyphenated id is the only locator, and is taken out before the year is read.
        self.check("Quillford data sheet accessed QZ-48213 2024", NO_MODEL)

    def test_what_is_on_both_sides_stays_apart(self):
        self.check(MODEL_ONLY + "In~5mm&Co", NO_MAKER)
        # Once the id is out, "Rev KM" is read as a revision.
        self.check(MODEL_ONLY + "Rev Doc 4471 KM", NO_MAKER)

    def test_the_record_name_is_a_whole_word(self):
        self.check(MODEL_ONLY + "xSite Ledger", None)
        self.check(MODEL_ONLY + "Q+A  Ledger", NO_MAKER, record_name="Q+A Ledger")

    def test_the_record_clause_with_each_part_written_apart_or_close(self):
        self.check(MAKER_ONLY + "SiteLedger", None)
        for clause in ("Site Ledger ,sources", "Site Ledger , sources", "Site Ledger,  sources",
                       "Site Ledger§58.12.13x", "Site Ledger ,sources §58.12.135", "Site Ledger  ,  sources #7",
                       "Site Ledger  §4.2x", "Site Ledger \n§58.12.13x",
                       "Site Ledger#17x", "Site Ledger  #17x", "Site Ledger §58", "Site Ledger #175"):
            self.check(MAKER_ONLY + clause, NO_MODEL)

    def test_an_intake_extension_ends_a_whole_name(self):
        for name in ("_A.MD-a", "-Quill.MD_"):
            self.check(MODEL_ONLY + name, None, intake_files=("quill.md", "a.md"))

    def test_intake_files_of_two_extensions(self):
        self.check(MODEL_ONLY + "A.MD", NO_MAKER, intake_files=("a.md", "b.pdf"))
        self.check("data sheet Old Brim.pdf", NO_MODEL, intake_files=("Quill.MD",))
        self.check("data sheet -quill.md.pdf", LOCATOR, intake_files=("Quill.MD",))
        self.check("Quillford data sheet b.pdf.pdf", NO_MODEL, intake_files=("a.md", "b.pdf"))


class SecondPass(Document):
    def test_an_intake_file_encoded_twice_in_a_query(self):
        # The query is decoded once for the whole URL and again when it is split.
        self.url("/?x=Survey%255FNotes.pdf", LOCATOR)

    def test_an_approximate_size_between_a_prefix_and_its_number(self):
        for size in ("\u00b15 mm", "\u00b1 5 mm", "~5 mm", "~ 5 mm"):
            self.located("Doc %s 4471" % size)

    def test_a_full_stop_after_a_url_stays(self):
        self.located("Doc %s. 4471" % SITE, LOCATOR)

    def test_an_accented_letter_continues_a_word(self):
        self.located("Doc 4471\u00e9", LOCATOR)
        # No word boundary after the year, so it is no access year and reads as a model.
        self.check(MAKER_ONLY + "x\u00a9 2099\u00e9", None)


class Dimensions(Document):
    def gone(self, *dims):
        for dim in dims:
            self.check(MAKER_ONLY + dim, NO_MODEL)

    def test_each_unit(self):
        for unit in words("mm cm m in in. inch inches ft ft. foot feet yd yds SF lb lbs oz kg mg g ton tons VAC "
                          "VDC mV kV V AAC ADC mA kA A kVA VA mW kW MW W kHz MHz GHz Hz psig psia psi mbar bar "
                          "kPa MPa GPa Pa kN N HP CFM SCFM ACFM GPM LPM SLPM BTU BTU/h BTU/hr RPM dB dBA gal mL "
                          "L ph phase ° °C °F °K deg deg. degC degF degK %"):
            self.gone("58 " + unit)

    def test_attached_units(self):
        self.gone("58mm", "58m", "58L", "58%", "58°C", "6ph", "6-ph", "6-phase", "6m", "6l", "58 M", "6 L")

    def test_what_stays(self):
        for kept in ("58", "7L", "58g", "58M", "58 mmx", "58 mm-wide", "58 zorks"):
            self.check(MAKER_ONLY + kept, None)

    def test_the_rest_of_a_unit_goes_with_it(self):
        self.check(MODEL_ONLY + "58 BTU/HR", NO_MAKER)
        self.check(MODEL_ONLY + "58 mm Installation Space", NO_MAKER)
        self.check(MODEL_ONLY + "58 mm Space", None)

    def test_runs_of_sizes(self):
        for sep in ("x", "×", "/", "–", "-", "by"):
            self.gone("600 %s 400 mm" % sep, "600 %s 400 %s 200 mm" % (sep, sep), "60\" %s 40\"" % sep)
        self.gone("± 5 mm", "~5 mm", "1,200.5 mm", "1 1/2\"")

    def test_a_size_is_removed_whole(self):
        # "model" makes the next word a model; anything left of the size would come between them.
        for mark in ("\"", "”", "″", "''", "'", "’", "′"):
            self.check(MAKER_ONLY + "model 60{0} x 40{0} Zorvane".format(mark), None)
            self.check(MAKER_ONLY + "model 60{0} x 40{0} x 20{0} Zorvane".format(mark), None)
        self.check(MAKER_ONLY + "model 58 mm standard Zorvane", None)

    def test_feet_and_inch_marks(self):
        for mark in ("\"", "”", "″", "''", "'", "’", "′"):
            self.gone("58" + mark, "58 " + mark)

    def test_feet_with_inches(self):
        self.gone("4'-6\"", "4’ - 6 1/2”", "4′6″", "4 ft 6 in", "4ft. 6''", "4' 6 in.")

    def test_feet_with_inches_written_close(self):
        self.gone("4ft6\"", "4ft6”", "4ft6''", "4ft6in")
        self.gone("4' 6 1/2 in", "4’ 6 1/2 in", "4′ 6 1/2 in", "4 ft 6 1/2 in")

    def test_fractions_of_an_inch(self):
        for unit in ("\"", "”", "″", "''", " in", " in.", " inch", " inches"):
            self.gone("3/4" + unit)

    def test_a_quoted_model_name_keeps_its_closing_quote(self):
        self.check(MAKER_ONLY + "\"Model 63\"", None)
        self.check(MAKER_ONLY + "“Model 63”", None)
        self.gone("Model 63\"", "Model 63”", "\"x\" Model 63\"", "“x” Model 63”", "\"Model 63''")


class DimensionDetails(Document):
    def gone(self, *dims):
        for dim in dims:
            self.check(MAKER_ONLY + dim, NO_MODEL)

    def stays(self, *kept):
        for text in kept:
            self.check(MAKER_ONLY + text, None)

    def test_a_capital_unit_after_one_digit_is_stripped_unless_it_stands_alone(self):
        self.gone("3MPa", "3MHz", "3LPM", "3MW")

    def test_a_digit_after_the_unit(self):
        self.stays("58mm2")

    def test_numbers_with_commas_and_points(self):
        self.gone("\"1,200,\u20191.5, \u2033", "\"4. '-12,0 1/2 ''\"", "\"1,200 '' by 1,200,0'",
                  "\u201c1,200 11/16 '' x 1,''m\u201d", "\"4 x 600. by 3,0 M-1\u201d")
        self.gone("ZT-~1,200\u00d71.0x58,0ph-1\u201d")
        self.check(MAKER_ONLY + "model 12 11/16' x 12,0\u2019 Zorvane", None)
        self.check(MODEL_ONLY + "ZT-1. ''  g", None)
        self.check(MODEL_ONLY + "\"model 1.5  1/2  x  3, 1/2\"/58. ' Brim", NO_MAKER)

    def test_extra_spaces(self):
        self.gone("\"11/16\u2033\"", "\"1/16 '", "58 1/2 'by58 11/16 'by47\u2019  g\"", "1'  by3,0  1/2\u2033-57.0 1/2'  x  4.''m\u201d",
                  "\u00b11,200\u00d758-4 in.\"")

    def test_marks_left_by_a_size_written_oddly(self):
        self.gone('58 ""', '"3/4  \'\'"', '"12,\u201dby3 1/2 \'\u201d', '\u201c\u00b11,200,  in-1"', '58. 11/16"')
        self.gone('ZT-58 \u20324 11/16"', '600 1/2"\u20134 ""', '"model 12, 1/2\u2019 x 1 1/2 "\u201d', '"\u00b1 600. ft1\u201d')
        self.check(MODEL_ONLY + '"model 11/16 "\u201d Brim', None)
        self.gone('\u201c12\u201958.0 1/2"', '\u201c1/2 "\u201d', '\u201c58 11/16"x1,""', '"12. 1/2\'\'x12 "by1\u2032')
        self.check(MODEL_ONLY + 'ZT-3 1/2"', None)
        self.check(MODEL_ONLY + "ZT-3/4'\"", None)

    def test_a_fraction_of_an_inch_beside_a_curly_quote(self):
        # The quote left over shows which part of the fraction was read with its mark.
        self.stays("\u201c1/2\u201d\"")

    def test_feet_and_inches_with_wide_spacing(self):
        self.check(MODEL_ONLY + "ZT-1,200 ft1   11/16in.", None)

    def test_where_a_size_begins(self):
        self.stays("x58ft. - 58\"\"", "\u201ca3/4 \u2033")
        self.check(MODEL_ONLY + "a4, BTU/h-a", None)

    def test_a_unit_before_a_hyphen(self):
        self.check(MODEL_ONLY + "\"model 1.5BTU/h-\" Brim", NO_MAKER)

    def test_words_after_a_size(self):
        self.check(MODEL_ONLY + "\"model ~3, l  standard\u201d Brim", NO_MAKER)
        self.check(MODEL_ONLY + "\u201cmodel 3.-ph  installation  space Brim", NO_MAKER)
        self.check(MODEL_ONLY + "\"model 58  mW installationspace\u201d Brim", None)

    def test_three_quote_marks_before_a_closing_one(self):
        self.stays('"a" "Model 63"')


class Dates(Document):
    MONTHS = words("Jan January Feb February Mar March Apr April May Jun June Jul July Aug August Sep Sept "
                   "September Oct October Nov November Dec December")

    def gone(self, *dates):
        for date in dates:
            self.check(MAKER_ONLY + date, NO_MODEL)

    def test_numeric_dates(self):
        self.gone("2024-03-15", "2024/3/5", "1999-12-31", "3/15/2024", "03/05/2024", "2024-03", "2024/11",
                  "3/2024", "11/2024")

    def test_late_months_late_days_and_the_last_century(self):
        self.gone("2024-12-15", "2024/10/31", "2024-01-30", "12/31/1999", "10/30/2024", "3/15/1999",
                  "31 Dec 1999", "30 June 2024", "March 5, 1999", "March 31 2024", "March 30, 2024",
                  "1999-03", "1999/12", "May 1999", "2024-10", "3/1999", "12/1999")

    def test_each_month(self):
        for month in self.MONTHS:
            self.gone("15 %s 2024" % month, "%s 15, 2024" % month, "%s 2024" % month)
        self.gone("15 Jan. 2024", "Jan. 15 2024", "Jan., 2024", "1 MARCH 1999")

    def test_what_is_no_date(self):
        for kept in ("2024", "2024-13", "2024-3", "13/2024", "15 Marchx 2024", "March 1850"):
            self.check(MAKER_ONLY + kept, None)

    def test_each_access_word_before_a_year(self):
        for word in words("accessed retrieved read viewed checked downloaded printed published issued released "
                          "revised modified created archived compiled effective dated updated entered logged "
                          "copyright"):
            self.gone(word + " 2024", capital(word) + ": 1999")

    def test_ways_of_writing_an_access_year(self):
        self.gone("accessed on 2024", "accessed in 2024", "accessed as of 2024", "accessed as of: 2024",
                  "accessed:2024", "accessed 2024-3", "accessed 2024/11", "© 2024", "©1999")

    def test_dotted_and_slashed_placeholders(self):
        for written in ("N/A", "n/a", "T.B.D.", "T.B.D", "T.B.A.", "T.B.A", "N.A.", "N.A"):
            self.gone("model " + written)
            self.check(MAKER_ONLY + "model %s Zorvane" % written, None)


class DateDetails(Document):
    def gone(self, *dates):
        for date in dates:
            self.check(MAKER_ONLY + date, NO_MODEL)

    def stays(self, *kept):
        for text in kept:
            self.check(MAKER_ONLY + text, None)

    def test_extra_spaces(self):
        self.gone("22  Oct 1999", "22 Oct  1999", "Jul  31 2099", "Jul 9,  2024", "Oct,  2099", "June.  20  2020")

    def test_days_and_months_of_twenty_and_more(self):
        self.gone("2024-01/22", "1/25/1999", "22 Oct 1999", "June 20 2020", "5/5/2024")

    def test_no_space(self):
        self.stays("19Nov. 2024", "22 Aug2020", "Jan5 1999", "May 12024", "Aug2024")

    def test_where_a_date_begins_and_ends(self):
        self.stays("x12/2020", "2099/12/", "2020/01-")

    def test_an_access_year_written_close(self):
        # With no space after the word, only the access-year rule can take the date.
        self.gone("accessed2024", "accessed2024-3", "accessed2024-12", "accessed2024/11", "accessed on  2024",
                  "accessed on2024", "accessed as  of 2024")

    def test_what_is_no_access_year(self):
        self.stays("accessedasof :  2099-1", "threadon 2024/5", "read in: 1999-10_", "readin 2099-12-",
                   "readon :2020/x")

    def test_where_a_dotted_placeholder_begins_and_ends(self):
        self.check(MODEL_ONLY + "N/Ax", None)
        self.check("data sheet flyer.pdf ZT-8800 Xn/a", None)

    def test_where_an_internal_locator_ends(self):
        self.stays("p.20_")


class InternalLocators(Document):
    def test_each_form(self):
        for word in words("pp pp. p. page pages sec sec. secs secs. section sections ch ch. chs chap chap. chaps "
                          "chapter chapters fig fig. figs figure figures tbl tbl. table tables"):
            self.check(MAKER_ONLY + word + " 12", NO_MODEL)

    def test_a_range_of_pages(self):
        for written in ("pp. 12-14", "pp. 12–14", "section 4.2", "pages 3,4", "Fig.7"):
            self.check(MAKER_ONLY + written, NO_MODEL)

    def test_what_is_none(self):
        for written in ("p 12", "pg 12", "step 12"):
            self.check(MAKER_ONLY + written, None)


class MakerAndModel(Document):
    def test_each_corporate_word_is_no_maker(self):
        for word in words("ag america bv co company corp corporation engineering gmbh group holdings inc "
                          "incorporated industries instruments international limited llc llp lp ltd nv plc sa "
                          "sas scientific solutions technologies technology usa"):
            self.check(MODEL_ONLY + capital(word), NO_MAKER)
            self.check(MODEL_ONLY + word.upper() + ".", NO_MAKER)
            self.check(MAKER_ONLY + "model " + word.upper(), NO_MODEL)

    # Every generic word. Those that are also a whole document kind are normally removed before the words are read.
    GENERIC = words("""
        a an and as at by citing for from in into of on or per see the to via with
        accessed apr april archived aug august brochure catalog catalogue checked compiled copyright created cut
        data datasheet dated dec december doc docs document documents downloaded drawing drawings dwg ed edition
        effective entered exact facility facilities feb february file form guide id image info information
        installation issued item items jan january jul july jun june label lit literature logged manual mar
        march may model models modified nameplate no note notes nov november number oct october operating
        operator operators owner owners page pages part pdf photo photos plan plate pn por pre preparation
        printed product products pub publication published read record ref reference released requirement
        requirements retrieved rev reviewed revised revision scan sec section sep sept september serial series
        service sheet sheets site sn source sources spec specification specifications specs tag tbd technical
        type unknown updated url user users variant ver verbal version viewed vol volume
        2d 3d accessories accessory additive air arm assembly auto automatic balance base bath bench benchtop
        bin bins blast blaster booth box cabinet cabinets cart chamber chemical chest chiller cleaner collector
        column commercial compact compressor computer console controller cooling crane cutter cutting cylinder
        cylinders deburring desk desktop device digital dispenser display door double draft drain drill drum
        drums dry dryer drying duct dust edge electric electrical electromechanical emergency enclosure
        equipment exhaust extractor eyewash fan fdm feeder filter filtration fixture flammable flammables floor
        frame freezer fume furnace gas grinder grinding hand hardware heater heating heavy high hoist hood
        horizontal hydraulic industrial instrument interim lab laboratory large laser lathe light load locker
        lpbf machine machines machining main manufacturing medium metal metallography meter microscope mill
        milling mini mobile module monitor mount mounted network nitrogen optical oven overhead pack pallet
        panel panels parts pedestal personal plumbed pneumatic polisher polishing polyjet portable powder power
        precision press printer printers printing process processing projet pump purifier rack recirculating
        refrigerator regulator resin robot robotic roll roller room rotary router safety saw scale scanner
        scope screen self sensor separator server shelf shelving shower sieve sieving single sink sla sls small
        soft solvent sonic spinner stand standalone standard station steel storage structure suite supply
        support surface system systems table tables tank tanks test tester testing thermal tool tooling tools
        tower transformer tray trolley tube tumbler ultrasonic unit units universal utility vacuum valve vent
        ventilation vertical vise wall wash washer washing water waterjet welder welding wet wire wood work
        workbench workstation worktable
    """)

    def test_each_generic_word_is_no_maker(self):
        for word in self.GENERIC:
            self.check(MODEL_ONLY + capital(word), NO_MAKER)
            self.check(MODEL_ONLY + word.upper(), NO_MAKER)

    def test_each_generic_word_is_no_model(self):
        for word in self.GENERIC:
            self.check(MAKER_ONLY + "model " + capital(word), NO_MODEL)
            self.check(MAKER_ONLY + "model " + word.upper(), NO_MODEL)

    def test_a_generic_word_that_is_a_kind_when_the_kind_is_not_read(self):
        # An underscore after it stops it being read as a document kind, and it is still the same word.
        for word in words("brochure catalog catalogue datasheet manual nameplate specification specifications"):
            self.check(MODEL_ONLY + capital(word) + "_", NO_MAKER)

    def test_each_model_prefix_word(self):
        for word in ("model", "series", "type", "mark", "mk"):
            for written in (word, word.upper()):
                self.check(MAKER_ONLY + written + " Zorvane", None)
                # The word after it is a model, whichever side of the maker it is on, and is no maker.
                self.check("data sheet flyer.pdf %s Zorvane Quillford" % written, None)
            self.check(MODEL_ONLY + word + " Zorvane", NO_MAKER)
        # "mark" and "mk" are not generic words: written with a capital, each is itself read as a maker.
        for word in ("Mark", "MK"):
            self.check(MODEL_ONLY + word + " Zorvane", None)
        self.check(MAKER_ONLY + "kind Zorvane", NO_MODEL)

    def test_a_maker_has_a_capital_two_characters_and_no_digit(self):
        for maker in ("quillford", "Q", "Qu1ll"):
            self.check(MODEL_ONLY + maker, NO_MAKER)
        for maker in ("Qu", "qUILL", "Quill&Brim", "Quill-Brim"):
            self.check(MODEL_ONLY + maker, None)

    def test_a_model_has_a_digit_an_inner_capital_or_a_word_before(self):
        for model in ("ZT8800", "7", "QuillJet", "model Q"):
            self.check(MAKER_ONLY + model, None)
        for model in ("Zorvane", "FALCON", "model q"):
            self.check(MAKER_ONLY + model, NO_MODEL)

    def test_the_order_of_maker_and_model(self):
        self.check("ZT-8800 Quillford data sheet flyer.pdf", None)
        self.check("Quillford QuillJet data sheet flyer.pdf", None)
        self.check("QuillJet Quillford data sheet flyer.pdf", NO_MODEL)
        self.check("QuillJet data sheet flyer.pdf", NO_MODEL)
        self.check("QuillJet BrimTek data sheet flyer.pdf", None)

    def test_3m(self):
        self.check(MODEL_ONLY + "3M", None)
        self.check("3M ZT-8800 data sheet flyer.pdf", None)
        self.check("data sheet flyer.pdf 3M", NO_MODEL)
        self.check(MAKER_ONLY + "3M", NO_MODEL)
        self.check(MODEL_ONLY + "model 3M", NO_MAKER)

    def test_3d_systems(self):
        for maker in ("3D Systems", "3d systems", "3D SYSTEMS"):
            self.check(MODEL_ONLY + maker, None)
        self.check("data sheet flyer.pdf 3D Systems", NO_MODEL)
        for other in ("3D", "Systems", "Systems 3D", "model 3D Systems", "2D Systems", "3D System"):
            self.check(MODEL_ONLY + other, NO_MAKER)


class Tokens(Document):
    def test_marks_join_the_parts_of_a_word(self):
        # Joined, the word is a model or no maker; apart, each part would be read by itself.
        self.stays("3D.X", "co&3d")
        for word in ("a.2DxxA", ".3M'2d", "3m-aaq", "..X."):
            self.check(MODEL_ONLY + word, NO_MAKER)

    def stays(self, *kept):
        for text in kept:
            self.check(MAKER_ONLY + text, None)

    def test_3m_in_small_letters(self):
        # After an underscore it is not read as a size.
        self.check(MAKER_ONLY + "_3m", NO_MODEL)
        self.check(MODEL_ONLY + "_3m", None)


if __name__ == "__main__":
    unittest.main()
