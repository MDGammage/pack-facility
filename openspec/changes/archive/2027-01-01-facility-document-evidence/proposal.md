**Owner:** Claude B. **Reviewer:** Antigravity or ChatGPT B. **Lane:** 2. **Safety second review:** Claude A.

## Why

The second of the six pieces of v0.1.0 (card D-001, answer A; phase `v0`, `facility-document-evidence`): the rules that say whether a source cited for a size or a position is the kind of document its basis needs. camdi-lab's seam changes have merged, so the definitions can be copied as they stand at camdi-lab `cc6bdb1`.

It is in a critical area (`python/`): it needs the approval and the safety second review, and carries no `Kind`. No card: no number is chosen or changed, and the seams left no value or rule open in what moves here.

## What Changes

- `python/facility_pack/check_register.py`, new: `EvidenceRules`, the check of a manufacturer's document, the check of a building drawing and what those two use, under the same definition names as in camdi-lab.
- The caller passes its own values in an `EvidenceRules`, which has no default and refuses what camdi-lab's definition refuses.
- Tests on made-up makers, documents and drawings under `tests/`.
- The README names the module and what a caller passes.

**What does not change:** any rule, result or reason text. The checks for a measured source, the check of each basis and the walk over a layout's dimensions are the third piece. No command goes under `bin/`, and no gate reads these rules until the third piece lands.

## Size

About 630 non-blank, non-comment source lines, docstrings included, counted at `cc6bdb1` (D-001 had 559 at an earlier commit). Over 40% is word lists and patterns. Tests are written new. One piece, as D-001 A sized it; no split.

## Capabilities

### New Capabilities

- `document-evidence`: whether a cited source is a manufacturer's document or a building drawing, with the caller's own values passed in.

### Modified Capabilities

None.

## Impact

- New: `python/facility_pack/check_register.py` and its tests. Edited: `README.md`.
- camdi-lab is not touched; it pins the pack later (`pin-facility`).
- No card number is taken.
