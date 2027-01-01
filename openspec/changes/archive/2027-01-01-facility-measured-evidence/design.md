## Context

Card D-001 A: camdi-lab takes its own values and names out of the code first, then the pack copies the definitions. The source is camdi-lab at `cc6bdb1`, `model/check_register.py`; its change `facility-last-seams` (design D1 to D6) says what the rules take from the caller and what stays. The document and drawing checks are already in the pack (change `facility-document-evidence`). This repository is public and camdi-lab's is private.

## Goals / Non-Goals

**Goals:** the measured-source check, the basis check and the walk in the pack, giving the same result, reason text and yielded values as camdi-lab for the same input; no fact of any site in the repository; no default for a caller's value.

**Non-Goals:** new or stricter evidence rules; running the checks over a register; a command under `bin/`; any change in camdi-lab.

## Decisions

### D1. What moves

- **Moves, into `check_register.py`,** 44 definitions: `_MONTHS`; the constants from `_DMY_DATE_CANDIDATE_RE` to `_SELF_REFERENCES`; `_strip_attached_filenames`, `_split_top_level_clauses`, `_is_dotted_initial_token`, `_is_compact_dotted_name_token`, `_is_name_word_token`, `_is_capitalized_name_token`, `_is_non_observer_phrase`, `_is_observer_phrase`, `_valid_prefix_before_by`, `_obs_date_indices_in_clause`, `check_measured_source`, `check_dim_evidence` and `iter_register_dims`.
- **Already there,** and used by them: `_ISO_DATE_CANDIDATE_RE`, `_RAW_URL_RE`, `_UNKNOWN_PLACEHOLDER_WORDS`, `_norm_placeholder_key`, `EvidenceRules` and the two document checks.
- **Stays in camdi-lab:** the imports of the lab's modules, `ROOT`, `TOL`, `LEGACY_SOURCES`, `evidence_rules`, `audit`, `check`, `main`.

The module adds `import datetime` and still imports nothing of the pack: `iter_register_dims` reads the fields of the objects it is given.

Allowed differences from the source, and no others:
- the module docstring says what the module now holds;
- every example of a person's name or a tool brand in a moved comment or docstring is replaced by a made-up one where it could name a person or a thing of camdi-lab's;
- a reference there to a camdi-lab document (`as prescribed by the visit sheet`) is removed, and an example date is replaced by a made-up one;
- a sentence of a moved docstring or comment that is false about the code is reworded: the date in a URL or file name, what may precede `by`, what `check_dim_evidence` returns, and which values the walk yields.

