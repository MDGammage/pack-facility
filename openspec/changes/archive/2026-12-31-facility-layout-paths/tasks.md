## 1. The layout reader and phase states

- [x] 1.1 Add a test helper that writes made-up `moves.csv`, `construction.csv` and gate figures beside the register of `tests/rooms.py`, with rooms, doors, phases and figures that differ from camdi-lab's, and a clear-zone classification that reads the label
- [x] 1.2 Write failing tests for the scenarios of `layout-phases`, with the F3 probes (built item sizes, partition thickness, clear depth, numbers that are not finite) and the F4 probe (a built panel with a blank side), each guard of design D2, and the exit-depth source rule of the register reader through a layout read; verify they fail for lack of the module
- [x] 1.3 Copy `layout.py` as design D1 lists it; verify every test of 1.2 passes but the guards
- [x] 1.4 Add the guards of design D2; verify all of 1.2 passes

## 2. The gates

- [x] 2.1 Write failing tests for the scenarios of `layout-gates`, with the F11 probes on placement (a moved item, a built item, a half of a split room) and an undecided item through the conflict gate; verify they fail for lack of the module
- [x] 2.2 Copy the definitions of `check_layout.py` as design D1 lists them; verify the tests pass and that importing the pack's modules loads only the standard library and the pack

## 3. Proof

- [x] 3.1 Run the comparison of design D5 against camdi-lab `cc6bdb1`, in a temporary folder; record pass or fail and counts for the PR body
- [x] 3.2 Add any further gap found on the way to design D3, and record it with `jig suggest` while the seat has room for one
- [ ] 3.3 Deferred, not done here: the change holding `README.md` (#7) had not merged at close. Owed with the next piece (design, Risks; `SIDE_QUESTS.md`): the README section (what the two modules give, what a product passes in, and the two things of design D2 the guards cannot check), and the existing README example's classification reading the label as well as the kind, with the example run as written
- [x] 3.4 Run the local scan of design D5 over the branch's diff and the PR body; verify nothing site-specific is in them
- [x] 3.5 Run `bash tools/generate.sh` and `openspec validate facility-layout-paths --strict`; verify both pass with nothing generated changed

## 4. Review of PR 8

- [x] 4.1 Write failing tests for a move of a shared equipment number and for a partition whose half is already a room, with the controls that must still read
- [x] 4.2 Refuse both in `read_layout` (design D6); verify all tests pass
- [x] 4.3 Write failing tests for a repeated room id and for a room named `outside` or `exterior`, with the control that openings to both places still read
- [x] 4.4 Refuse them in `read_layout` (design D6); verify all tests pass
- [x] 4.5 Write a failing test for an opening with the id `corridor`, refuse it in `read_layout` (design D6), and verify all tests pass

## Workflow follow-up

- `openspec archive`, self-review, merge `origin/main`, push, `gh pr ready`; then the approval and the safety second review.
