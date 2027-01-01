## 1. The reader

- [x] 1.1 Add `pack.toml` (`[pack] name = "facility"`), `.gitignore`, `python/facility_pack/__init__.py` and `tests/` with its path setup; verify `python3 -m unittest discover -s tests -t .` runs
- [x] 1.2 Write failing tests on made-up rooms, with room coordinates and panel limits that differ from camdi-lab's, for `read_register`: a valid register; every argument required; the scenarios of `facility-register`, with the F3 and F4 probes, and for the exit-depth source rule of `_Row.ehs_figure`, which no read reaches until the layout piece; verify they fail for lack of the module
- [x] 1.3 Copy `register.py` as design D1 lists it; verify every test of 1.2 passes but the guards of D3
- [x] 1.4 Add the guards of design D3; verify all of 1.2 passes

## 2. Geometry and fit check

- [x] 2.1 Write failing tests on made-up rooms for the scenarios of `fit-check`, with the F11 probes and confirmed against stated zone widths; verify they fail for lack of the modules
- [x] 2.2 Copy `zones.py` and `check_fit.py` as design D1 lists them; verify the tests pass and that importing the three modules loads only the standard library and the pack

## 3. CI and proof

- [ ] 3.1 Run the tests in the `generated` job of `.github/workflows/checks.yml`; verify the job's log on the PR shows them
- [ ] 3.2 Add the README section (what the pack gives and what a product passes in); verify its example runs as written
- [ ] 3.3 Run the comparison of design D6 against camdi-lab `cc6bdb1`, in a temporary folder; record pass or fail and counts for the PR body
- [ ] 3.4 Run the local scan of design D6 over the branch's diff and the PR body; verify the only hit is the fixed example date in the reader's message (design D1)
- [ ] 3.5 Run `bash tools/generate.sh` and `openspec validate facility-register-fit --strict`; verify both pass with nothing generated changed

## Workflow follow-up

- `openspec archive`, self-review, merge `origin/main`, push, `gh pr ready`; then the approval and the safety second review.
