## 1. The fixture and the reader's refusals

- [x] 1.1 Add `tests/lanes.py`: a made-up register and layout with two rooms and a passage between them, a passage room, a lane room, a door joining those two and an exit from the lane room to `exterior`, with its own register read; verify both readers accept it
- [x] 1.2 Write failing tests for the two refusals of design D5 in `tests/test_egress_guards.py`, then add them to `layout.py`; verify they pass and every earlier test still does

## 2. The egress lane and room exits

- [x] 2.1 Write failing tests for the lane and room-exit scenarios of `egress-exits`, with the F2 probe in the passage leg, the F12 probes (a mounted item below the headroom and one above it), and the authority's width both blank and given; verify they fail for lack of the functions
- [x] 2.2 Copy the egress and room-exit definitions and `_parent` as design D1 lists them, with the `register` import; verify the tests pass

## 3. The doorways

- [x] 3.1 Write failing tests for the doorway scenarios, with the F2 probes (a body in an exit, and in the only door of a split half), and the authority's depth both blank and given; verify they fail for lack of the gate
- [x] 3.2 Copy the doorway definitions as design D1 lists them, with the `zones` import, and extend the module docstring; verify the tests pass and that importing the pack's modules loads only the standard library and the pack

## 4. Proof

- [x] 4.1 Run the comparison of design D3 against camdi-lab `cc6bdb1`, in a temporary folder; record pass or fail and counts for the PR body
- [x] 4.2 Record any further gap found on the way in design D4 and in the spec's requirement
- [x] 4.3 If the change holding `README.md` (#7) has merged, add the sections for `layout` and `check_layout` (what they give, what a product passes in, and what the guards cannot check) and make the existing example's classification read the label as well as the kind, with the example run as written; otherwise leave them owed and say so in the PR. Owed: #7 had not merged at close; see the PR body and `SIDE_QUESTS.md`.
- [x] 4.4 Run the local scan of design D3 over the branch's diff and the PR body; verify nothing site-specific is in them
- [x] 4.5 Run `bash tools/generate.sh` and `openspec validate facility-egress-exits --strict`; verify both pass with nothing generated changed

## Workflow follow-up

- `openspec archive`, self-review, merge `origin/main`, push, `gh pr ready`; then the approval and the safety second review.
