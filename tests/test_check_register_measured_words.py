"""check_measured_source (spec measured-evidence): which words are a name, and the caller's own acronyms."""
from tests.test_check_register_measured import D, Measured

OWN = frozenset({"QRV"})


class OwnAcronyms(Measured):
    def test_alone_it_is_no_observer_in_any_place(self):
        for source in ("tape, QRV, " + D, D + ", QRV", D + " (QRV)", "observer: QRV, " + D, "by QRV, " + D,
                       "tape, QRV., " + D, "observer: QRV., " + D):
            self.unseen(source, own=OWN)
            self.unseen(source, own={"QRV"})
            self.passes(source)

    def test_beside_a_name(self):
        self.unseen("tape, Dana QRV, " + D, D + ", Dana QRV", own=OWN)

    def test_longer_and_dotted_acronyms(self):
        for entry in ("QRVTS", "Q.R.", "QR-V"):
            self.passes("tape, %s, %s" % (entry, D))
            self.unseen("tape, %s, %s" % (entry, D), D + ", " + entry, own={entry})

    def test_matched_as_written(self):
        self.passes("tape, Qrv, " + D, own=OWN)

    def test_beside_a_name_an_acronym_of_two_to_four_letters_is_refused(self):
        self.unseen("tape, Dana QV, " + D, D + ", Dana QV", own={"QV"})
        for entry in ("Q", "QRVTS", "QR-V"):
            self.passes("tape, Dana %s, %s" % (entry, D), "%s, Dana %s" % (D, entry), own={entry})
        self.passes("tape, Q.R. Sample, " + D, own={"Q.R."})
        self.passes("tape, QRVTS Sample, " + D, own={"QRVTS"})

    def test_compass_initials_after_observer_colon(self):
        for pair in ("NE", "NW", "SE", "SW"):
            self.passes("observer: %s, %s" % (pair, D))
            self.passes("observer: %s, %s" % (pair, D), own={pair})
            self.unseen("tape, %s, %s" % (pair, D), "%s, %s" % (D, pair), "%s (%s)" % (D, pair),
                        "by %s, %s" % (pair, D), "observer: Dana %s, %s" % (pair, D))

    def test_after_by_in_a_later_field_some_pass(self):
        for own in ("QRVLABS", "QR-V", "Q.R.V.", "DE"):
            self.passes("tape, by %s, %s" % (own, D), own=frozenset({own}))
        self.unseen("tape, by QRV, " + D, own=frozenset({"QRV"}))

    def test_the_module_list_stays(self):
        self.unseen("tape, TBD, " + D, own=set())
        self.unseen("tape, TBD, " + D, "tape, PDF, " + D, own=OWN)


class ListedAcronyms(Measured):
    def test_each_alone_and_beside_a_name(self):
        for word in ("ADA", "AM", "ANSI", "ASME", "CAD", "CDT", "CFM", "CM", "CST", "CSV", "DWG", "EHS", "ETC",
                     "FT", "GPM", "HVAC", "IBC", "IFC", "IN", "KG", "LB", "LBS", "LED", "MM", "NA", "NE", "NEC",
                     "NFPA", "NW", "OSHA", "PDF", "PM", "POR", "PSI", "RPM", "SE", "SF", "SVG", "SW", "TBA",
                     "TBD", "UTC", "VAC", "VDC"):
            self.unseen("tape, %s, %s" % (word, D), "tape, Dana %s, %s" % (word, D), "%s, Dana %s" % (D, word))

    def test_other_capitals_are_initials(self):
        self.passes("tape, QZ, " + D, D + ", QZXV", D + ", QZXVW", "tape, Ada, " + D, "tape, Dana QZ, " + D)


