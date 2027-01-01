**Owner:** Claude B. **Reviewer:** Antigravity or ChatGPT B. **Lane:** 2. **Safety second review:** Claude A.

## Why

The pack holds no code yet. This is the first of the six pieces of v0.1.0 (card D-001, answer A; phase `v0`, `facility-register-fit`): the register reader and the fit check, which the layout gates of the later pieces are built on. camdi-lab's seam changes have merged, so the definitions can be copied as they stand at camdi-lab `cc6bdb1`.

It is in a critical area (`python/`, `.github/workflows/checks.yml`): it needs the approval and the safety second review, and carries no `Kind`. No card: no number is chosen or changed.

## What Changes

- `python/facility_pack/register.py`, `zones.py`, `check_fit.py`: camdi-lab's definitions, under the same module and definition names. The lab's entry `read`, its panel classification, its imports of lab data, and the fit check's command and report writer stay there.
- The reader refuses caller arguments that would switch a check off: panel limits, allowed rooms, the authority's name and the classification's answer. camdi-lab's data loader guards the first three today and does not move; the fourth was fixed in its entry function (design D3).
- Tests on made-up rooms under `tests/`, with the probes of findings F3, F4 and F11.
- The `generated` CI job runs the tests. A root `pack.toml`, a `.gitignore` and a short README section are added.

**What does not change:** any rule, criterion, tolerance or result, and any message on an invalid register. No command goes under `bin/`: nothing moved here is one.

## Size

About 560 non-blank, non-comment source lines, docstrings included, counted at `cc6bdb1` (D-001 had 522 at an earlier commit). Tests are estimated at about 600, written new. One piece, as D-001 A sized it; no split.

## Capabilities

### New Capabilities

- `facility-register`: reading and validating a facility's register, with the facility's own rules passed in.
- `fit-check`: plan geometry of footprints and clear zones, and the fit check that returns findings as data.

### Modified Capabilities

None.

## Impact

- New: `python/facility_pack/`, `tests/`, `pack.toml`, `.gitignore`. Edited: `.github/workflows/checks.yml`, `README.md`.
- camdi-lab is not touched; it pins the pack later (`pin-facility`).
- No card number is taken.
