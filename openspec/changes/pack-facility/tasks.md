## 1. The two ids

- [x] 1.1 Move `CORRIDOR` and `EXTERIOR` to `register.py` and import them in `check_layout.py` and `layout.py` (design D2); verify every existing test passes unchanged

## 2. The sprinkler and installation-space gates and the station lists

- [x] 2.1 Write failing tests for the `clearance-gates` scenarios; verify they fail for lack of the functions
- [x] 2.2 Copy the gate and station definitions of design D1, and `_est`, which `clearance` reads; verify the tests pass

## 3. The phase reports

- [x] 3.1 Write failing tests for the `phase-reports` scenarios; verify they fail
- [x] 3.2 Copy the result, estimate and report definitions, with the `layout` import; verify the tests pass

## 4. The measure list

- [ ] 4.1 Write failing tests for the `measure-list` scenarios, with two made-up products that set different priorities on one register
- [ ] 4.2 Create `measure_list.py` with the copied definitions and `select_first` (design D3); add it to `tests/test_package.py`; verify the tests pass

## 5. Words and proof

- [ ] 5.1 Bring the module docstrings up to date and add the README rows and sections owed (`layout`, `check_layout`, `measure_list`); make the example's `needs_zone` read the label as well as the kind, and run every example as written
- [ ] 5.2 Check that every name camdi-lab's report writers import from the gates and the measure list exists in the pack
- [ ] 5.3 Run the parity comparison and the mutation pass of design D4; record pass or fail and counts for the PR body
- [ ] 5.4 Have fresh agents try to falsify each spec, README and moved-docstring sentence; fix what they break
- [ ] 5.5 Scan the branch's diff, commit messages and PR body for site facts; run `bash tools/generate.sh` and `openspec validate pack-facility --strict`

## Workflow follow-up

- `openspec archive`, self-review, merge `origin/main`, push, `gh pr ready`; then the approval and the safety second review.
