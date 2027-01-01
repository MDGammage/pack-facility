**Owner:** Claude A, backing up main-worker (Claude B). **Reviewer:** Antigravity or ChatGPT B. **Lane:** 2. **Safety second review:** Claude B.

## Why

The pack reads a register and checks what exists. It cannot yet check a proposed layout. This is the fourth of the six pieces of v0.1.0 (card D-001, answer A; phase `v0`, `facility-layout-paths`): the layout reader and phase states, and the placement, conflict and door-path gates, which the egress and later gates are built on. camdi-lab's seam changes have merged, so the definitions can be copied as they stand at camdi-lab `cc6bdb1`.

It is in a critical area (`python/`): it needs the approval and the safety second review, and carries no `Kind`. No card: no number is chosen or changed.

## What Changes

- `python/facility_pack/layout.py`: moves and construction items read from a register's folder, the authority's figures, and the facility's state after each phase. The lab's entry functions and its imports of lab data stay in camdi-lab.
- `python/facility_pack/check_layout.py`: the placement, conflict and door-path gates, with the station test the conflict gate calls, returning findings as data. The other gates, the per-phase results, the commands and the report writers stay for later pieces or in camdi-lab.
- The layout reader refuses caller arguments that would switch a check off: the list of phases, the gates' figures, the undecided items, the panel rules and the authority's name (design D2).
- Added in review (design D6): the reader also refuses a move of a number two register rows share, a partition whose half would have the id of a room the register has, a room id the register gives twice, a room with the id of the corridor (`outside`) or the exterior (`exterior`), and an opening with the id `corridor`.
- Tests on made-up rooms, with the probes of findings F3 and F4 on the layout reader and F11 on placement.
- No README section here: the open change #7 holds `README.md`. The section is owed with the next piece (design, Risks). The reader's docstring states the two things its guards cannot check.

**What does not change:** any rule, criterion or tolerance. Results and invalid-file messages do not change either, except for the refusals of design D6, each with a new message: such input is refused where camdi-lab gives a result. No command goes under `bin/`.

## Size

596 non-blank, non-comment source lines, docstrings included, counted at `cc6bdb1` (D-001 had 566 at an earlier commit). Tests are written new; D-001 estimated about 900 lines, unchecked. One piece, as D-001 A sized it; no split.

## Capabilities

### New Capabilities

- `layout-phases`: reading a layout's moves, construction items and authority figures, and forming the facility's state after each phase.
- `layout-gates`: the placement, conflict and door-path gates on a phase state.

### Modified Capabilities

None.

## Impact

- New: `python/facility_pack/layout.py`, `check_layout.py`, and their tests. `README.md` is not edited here.
- No existing module of the pack is edited.
- camdi-lab is not touched; it pins the pack later (`pin-facility`).
- No card number is taken.
