# Tasks

Run the tests with `python3 -m unittest discover -s tests -t .`. Each refusal's test is written first and seen to fail; it writes the broken file as raw text where the fixture writer would repair it, and checks the error class, file, row and column. Rooms are made up.

## 1. The CSV reader (design D1)

- [x] 1.1 One reader in `register.py` for all four places that open a CSV: strict mode, `csv.Error` to the file's error class, cell count, line break in the header, line break with commas. Tests: each scenario of "A damaged CSV file is refused", in a register file and a layout file; a blank line, trailing commas on every line and a two-line note read as today.
- [x] 1.2 A test over every pair of positions of two stray quotes, header and data, in a made-up file of full rows with and without the optional columns: each is refused or reads the same records.

## 2. The register (D4, D5, D6, D7)

- [x] 2.1 Repeated room, number and fixed id, and `#` fixed id, in `read_register`; superscript numbers by `isdecimal`. Rewrite the tests that pin these as read (`TodayById`, the shared-number tests, the twice-given room) to build the register by hand or expect the refusal.
- [x] 2.2 Outlines and openings with no size; the egress-exits no-length test builds its opening by hand. Test the 0.05 ft edges, a closing point and a repeated point.
- [x] 2.3 The `ehs.csv` source rule for the panel and egress widths; the exit depth's message is unchanged and the other two name their own figure.
- [x] 2.4 `check_fit.check` refuses the ids of D7; `collect` and `select_first` tests show no value is lost. Update the `measure_list.py` docstring.

## 3. The layout (D2, D3)

- [x] 3.1 Unused cells, per kind and action; one test per cell of D2's table, and the accepted neighbours (blank cells, extra columns, a utility's `until_phase`, an `out` note).
- [x] 3.2 Second move, repeated construction id, built item or partition with a fixed item's id (panel or not; move the two clearance-gates tests that share an id to a utility row), `#` built id, second partition; superscript move number.
- [x] 3.3 A partition outside its room; tests for each shape in D3 and for overshoot, notch and slanted walls reading as before. Change the two tests that draw a partition outside its room.
- [x] 3.4 `check_layout._natural` sorts an id with a superscript as text; test `collect` on `K²`.

## 4. Documents and checks

- [x] 4.1 README: say what the readers refuse; correct the bullet that says construction ids may be shared and the measure list's paragraph on repeated and `#` ids, and the bullet under "What a clean result does not prove" that says a `#` fixed id and two partitions are accepted. Run its examples.
- [x] 4.2 All tests and `bash tools/generate.sh` pass with no file changed; for each refusal, remove the rule and see a test fail.
- [x] 4.3 On valid fixtures, the register, layout, findings and reports are equal before and after (compare with `origin/main`).

## 5. Card D-003, answer A (design D1)

- [x] 5.1 Refuse every line break in a data cell, in place of the comma test of 1.1; the two-line note that 1.1 had reading is refused. Tests written first and seen to fail: a two-line note in a register and a layout file, a line break at the edge of a cell, and two stray quotes among quoted cells, which lost a row without an error.