class NotAName(Measured):
    def test_whole_phrases(self):
        for phrase in (
                "anon", "anonymous", "anyone", "anybody", "approx", "approximate", "approximately", "blank", "blind",
                "caliper", "calipers", "ceiling", "cf", "checked", "clear", "closed", "confirmed", "corridor",
                "depth", "disto", "ditto", "door", "doors", "eg", "estimate", "estimated", "et al", "etal", "etc",
                "everyone", "exact", "eyewash", "feet", "floor", "foot", "height", "ie", "inch", "inches", "laser",
                "manual", "measure", "measured", "measurement", "meter", "missing", "n/a", "na", "nil", "no name",
                "no observer", "no one", "nobody", "nominal", "none", "not applicable", "not available",
                "not given", "not known", "not listed", "not noted", "not recorded", "null", "observer", "once",
                "one", "open", "opening", "other", "others", "outline", "overall", "panel", "pending", "photo",
                "photos", "recheck", "rechecked", "recorded", "redo", "room", "rough", "ruler", "same",
                "see above", "see below", "see note", "see notes", "self", "shower", "site", "somebody",
                "someone", "sprinkler", "staff", "stair", "stairs", "survey", "tape", "taped", "tba", "tbd",
                "team", "three", "thrice", "todo", "to be announced", "to be determined", "total", "twice", "two",
                "ultrasonic", "unattributed", "unconfirmed", "undetermined", "unidentified", "unk", "unknown",
                "unnamed", "unrecorded", "unspecified", "user", "verified", "visit", "vs", "wheel", "width",
                "xx", "xxx"):
            self.unseen("tape, %s, %s" % (phrase.title(), D))

    def test_spaces_and_full_stops_do_not_hide_a_placeholder(self):
        self.unseen("tape, No  Body, " + D, "tape, A.N.O.N., " + D, "tape, T.B.D., " + D, "tape, Et. Al., " + D,
                    "tape, X.X., " + D, "tape, See  Above, " + D)

    def test_no_and_not_phrases(self):
        for word in ("name", "named", "observer", "one", "person", "record", "recorded", "known", "noted", "listed",
                     "given", "available", "applicable", "specified", "confirmed", "sure", "idea", "data", "info"):
            self.unseen("tape, No %s, %s" % (word.title(), D), "tape, Not %s Dana, %s" % (word, D))
        self.passes("tape, Noa Sample, " + D, "tape, Dana Not Sample, " + D, "tape, Dana Wall, " + D)

    def test_articles(self):
        self.unseen("tape, The Tester, " + D, "tape, the tester, " + D, "tape, a tester, " + D,
                    "tape, an auditor, " + D)
        self.passes("tape, A tester, " + D, "tape, a Tester, " + D, "tape, Thea Sample, " + D)

    def test_placeholder_words_within_a_phrase(self):
        for word in ("TBD", "Tbd", "Tba", "Unknown", "Unrecorded", "Unnamed", "Anonymous", "Pending", "Unspecified",
                     "Unattributed"):
            self.unseen("tape, Dana %s, %s" % (word, D))

    def test_the_writer_naming_nobody(self):
        for word in ("me", "myself", "we", "us", "ourselves"):
            self.unseen("tape, %s, %s" % (word, D), "tape, %s, %s" % (word.title(), D))
        self.passes("tape, ME, " + D, "tape, US, " + D, "tape, WE, " + D)

    def test_lower_case_note_words(self):
        for word in ("active", "aisle", "approx", "approximate", "baseboard", "between", "blind", "both", "bottom",
                     "cabinet", "caliper", "calipers", "ceiling", "checked", "clear", "clearance", "closed",
                     "closer", "column", "confirmed", "corner", "corners", "corridor", "depth", "disto", "doors",
                     "down", "drain", "edge", "edges", "egress", "estimated", "exact", "excluded", "eyewash", "eye",
                     "faces", "feet", "floor", "folded", "foot", "footprint", "front", "full", "hand", "header",
                     "height", "hinge", "hood", "in", "inch", "inches", "included", "inactive", "inner", "inside",
                     "jamb", "jambs", "laser", "leaves", "left", "length", "level", "measured", "meter",
                     "narrowest", "nominal", "once", "one", "open", "opening", "openings", "other", "others",
                     "outer", "outline", "outside", "overall", "panel", "panels", "partition", "photo", "photos",
                     "plumb", "pocket", "position", "rear", "recheck", "rechecked", "recorded", "redo", "right",
                     "room", "rough", "rounded", "ruler", "shower", "side", "sides", "sight", "sill", "slab",
                     "sprinkler", "sprinklers", "stair", "stairs", "stop", "table", "tape", "taped", "three",
                     "thrice", "threshold", "tile", "top", "total", "twice", "two", "under", "up", "verified",
                     "visit", "walls", "wheel", "widest", "width", "without"):
            self.unseen("tape, zed %s, %s" % (word, D))
        self.unseen("tape, wall to wall, " + D)
        self.passes("tape, Zed top, " + D, "tape, zed sample, " + D, "tape, max west, " + D, "tape, zed hall, " + D)

    def test_a_place_in_title_case(self):
        for word in ("Active", "Back", "Baseboard", "Bottom", "Clear", "Closed", "Doors", "East", "Floor", "Front",
                     "Full", "Inactive", "Inner", "Inside", "Left", "Lower", "Main", "North", "Open", "Outer",
                     "Outside", "Overall", "Rear", "Right", "Rounded", "South", "Top", "Upper", "West"):
            self.unseen("tape, %s Wall, %s" % (word, D))
            self.passes("tape, %s Sample, %s" % (word, D))
        for word in ("Aisle", "Ceiling", "Clearance", "Corner", "Corners", "Corridor", "Depth", "Door", "Doors",
                     "Down", "Drain", "Edge", "Edges", "Face", "Faces", "Floor", "Height", "Hood", "Included",
                     "Jamb", "Jambs", "Leaf", "Leaves", "Open", "Opening", "Panel", "Panels", "Room", "Side",
                     "Sides", "Up", "Wall", "Walls", "Width"):
            self.unseen("tape, Inner %s, %s" % (word, D))
        self.passes("tape, Inner Wall Sample, " + D)


