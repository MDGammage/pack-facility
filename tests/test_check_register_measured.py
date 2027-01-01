"""check_measured_source (spec measured-evidence): dates and observer places, on made-up sources."""
import unittest

from facility_pack.check_register import check_measured_source

from tests.test_check_register_values import rules

D = "2031-04-02"
EMPTY = "empty source"
NO_DATE = "missing calendar date (YYYY-MM-DD)"
NOT_OWN = ("missing calendar date (YYYY-MM-DD) of the measurement: the date written is not in a field of its own, "
           "as in `tape, <observer>, <date>`")
NO_OBSERVER = "missing observer (person name or initials)"


class Measured(unittest.TestCase):
    def gives(self, expected, source, own=frozenset()):
        with self.subTest(source=source, own=own):
            self.assertEqual(check_measured_source(source, rules(own_acronyms=own)), expected)

    def passes(self, *sources, **kw):
        for source in sources:
            self.gives(None, source, **kw)

    def unseen(self, *sources, **kw):
        """No observer is read."""
        for source in sources:
            self.gives(NO_OBSERVER, source, **kw)

    def not_own(self, *sources):
        for source in sources:
            self.gives(NOT_OWN, source)

    def undated(self, *sources):
        for source in sources:
            self.gives(NO_DATE, source)


class Dates(Measured):
    def test_three_forms(self):
        self.passes("tape, Dana, 2031-04-02", "tape, Dana, April 2, 2031", "tape, Dana, 2 April 2031")

    def test_nothing_cited(self):
        for source in (None, "", "   ", "\n\t"):
            self.gives(EMPTY, source)

    def test_no_date_of_a_form_it_reads(self):
        self.undated("tape, Dana, 2031/04/02", "tape, Dana, 04/02/2031", "tape, Dana", "tape, Dana, 31-04-02",
                     "tape, Dana, 12031-04-02", "tape, Dana, 2031-04-021", "tape, Dana, April 2031",
                     "tape, Dana, 2nd April 2031", "tape, Dana, April 2,2031", "tape, Dana, 2 April 20311",
                     "tape, Dana, 102 April 2031", "tape, Dana, Aprile 2, 2031", "tape, Dana, xApril 2, 2031")

    def test_other_writings_of_the_forms(self):
        self.passes("tape, Dana, 2031-4-2", "tape, Dana, April 2 2031", "tape, Dana, APRIL 2, 2031",
                    "tape, Dana, 2 apr. 2031", "tape, Dana, Apr. 2, 2031", "April 2, 2031, Dana",
                    "tape, Dana, 2032-02-29", "tape, Dana, 2099-04-02",
                    "tape, Dana, 29 February 2032", "tape, Dana, February 29, 2032")

    def test_every_month_spelling_in_both_orders(self):
        # (spelling, the last day of the month in 2031)
        months = (("Jan", 31), ("January", 31), ("Feb", 28), ("February", 28), ("Mar", 31), ("March", 31),
                  ("Apr", 30), ("April", 30), ("May", 31), ("Jun", 30), ("June", 30), ("Jul", 31), ("July", 31),
                  ("Aug", 31), ("August", 31), ("Sep", 30), ("Sept", 30), ("September", 30), ("Oct", 31),
                  ("October", 31), ("Nov", 30), ("November", 30), ("Dec", 31), ("December", 31))
        for month, last in months:
            for written in ("%d %s 2031" % (last, month), "%s %d, 2031" % (month, last),
                            "%d %s. 2031" % (last, month.upper()), "%s. %d, 2031" % (month.lower(), last)):
                self.passes("tape, Dana, " + written)
            for written in ("%d %s 2031" % (last + 1, month), "%s %d, 2031" % (month, last + 1)):
                self.gives("invalid calendar date %r" % written, "tape, Dana, " + written)

    def test_a_date_no_calendar_has(self):
        self.gives("invalid calendar date '2031-02-30'", "tape, Dana, 2031-04-02, 2031-02-30")
        self.gives("invalid calendar date '2031-13-01'", "tape, Dana, 2031-13-01")
        self.gives("invalid calendar date '2031-00-10'", "tape, Dana, 2031-00-10")
        self.gives("invalid calendar date '0000-01-01'", "tape, Dana, 0000-01-01")
        self.gives("invalid calendar date '31 April 2031'", "tape, Dana, 31 April 2031")
        self.gives("invalid calendar date 'April 31, 2031'", "tape, Dana, April 31, 2031")
        self.gives("invalid calendar date '2031-02-30'", "tape, Dana, 2031-04-02, entered 2031-02-30")
        self.gives("invalid calendar date '2031-02-30'", "tape, Dana, 2031-04-02 (2031-02-30)")

    def test_which_impossible_date_is_named(self):
        # Year-month-day is read first, then day-month-year, then month-day-year; not the order written.
        self.gives("invalid calendar date '2031-02-30'", "31 April 2031, 2031-02-30")
        self.gives("invalid calendar date '31 April 2031'", "June 31, 2031, 31 April 2031")
        self.gives("invalid calendar date '2031-02-30'", "2031-02-30, 2031-06-31")

    def test_a_url_holds_no_date(self):
        self.undated("tape, Dana, http://example.test/2031-04-02", "tape, Dana, HTTPS://example.test/a?d=2031-04-02")

    def test_a_path_holds_no_date(self):
        for path in ("C:/2031-04-02", "~/2031-04-02", "./2031-04-02", "../2031-04-02", "/scans/2031-04-02",
                     "scans/new/2031-04-02", "scans/2031-04-02", "2031-04-02/scans"):
            self.undated("tape, Dana, " + path)

    def test_a_file_name_holds_no_date(self):
        self.undated("tape, Dana, scan_2031-04-02.pdf", "tape, Dana, 2031-04-02.PDF", "tape, Dana, 2031-04-02.qq")


