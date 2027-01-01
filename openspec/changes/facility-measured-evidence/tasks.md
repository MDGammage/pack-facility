## 1. Tests first

- [x] 1.1 Write failing tests on made-up sources for `check_measured_source`: every scenario of `measured-evidence`, each reason, each date form, each observer place, the words that end a field's claim to the date, the own acronyms; verify they fail for lack of the function
- [x] 1.2 Write failing tests for `check_dim_evidence`: every scenario of the basis requirements, each subject kind, each message; verify they fail the same way
- [x] 1.3 Write failing tests for `iter_register_dims` on the pack's `Register` and `Layout`: one with every value filled that states every key, label and subject kind, and one with the optional values `None`; verify they fail the same way

## 2. The module

- [x] 2.1 Copy the 44 definitions of design D1 into `check_register.py`; replace examples as D1 says; verify each comment and docstring by eye, that the tests pass, and that importing it loads only the standard library and the pack
- [x] 2.2 Update the module docstring and the README: the three functions, that the pack runs no check over a register by itself, that `own_acronyms` is a set or frozenset and is now read; verify the README example runs as written

## 3. Proof

- [ ] 3.1 Run the comparison of design D4 against camdi-lab `cc6bdb1`, in a temporary folder, with its broken-copy control; record pass or fail and counts for the PR body
- [ ] 3.2 Run the mutation pass of design D4 on temporary copies; add tests until each survivor that matters to a spec is caught; record what is left
- [ ] 3.3 Record the limits of design D3 with `jig suggest` if a slot is free; otherwise name them in the PR body
- [ ] 3.4 Run the local scan of design D4 over the diff, the commit messages and the PR body; verify only the expected hits and that the control is flagged
- [ ] 3.5 Run `bash tools/generate.sh`, the whole test suite and `openspec validate facility-measured-evidence --strict`; verify they pass with nothing generated changed

## Workflow follow-up

- `openspec archive`, self-review, merge `origin/main`, push, `gh pr ready`; then the approval and the safety second review.