class NameShapes(Measured):
    def test_words_of_a_name(self):
        for name in ("Bo", "McSample", "Zoé", "O'Sample", "O’Sample", "Al-Sample", "Q Sample", "Dana Q",
                     "Q. Z.", "Q.Z.", "Q. Sample", "Dana."):
            self.passes("tape, %s, %s" % (name, D), "%s, %s" % (D, name))

    def test_not_a_name(self):
        for name in ("Q", "Q.", "Bo.", "Da--na", "Dana'", "Dana7", "Dana=Zed", "Dana+Zed", "Dana#", "Dana §",
                     "\"Dana\"", "<Dana>", "Dana: Zed", "Dana & Zed", "Dana_Zed"):
            self.unseen("tape, %s, %s" % (name, D), "%s, %s" % (D, name))

    def test_marks_are_not_initials(self):
        for name in ("Dana .", "Dana &", "Dana &.", "Dana ab.cd", "&.Sample", "St.S"):
            self.unseen("tape, %s, %s" % (name.lower() if name == "St.S" else name, D), "%s, %s" % (D, name))

    def test_up_to_six_words(self):
        self.passes("tape, Ana Bea Cy Dee Eve Fay, " + D, D + ", Ana Bea Cy Dee Eve Fay")
        self.unseen("tape, Ana Bea Cy Dee Eve Fay Gus, " + D, D + ", Ana Bea Cy Dee Eve Fay Gus")

    def test_capitals_where_they_are_required(self):
        self.passes(D + ", d'Exemple", D + ", l'Exemple", D + ", o'Sample", D + ", D’Exemple", D + ", d’Exemple")
        self.unseen(D + ", x'Sample", D + ", d'sample", D + ", Dana sample", D + ", q.z.", D + ", mcSample",
                    D + ", deSample")
        self.passes("tape, d'sample, " + D, "tape, q.z., " + D, D + ", d'A", D + ", Amy.")

    def test_particles(self):
        for word in ("af", "al", "av", "bin", "binti", "da", "das", "de", "dei", "del", "della", "den", "der",
                     "des", "di", "do", "dos", "du", "e", "el", "het", "ibn", "la", "le", "les", "ten", "ter",
                     "van", "von", "y", "zu", "zum", "zur"):
            self.passes("%s, Dana %s Sample" % (D, word), "tape, dana %s sample, %s" % (word, D))
            self.unseen("%s, Dana %s" % (D, word), "%s, %s" % (D, word))

    def test_honorifics_and_suffixes(self):
        for word in ("dr.", "jr.", "sr.", "st."):
            self.passes("tape, zed %s sample, %s" % (word, D), "%s, %s Sample" % (D, word.title()),
                        "%s, %s Sample" % (D, word.upper()))
            self.unseen("%s, %s Sample" % (D, word))
        for word in ("II", "III", "IV"):
            self.passes("%s, Dana Sample %s" % (D, word))
            self.passes("%s, Dana %s" % (D, word), own={word})

    def test_initials_joined_to_a_surname(self):
        for name in ("Q.Sample", "A.B.Sample", "St.Sample", "Dr.Sample", "Mr.Sample", "Ms.Sample", "Mrs.Sample"):
            self.passes("%s, %s" % (D, name), "tape, %s, %s" % (name.lower(), D))
        self.unseen(D + ", q.Sample", D + ", st.Sample", D + ", Q.sample", "tape, xy.sample, " + D,
                    "tape, Xy.Sample, " + D, "tape, q..sample, " + D)