class OwnField(Measured):
    def test_a_date_of_something_else(self):
        self.not_own("tape, Dana, due 2031-04-02")

    def test_a_date_alone_in_its_field(self):
        for written in (D, D + ".", D + " .", "on " + D, "measured " + D, "taped " + D, "surveyed " + D,
                        "Measured on " + D, "taped on " + D, "surveyed on " + D):
            self.passes(written + ", Dana")

    def test_after_each_measuring_word(self):
        for word in ("tape", "tape/laser", "taped", "taping", "laser", "disto", "caliper", "calipers", "ruler",
                     "rule", "meter", "measured", "surveyed", "wheel", "level", "plumb", "ultrasonic", "gauge",
                     "Tape"):
            self.passes("%s %s, Dana" % (word, D), "%s on %s, Dana" % (word, D))

    def test_after_each_measuring_word_and_by(self):
        for word in ("tape", "tape/laser", "taped", "taping", "laser", "disto", "caliper", "calipers", "ruler",
                     "rule", "meter", "measured", "surveyed", "wheel", "level", "plumb", "ultrasonic", "gauge"):
            self.passes("%s by Dana %s" % (word, D), "%s by Dana on %s" % (word, D))

    def test_up_to_two_words_before_the_measuring_word(self):
        self.passes("Acme tape %s, Dana" % D, "Acme 5m+ tape %s, Dana" % D, "Acme steel tape %s, Dana" % D,
                    "Acme tape by Dana %s" % D, "Acme taped %s, Dana" % D,
                    "Acme surveyed %s, Dana" % D, "observer: Dana, Acme steel tape by Zed %s" % D)
        self.not_own("the Acme steel tape %s, Dana" % D, "the Acme steel tape by Dana %s" % D)

    def test_words_that_may_follow_the_date(self):
        for tail in (".", ". Second pass", " by Zed", " observer:Zed", " in bay", " at bay", " on bay",
                     " from bay", " near bay", " with Zed", " using it", " via it", " for it", " photo two",
                     " photos two", " (unclosed"):
            self.passes("tape %s%s, Dana" % (D, tail), "observer: Dana, tape %s%s" % (D, tail))

    def test_words_that_may_follow_the_date_after_by(self):
        for tail in (".", ". Second pass", " in bay", " at bay", " on bay", " from bay", " near bay", " with Zed",
                     " using it", " via it", " for it", " photo two", " photos two", " (unclosed"):
            self.passes("tape by Dana %s%s" % (D, tail))

    def test_other_words_do_not(self):
        self.not_own("tape %s bay, Dana" % D, "tape by Dana %s bay" % D, "tape by Dana %s by Zed" % D,
                     "by Dana %s" % D, "%s by Dana" % D, "on %s by Dana" % D, "bay %s, Dana" % D,
                     "tape, Dana %s" % D, "tape: %s, Dana" % D)

    def test_a_note_in_brackets_after_the_date(self):
        self.passes("tape, Dana, %s (doors closed)" % D, "tape (steel) %s, Dana" % D, "%s (second pass), Dana" % D)

    def test_brackets_within_brackets_and_a_stray_one(self):
        self.not_own("tape %s ((x) y, due), Dana" % D)
        self.passes("x), tape %s (Dana)" % D)

    def test_the_date_in_brackets_with_its_measuring_word(self):
        for written in (D, "on " + D, "measured " + D, "taped " + D, "surveyed on " + D):
            self.passes("( %s ), observer: Dana" % written)
        self.not_own("tape, Dana, (bay %s)" % D, "tape, Dana, (x, %s)" % D)

    def test_each_listed_word_ends_the_claim(self):
        for word in ("not", "never", "unmeasured", "calibrated", "calibration", "entered", "entry", "logged",
                     "transcribed", "typed", "added", "updated", "edited", "imported", "committed", "uploaded",
                     "filed", "posted", "copied", "read", "accessed", "retrieved", "viewed", "downloaded",
                     "reviewed", "printed", "published", "expired", "expires", "due", "planned", "scheduled",
                     "expected", "to be", "will be", "to  be", "no date", "no measurement", "no record", "no tape",
                     "Due", "NOT"):
            self.not_own("tape, Dana, %s tape %s" % (word, D))

    def test_a_listed_word_in_a_note_or_after_the_date(self):
        self.not_own("tape, Dana, %s (not checked)" % D, "tape, Dana, %s (Entered Dana)" % D,
                     "tape, Dana, tape %s in due course" % D)

    def test_a_listed_word_in_a_url_path_or_file_name_does_not(self):
        self.passes("tape %s using http://example.test/due, Dana" % D, "tape %s using ./due, Dana" % D,
                    "tape %s using due.pdf, Dana" % D)

    def test_a_bracket_read_as_an_observer_is_taken_out_first(self):
        self.passes("tape, %s (Due)" % D, "tape, %s (Not)" % D)
        self.not_own("tape, %s (due)" % D, "tape, %s (not)" % D)

    def test_another_field_may_hold_the_other_date(self):
        self.passes("tape, Dana, %s, calibrated 2030-01-05" % D, "tape, Dana, April 2, 2031, due 2031-09-01",
                    "April 2, 2031; Dana; entered 2031-05-01")
        self.not_own("tape, Dana, calibrated 2030-01-05; entered %s" % D)