Every word list, pattern and reason text is kept as it is (camdi-lab's seam design D4 and D5 settled which words are general).

Alternative not taken: a second module for the measured rules. It would share five definitions with the first, and `pin-facility` would change more than imports.

### D2. No new guard

The code of the moved definitions is the source's. Three behaviours a caller could trip on are kept and stated:
- `EvidenceRules` takes a tuple or a list as `own_acronyms`, as it does for its other lists, but `check_measured_source` joins it to a frozenset and raises `TypeError` for any source that is not blank. No measured value passes, so the fault is not silent; a caller gives a set or a frozenset. The spec says only what holds for those.
- `check_dim_evidence` returns nothing for a basis that is not `measured` or `spec`, such as `Measured` or an empty text. The pack's readers hold every basis column to `measured`, `spec` and `estimated`. The authority's figures (`panel_working_width` and those of `ehs.csv`) carry its name as their basis: the walk leaves them out, and this check given one returns nothing.
- It raises on an unknown `subject_kind` only for a `spec` value.

### D3. Limits of the rules are carried over

The measured check reads words and their places, not facts. Found by running the source with made-up values:

- **A capitalised word the module does not list can be the observer:** `tape, Monday, 2031-04-02`, `tape, Kitchen, 2031-04-02` and `tape, Guess, 2031-04-02` pass. A lower-case word can too in some places, as `tape, dana, 2031-04-02` does.
- **Any real date serves:** `0001-01-01` and `9999-12-31` pass. A date in the future is not refused.
- **A later field can take the claim back and still pass:** `tape, Dana, 2031-04-02, not verified`.
- **So can words the lists do not hold, and a capitalised bracket:** `no laser, Dana, 2031-04-02`, `estimated from tape, Dana, 2031-04-02`, `rule of thumb, Dana, 2031-04-02` and `tape, Dana, 2031-04-02 (estimate)` pass. `(Due)` or `(Not)` after the date is read as an observer and taken out before the words are checked. `(Assumed) 2031-04-02` passes with no method at all.
- **A date in a file name or URL can count:** `(Dana) measured 2031-04-02.Pdf`, `(Dana) tape 2031-04-02 (2).pdf` and `(Dana) http://example.test/scan,2031-04-02` pass.
- **An impossible date written another way is not read:** `tape, Dana, 2031-04-02, 30 February, 2031` passes, as does `February 30th, 2031` in its place. `2031-4-2` is read as a date.
- **The module's own tags are read in a source.** `<DATE_0>`, in any letter case, can stand in for the measurement's field: a real date that alone would not count then passes, as in `tape <DATE_0>, Dana, due 2031-04-02` and `tape <date_0>, Dana, due 2031-04-02`. It is no date by itself: `tape <DATE_0>, Dana` gives the missing-date reason. `<DATE>` counts as the date of its field when the observer is placed: `x <DATE>, Dana, 2031-04-02` passes.
- **A word or month against `_` is not read:** `(Dana) tape 2031-04-02 (_due_)` passes, and so does `tape, Dana, 2031-04-02, _February 30, 2031_`; `tape, Dana, _April 2, 2031` gives the missing-date reason. A listed word against a digit or letter is not read either, nor is a month with one before it in `Month D, YYYY`: `tape, Dana, 2031-04-02, xFebruary 30, 2031` passes.
- **Only a bracket with no bracket inside is taken out:** `tape 2031-04-02 ((x), Dana, y)` passes, and `tape, (a (b), c), Dana, 2031-04-02` is refused.
- **A month spelled with a long s, or a dotless or dotted i, raises `KeyError`:** `tape, Dana, 2 Auguſt 2031` and `tape, Dana, 2 Aprıl 2031` match the month pattern and are not in the month table.
- **Some words that are no name pass:** `by Dr., 2031-04-02`, `tape by by 2031-04-02` and `observer: Dana no one, 2031-04-02` pass.
- **An own acronym is matched as written, and by itself:** with `QRV` listed, `tape, Qrv, 2031-04-02` passes. `by` before it in the second field can make a name of two words: `tape, by QRVLABS, 2031-04-02` passes, and so can one that is longer than four letters, hyphenated, dotted, a single letter or spelled like a name particle (`tape, by DE, 2031-04-02`). `DR.` and `JR.` with their full stop pass, and so can one holding `OBSERVER:`, a comma, semicolon, `|`, slash, backslash or inner bracket.
- **Some good sources are refused:** a date written `2031/04/02` or `04/02/2031`; `by Dana 2031-04-02` with no method word or comma.

The walk yields only values the register and the layout hold with a basis. It yields nothing for a value that is `None`, and it does not yield `panel_working_width` or the figures of `ehs.csv`, whose basis is the authority's name. A fixed item's and a construction item's size and a partition's thickness have no basis of their own.

camdi-lab behaves the same way today, and closing one is a new rule that changes results, which a move must not do. They should be settled before a gate relies on these rules.

### D4. Tests and proof

- New tests on made-up names, dates, methods and rooms. No camdi-lab test, fixture or cited source is copied.
- Every reason text has a test that gets it, and every observer slot one that passes by it alone.
- The walk is tested on the pack's own `Register` and `Layout`, not stand-ins, since both have merged. One test fills every value and states every key, label and subject kind, so a field renamed in the pack cannot drop out unseen.
- The tests state the words they expect themselves, and a mutation pass on temporary copies drops list entries and pattern alternatives and changes conditions; what survives is judged and reported.
- Parity with camdi-lab is shown by a local run, not in CI: the 44 definitions compare equal as syntax trees, docstrings apart, and the sources of camdi-lab's evidence tests, register and layout give the same results through the pack. A broken copy is run as a control. The PR body reports pass or fail and counts only.
- A local scan of the branch's diff, commit messages and PR body for camdi-lab's ids, names, figures, evidence values and cited documents, with a control that must be flagged. The list of words is not committed.

## Risks / Trade-offs

- A caller takes the walk for a gate → the README says the pack runs no check over a register by itself.
- The copy drifts from camdi-lab before the pin → `pin-facility` runs the comparison again against the tag.
- The tests miss a dropped word → the mutation pass of D4; both reviews compare the module with its source.