class AttachedFiles(Measured):
    """A file name after the name is taken out; anything else left there spoils the name."""

    def test_each_known_extension(self):
        for ext in ("3mf", "7z", "avi", "bak", "blend", "bmp", "csv", "dat", "doc", "docx", "dwg", "dxf", "fcstd",
                    "gif", "glb", "gltf", "gz", "heic", "htm", "html", "ifc", "iges", "igs", "jpeg", "jpg", "json",
                    "jsonl", "log", "md", "mov", "mp4", "obj", "ods", "odt", "pdf", "png", "ppt", "pptx", "rst",
                    "rvt", "scad", "skp", "step", "stl", "stp", "svg", "tar", "tif", "tiff", "toml", "tsv", "txt",
                    "webp", "xls", "xlsx", "xml", "yaml", "yml", "zip"):
            self.passes("tape by Dana plan.%s, %s" % (ext, D), "tape by Dana plan.%s, %s" % (ext.upper(), D))

    def test_the_stem_and_the_case_of_the_extension(self):
        self.passes("tape by Dana 7.pdf, " + D, "tape by Dana a_.pdf, " + D, "tape by Dana a-1.qq, " + D,
                    "tape by Dana plan_b.qq, " + D, "tape by Dana v2.qq, " + D, "tape, q.pdf, " + D,
                    "tape by Dana aa.pdf, " + D, "tape by Dana plan.pdF, " + D)
        self.unseen("tape by Dana plan.Pdf, " + D, "tape by Dana plan.Md, " + D, "tape by Dana plan.qq, " + D,
                    "tape by Dana v2.00, " + D)

    def test_each_kind_of_path(self):
        for path in ("C:/aa", "~/aa", "./aa", "../aa", "/aa/bb", "aa/bb/cc", "aa/bb.qq", "aa/b2", "a2/bb"):
            self.passes("tape by Dana %s, %s" % (path, D))
        self.unseen("tape by Dana aa/bb, " + D)


class WholeWords(Measured):
    """A listed word is read only as a whole word: a longer word that begins with it is something else."""

    def test_a_note_that_only_begins_like_a_listed_word(self):
        self.passes("(Dana) tape %s (dues)" % D, "(Dana) tape %s (entryway)" % D)

    def test_a_name_that_only_begins_like_a_listed_word(self):
        self.passes("measured by D. Inman, " + D, "measured by D. Atwell, " + D, D + ", Tbaker",
                    "by benchley, " + D)


class NameEdges(Measured):
    def test_initials_without_the_last_full_stop(self):
        self.passes(D + ", J.P")

    def test_a_single_small_letter_after_an_initial_is_no_name(self):
        self.unseen("(D. a) " + D)

    def test_a_name_particle_stands_only_beside_a_name(self):
        self.passes(D + ", van Quill")
        self.unseen(D + ", Van", D + ", AF")
