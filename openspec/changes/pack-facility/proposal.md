**Owner:** Claude B. **Reviewer:** Antigravity or ChatGPT B. **Lane:** 2. **Safety second review:** Claude A.

## Why

The pack's gates stop at the ways out. It does not yet check sprinkler clearance or installation space, run the gates over a layout's phases, or say which measurements matter. This is the last of the six pieces of v0.1.0 (card D-001, answer A; phase `v0`, `pack-facility`).

It is in a critical area (`python/`): it needs the approval and the safety second review, and carries no `Kind`. No card: no number or rule is chosen or changed.

## What Changes

- `python/facility_pack/check_layout.py`: the sprinkler gate, the installation-space gate, the shower and eyewash lists, the per-phase report and the ranking of the estimates that decide it. Copied from camdi-lab at `cc6bdb1`, names unchanged.
- `python/facility_pack/measure_list.py` (new): the wall distances, the values of a site that decide a result, and their ranking, with the names camdi-lab's visit sheet reads.
- One new function in it, not a copy: the selection of the values to measure first, by what decides a result and by the product's priorities, which the product passes in (design D3).
- The two ids that stand for the corridor and the exterior move to `register.py`, so that the gates can import the layout reader without a cycle (design D2). Their values and the names `check_layout.CORRIDOR` and `check_layout.EXTERIOR` stay.
- Tests on made-up rooms, with two made-up products that set different priorities.
- The README sections for `layout`, `check_layout` and `measure_list` that are owed, and the existing example's `needs_zone`, which must read the label as well as the kind.

**What does not change:** any rule, criterion, tolerance, result or message of what is already in the pack. What is copied gives camdi-lab's results. No command goes under `bin/`.

**Read before relying on a clean result:** the gates as camdi-lab has them pass unsafe layouts. The specs state the limits of what this change adds; closing them needs new rules, which a move does not choose.

## Size

592 non-blank, non-comment source lines to copy, docstrings included, counted at `cc6bdb1` (D-001 had 587 at an earlier commit), and the selection. Tests are written new. One piece, as D-001 A sized it; no split.

## Capabilities

### New Capabilities

- `clearance-gates`: the sprinkler gate, the installation-space gate and the shower and eyewash lists on a phase state.
- `phase-reports`: every gate on each phase, and the estimates that decide the results, ranked.
- `measure-list`: the values of a site that decide a result, their ranking, their distances from walls, and the selection of what to measure first.

### Modified Capabilities

None. No requirement of an existing spec changes.

## Impact

- Edited: `python/facility_pack/check_layout.py`, `register.py` and `layout.py` (the two ids), `check_register.py` (one comment), `README.md`, `SIDE_QUESTS.md`, `tests/test_package.py`.
- New: `python/facility_pack/measure_list.py` and tests under `tests/`.
- camdi-lab is not touched; it pins the pack later (`pin-facility`). The v0.1.0 tag is the owner's, by `jig ship`.
- No card number is taken.