class Places(Measured):
    def test_each_place(self):
        self.passes("(Dana) 2031-04-02", "observer: dana, 2031-04-02", "measured by Dana, 2031-04-02",
                    "tape, Dana, 2031-04-02", "2031-04-02, Dana")

    def test_no_observer(self):
        self.unseen("tape, 2031-04-02", "2031-04-02, dana", "guess by Dana, 2031-04-02", D, "tape " + D)

    def test_brackets(self):
        self.passes("tape %s (Dana)" % D, "tape %s (Dana Sample)" % D, "( Dana ) %s" % D, "%s (Dana.)" % D,
                    "%s, x (Dana)" % D, "%s (two) (Dana)" % D, "entry (Dana), tape %s" % D)
        self.unseen("%s (dana)" % D, "%s (Q)" % D, "%s (Dana, Zed)" % D, "%s, entered (Dana)" % D,
                    "%s, sheet (Entered Dana)" % D, "%s, sheet (Data entered Dana)" % D)

    def test_observer_colon(self):
        self.passes("tape %s, observer: dana" % D, "OBSERVER : Dana, " + D, "Observer:Dana, " + D,
                    "tape %s observer:Dana" % D, "x observer: Dana | bay, " + D, "observer: Dana. Second pass, " + D,
                    "observer: Dana 2031-05-01, tape " + D, "observer: Dana http://example.test/a, " + D,
                    "observer: Dana plan.pdf, " + D, "observer: q sample, " + D)
        self.unseen("observer: unknown, " + D, "observer: nobody, " + D)
        self.unseen("observer Dana, " + D, "observer: , " + D, "myobserver: Dana, " + D, "observer: 2 Dana, " + D)

    def test_by(self):
        self.passes("by Dana, " + D, "BY Dana, " + D, "by dana, " + D, "measured on %s by dana" % D,
                    "tape %s by Dana" % D, "tape by Dana. Second pass, " + D, "tape by Q. Sample, " + D,
                    "tape by Dana 2031-05-01, tape " + D, "tape by Dana http://example.test/a, " + D,
                    "tape by Dana plan.pdf, " + D, "recorded by Dana, " + D, "survey by Dana, " + D)
        self.unseen("off by Dana, " + D, "out by Dana, " + D, "data entered by Dana, " + D, "photo by Dana, " + D,
                    "tape by Dana | bay, " + D, "standby Dana, " + D, "tape by Ng. Second pass, " + D,
                    "measure by Dana, " + D, "tape by , " + D)

    def test_what_may_stand_before_by(self):
        for word in ("tape", "taped", "taping", "laser", "disto", "caliper", "calipers", "ruler", "rule", "meter",
                     "measured", "wheel", "plumb", "level", "ultrasonic", "gauge", "survey", "surveyed",
                     "recorded", "Tape"):
            self.passes("%s by Dana, %s" % (word, D))
        for word in ("steel", "metal", "cloth", "fiberglass", "digital", "electronic", "pocket", "long", "on",
                     "measure", "survey"):
            self.passes("%s tape by Dana, %s" % (word, D), "tape %s by Dana, %s" % (word, D))
        self.passes("tape/laser by Dana, " + D, "Acme tape by Dana, " + D, "Acme Disto by Dana, " + D)
        self.unseen("acme tape by Dana, " + D, "Acme2 tape by Dana, " + D, "Acme steel tape by Dana, " + D,
                    "steel Acme tape by Dana, " + D, "Acme by Dana, " + D, "old tape by Dana, " + D,
                    "tape/old by Dana, " + D,
                    "steel tape Acme by Dana, " + D,
                    "tape online by Dana, " + D, "tape tapestry by Dana, " + D)

    def test_words_after_the_name(self):
        for word in ("in", "at", "on", "from", "near", "with", "using", "via", "for", "to", "photo", "photos"):
            self.passes("tape by Dana %s bay 4, %s" % (word, D), "observer: Dana %s bay 4, %s" % (word, D))
        self.unseen("tape by Dana beside bay 4, " + D, "observer: Dana beside bay 4, " + D)

    def test_by_an_object(self):
        # Words no other list refuses, so that only the object rule does.
        for word in ("door", "wall", "corner", "jamb", "sink", "drain", "window", "column", "bench", "table",
                     "cabinet", "machine", "printer", "hand", "eye", "sight", "tape", "laser", "disto", "caliper",
                     "calipers", "ruler", "rule", "meter", "doors", "walls", "corners", "jambs", "panel", "panels",
                     "hood", "opening", "corridor", "floor", "ceiling", "room"):
            self.unseen("tape by zed %s, %s" % (word, D), "tape by %s, %s" % (word, D))
        self.passes("tape by zed sample, " + D, "tape by Zed Sink, " + D, "observer: zed sink, " + D,
                    "tape by sink, observer: Dana, " + D)

    def test_the_second_field(self):
        self.passes("tape, dana, " + D, "tape; Dana; " + D, "tape, Dana, April 2, 2031, bay",
                    "tape (x, y), Dana, " + D, "entered 2030-01-05, tape, Dana, " + D, "(x), tape, Dana, " + D)
        self.unseen("bay, Dana, " + D, "surveyed, Dana, " + D, "tape, bay 4, Dana, " + D, "tape, Dana, bay, " + D,
                    "Dana, tape, " + D, "tape, Dana, (%s)" % D, "tape, dana, due 2031-05-01, " + D,
                    "tape %s, dana, tape 2031-05-01" % D, "tape not used, Dana, " + D,
                    "laser calibrated, Dana, " + D, "tape, entered Dana, " + D)

    def test_each_method_word_for_the_second_field(self):
        for word in ("tape", "taped", "taping", "laser", "disto", "caliper", "calipers", "ruler", "rule", "meter",
                     "measured", "wheel", "plumb", "level", "ultrasonic", "gauge", "survey", "LASER"):
            self.passes("%s, dana, %s" % (word, D))

    def test_the_field_after_the_date(self):
        self.passes("%s, Dana, tape" % D, "tape %s, Dana" % D,
                    "%s, (x), Dana" % D, "%s, entered 2031-05-01, Dana" % D)
        self.unseen("%s, dana, tape" % D, "%s, tape, Dana" % D, "bay, %s, Dana" % D)

    def test_each_bookkeeping_word_takes_its_field_out(self):
        for word in ("entered", "logged", "transcribed", "typed", "added", "updated", "edited", "imported",
                     "committed", "uploaded", "filed", "posted", "copied", "reviewed", "accessed", "retrieved",
                     "viewed", "downloaded", "calibrated", "Entered", "data entered", "value entered",
                     "row entered", "note entered", "record entered"):
            self.unseen("tape %s, %s observer: Dana" % (D, word))
        self.unseen("tape %s, (x) entered observer: Dana" % D, "tape %s, entered (x) observer: Dana" % D)
        self.passes("tape %s, sheet observer: Dana" % D, "tape %s, enteredly observer: Dana" % D)


