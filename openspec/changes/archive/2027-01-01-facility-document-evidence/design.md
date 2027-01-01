## Context

Card D-001 A: camdi-lab takes its own values and names out of the code first, then the pack copies the definitions. The evidence seam has merged. The source is camdi-lab at `cc6bdb1`, `model/check_register.py`; its change `facility-last-seams` (design D1 to D5) says what the rules take from the caller and what stays. This repository is public and camdi-lab's is private.

## Goals / Non-Goals

**Goals:** the document and drawing checks in the pack, giving the same result and the same reason text as camdi-lab for every source and every `EvidenceRules`; no fact of any site in the repository; no default for a caller's value.

**Non-Goals:** new or stricter evidence rules; the measured-source check, `check_dim_evidence` and `iter_register_dims` (third piece); any change in camdi-lab.

## Decisions

### D1. What moves

The module keeps the source's name, as the first piece did, so that `pin-facility` changes imports only. The third piece adds to the same module.

- **Moves,** 49 definitions: `EvidenceRules`; the constants from `_DOC_KIND_PHRASES` to `_TOKEN_RE`; `_norm_placeholder_key`, `_clean_url_token`, `_url_seg_base`, `_has_doc_query_locator`, `_is_valid_doc_url`, `_strip_phys_dims`, `_record_clause_re`, `_intake_file_re`, `_can_be_excluded`, `_strip_intake_summaries`, `check_manufacturer_doc`; the `_FAC_*` patterns, `_is_valid_fac_detail_id`, `_authority_re`, `_non_sheet_id_re`, `check_facilities_drawing`; and `_ISO_DATE_CANDIDATE_RE`, which the measured-source rules share.
- **Waits for the third piece:** the other date patterns and everything else the measured-source check uses.
- **Stays in camdi-lab:** the imports of the lab's modules, `ROOT`, `TOL`, `LEGACY_SOURCES`, `evidence_rules`, `audit`, `check`, `main`.

`EvidenceRules` moves whole, as one definition. Its `own_acronyms` field is validated here and read only by the third piece's check.

The module imports `dataclasses`, `os`, `re` and `urllib.parse`, and nothing of the pack.

Allowed differences from the source, and no others:
- the module docstring is new;
- every example of a document number, model code or model name in a moved comment or docstring is replaced by a made-up one, since an example may name a document or a machine of camdi-lab's. This covers at least the comments above `_STANDALONE_HYPHEN_DOC_ID_RE`, `_PHYS_DIM_RE` and `_FAC_SHEET_CODE_RE`, and the docstring of `_strip_phys_dims`.

Every reason text and every word list is kept as it is. The word lists hold general equipment, technology and product-family words, maker forms the code treats specially, and `por`: changing an entry or a reason changes a result or a message, and camdi-lab's seam design (D5) settled that they move.

### D2. No new guard

The first piece added guards for arguments that only camdi-lab's data loader refused. Here camdi-lab's seam put its refusals inside `EvidenceRules.__post_init__`, which moves (its design D3), so nothing is added and the code of the moved definitions is the source's.

What it accepts can still weaken a check, and is left as it is:
- `scale` is not checked. camdi-lab's data loader holds it to a finite number above 0 and below 1, and that stays there. It appears only in the scaled-plan reason, so a wrong number changes that reason's text and never whether the source is refused. A value that cannot be multiplied by 100 and written as a number, such as a text, a complex number or an integer too large for a float, raises while the reason is built, so nothing is accepted and no reason is returned.
- An empty list of intake files or scaled plan files is allowed, as the caller's explicit statement.
- A repeated list entry is accepted. camdi-lab's data loader refuses one, and that stays there; here a repeat changes no result.
- A scaled plan entry is not held to a plain file name, as an intake entry is, and it is matched only as written.
- A pattern of ids that compiles and matches nothing, or an authority that is an ordinary citation word, is accepted. A pattern that opens with a flag, as `(?i)`, is refused as no pattern.
- An own acronym is one word if it holds no space, so `QRV,ZTK` is accepted. An authority that starts with the single character `İ` is accepted, and is not found where the source writes it as the authority does, though a source that writes `I` followed by U+0307 can be. One that also ends with `İ` can be missed in both spellings.

### D3. Limits of the rules are carried over

The checks read free text with patterns, and accept some sources that name no findable document: they read no pending wording, and of negation only `no` or `without` directly before a drawing or detail word, after which a sheet number still counts, even one the caller says is no sheet; the drawing authority counts wherever it is named, a revision alone or a placeholder id counts as a locator, `N/A` with `.`, `-` or `_` directly after it counts as the detail mark `N` (a full stop at the end of a sentence is enough), as does `N / A` or `N /A`, and `N-A` counts as a mark, some dates not in ISO form (such as `12 March 2025` or `3/4/2025`) and a year after `drawing` count as a sheet, and the name of an image file counts as a drawing whatever it shows. They also refuse some good sources: a number and unit in a file name, as in `brochure-24V.pdf` or `pump-10kW_manual.pdf`, can be stripped as a size, and the name is then no locator; and the document check reads words in ASCII letters only, so a maker spelled with another letter can go unread. camdi-lab's seam design (D5) lists some of the drawing check's cases; the check of this proposal against the source found more. The reviews of this change found more, each run with made-up values.

