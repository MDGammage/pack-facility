**Owner:** Claude B. **Reviewer:** Antigravity or ChatGPT B. **Lane:** 2. **Safety second review:** Claude A.

## Why

The third of the six pieces of v0.1.0 (card D-001, answer A; phase `v0`, `facility-measured-evidence`): the rule for a measured source, and the check that each value's basis has its kind of source. camdi-lab's seam changes have merged, so the definitions can be copied as they stand at camdi-lab `cc6bdb1`.

It is in a critical area (`python/`): it needs the approval and the safety second review, and carries no `Kind`. No card: no number is chosen or changed, and the seams left no value or rule open in what moves here.

## What Changes

- `python/facility_pack/check_register.py` gains the check of a measured source, the check of one value against its basis and the walk over a register's and a layout's values, under the same definition names as in camdi-lab.
- The caller's own acronyms, which `EvidenceRules` already takes, are used by a check for the first time.
- Tests on made-up names, dates and rooms under `tests/`.
- The README says what the three give, and no longer says that no check reads `own_acronyms`.

**What does not change:** any rule, result or reason text. The pack runs no evidence check over a register by itself: camdi-lab's loop that does, with its kept historical sources, stays in camdi-lab, so no command goes under `bin/` and no gate reads these rules.

## Size

44 definitions, 605 non-blank, non-comment source lines, docstrings included, counted at `cc6bdb1` (D-001 had 613 at an earlier commit). Most are patterns, word lists and the name rules. Tests are written new. One piece, as D-001 A sized it; no split.

## Capabilities

### New Capabilities

- `measured-evidence`: whether a source cited for a measured value carries the date of the measurement and who made it.
- `dimension-evidence`: which check each value's basis calls for, and which values of a register and a layout are walked.

### Modified Capabilities

None. `document-evidence` keeps its requirements.

## Impact

- Edited: `python/facility_pack/check_register.py`, `README.md`. New tests.
- No file that an open PR held when this was proposed is touched; `tests/test_package.py`, then held by PR #9, needed no change here.
- camdi-lab is not touched; it pins the pack later (`pin-facility`).
- No card number is taken.