class Carried(Measured):
    """Limits of design D3, kept as they are."""

    def test_a_capitalised_word_can_be_the_observer(self):
        self.passes("tape, Monday, " + D, "tape, Kitchen, " + D, "tape, Guess, " + D, "tape, dana, " + D)

    def test_any_real_date_serves(self):
        self.passes("tape, Dana, 0001-01-01", "tape, Dana, 9999-12-31")

    def test_words_that_do_not_take_the_claim_back(self):
        self.passes("tape, Dana, %s, not verified" % D, "no laser, Dana, " + D, "estimated from tape, Dana, " + D,
                    "rule of thumb, Dana, " + D, "tape, Dana, %s (estimate)" % D, "(Assumed) " + D)

    def test_a_date_in_a_file_name_or_url_can_count(self):
        self.passes("(Dana) measured 2031-04-02.Pdf", "(Dana) tape 2031-04-02 (2).pdf",
                    "(Dana) http://example.test/scan,2031-04-02")

    def test_a_space_after_observer_colon_behind_the_date_ends_the_claim(self):
        self.not_own("tape %s observer: Dana" % D)

    def test_an_impossible_date_written_another_way(self):
        self.passes("tape, Dana, %s, 30 February, 2031" % D, "tape, Dana, %s, February 30th, 2031" % D)


if __name__ == "__main__":
    unittest.main()