- **An id the caller says is no sheet still counts** in a drawing or image file name (`drawing A-900.pdf`), after `drawings`, `sheets`, `drawing ID` or `dwg.`, in brackets, after a hyphen, with `_` directly after it, run on to `DWG` (`DWG734` where the pattern names `734`), or when it is also a sheet number written again elsewhere in the source.
- **A listed word in another spelling is taken for a maker:** a company suffix as `L.L.C.`, `B.V.`, `G.m.b.H.` or `Inc's`; a general equipment word as `Pumps`, `Ovens` or `Vacuum-Pump`; a placeholder as `Unknowns`, `Unknown's` or `N-A`. `3-D` and `2-D` are taken for a model.
- **One locator passes as two:** `drawing A-900, detail A-900-` or `detail A-900_`.
- **A date counts as a detail** with `-` or `_` directly after it.
- **Wrong refusals:** a file name that holds the record's name as a word (`quill-ledger.pdf` where the record is `Ledger`), or an intake file's name with more after it, is cut apart, and the document check can then report no locator.
- **A scaled plan file name with a letter outside ASCII** can be missed in another case, and one with a Greek capital sigma even as written.
- **`3D` and `systems` apart** are read as `3D Systems` where what stands between them is punctuation or is removed before words are read, as in `3D data sheet, systems`.
- **A record name can change what is read:** where it ends in a word such as `model`, the word after it can count as a maker, and with `_` against it a name of an id's form can serve as the locator.
- **An intake file's name can still count** with `_` directly after it, as in Markdown italics: an id inside it is read as a document's locator or as a sheet number.
- **Other false passes, document check:** an ordinary capitalised word can be taken for a maker (`Monday`), a bare year for a model, `catalog 2024` for a document number, and a URL can be taken for a locator for a digit in its path (`/404`). A `_` directly before a capital `N/A` hides the placeholder, so after `model` its `N` is read alone and taken for a model (`model _N/A_`).
- **Other false passes, drawing check:** a code of a sheet number's form counts as one (`RFI-204`, a room `B-104`), a capital `I` after `note` or `section` counts as a mark, and one file name that holds a sheet number, given twice, serves as both locators (`A-900.pdf, detail A-900.pdf`).
- **Other wrong refusals:** a model ending in a unit's letters (`ZT-8800A`); a model of seven or more characters written with `_`; a model known only by inner capitals with no lower-case letter before the capital (`XPro`); a word that starts `TBA` or `TBD`; `revision number 3`; a product URL with no digit; a sheet number with a letter suffix and no keyword; `details 5`; and an authority written with a line break or two spaces.

camdi-lab behaves the same way today, and closing one is a new rule that changes results, which a move must not do. They should be settled before a gate relies on these rules. S-007 records them; the seat's limit of open suggestions kept the drawing check's cases and the accepted caller values of D2 from their own, so this section is their record until one frees. The spec below says only what the code holds.

### D4. Tests and proof

- New tests on made-up makers, models, documents, drawings and authority names. No camdi-lab test, fixture or cited source is copied. The two maker forms the code treats specially may be used.
- Every reason text has a test that gets it, and every refusal of `EvidenceRules`. Every field but `own_acronyms`, which no check here reads, is shown to change a result or a message.
- A word list or a pattern can lose an entry and stop refusing, and a test that reads the list from the module cannot see it. So the tests state the words they expect themselves, and a mutation pass on temporary copies drops list entries and pattern alternatives and changes conditions; what survives is judged and reported.
- Parity with camdi-lab is shown by a local run, not in CI: the 49 definitions compare equal as syntax trees, docstrings apart, and the sources of camdi-lab's evidence tests and register, with its own rules, give the same results through the pack. The PR body reports pass or fail and counts only.
- A local scan of the branch's diff, commit messages and PR body for camdi-lab's ids, names, figures, evidence values and cited documents. The list of words is not committed. Expected hits are the general words and reason texts of D1 and the source repository's name. The scan takes its words from camdi-lab's register, data, tests and specs, and compares them with spaces and hyphens removed too.

## Risks / Trade-offs

- A word list carries the trade of the lab it was written for → it is a list of general words that the checks need to refuse a citation; camdi-lab's seam design and card D-001 A move it as it is.
- The copy drifts from camdi-lab before the pin → `pin-facility` runs the comparison again against the tag.
- The tests miss a dropped entry → the mutation pass of D4; both reviews compare the module with its source.
