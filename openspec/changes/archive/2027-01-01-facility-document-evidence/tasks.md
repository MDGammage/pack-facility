## 1. Tests first

- [x] 1.1 Write failing tests on made-up values for `EvidenceRules`: no default on a field or a `rules` argument, each refusal of `document-evidence`, the empty list; verify they fail for lack of the module
- [x] 1.2 Write failing tests on made-up documents for `check_manufacturer_doc`: each reason, each form of locator and URL rule, each maker and model rule; verify they fail the same way
- [x] 1.3 Write failing tests on made-up drawings for `check_facilities_drawing`: each reason, the sheet and detail forms, excluded files and refused ids; verify they fail the same way

## 2. The module

- [x] 2.1 Copy `check_register.py` as design D1 lists it; with every example of D1 replaced by a made-up one; verify each comment and docstring by eye, that the tests pass, and that importing it loads only the standard library and the pack
- [x] 2.2 Add the module and the fields of `EvidenceRules` to the README, with an example; verify the example runs as written

## 3. Proof

- [x] 3.1 Run the comparison of design D4 against camdi-lab `cc6bdb1`, in a temporary folder; record pass or fail and counts for the PR body
  - Passed, 2027-01-01, on head 5cce50a: 49 of 49 definitions equal; 103 tests of three of the source's modules and its register check ran with no failure (65 of those tests, in two modules, call these rules); 109 rule constructions and 466 check calls recorded from them and replayed, and 1721 distinct texts put through both checks (3442 calls), with no mismatch. A copy of the module with one reason text changed failed the same run.
- [x] 3.2 Run the mutation pass of design D4 on temporary copies; add tests until each survivor that matters to the spec is caught; record what is left
  - Run on copies of the source, whose 49 definitions equal the module's. What survives was judged by reading, and in places by random inputs, not proved: list entries and alternatives that another rule or a flag already covers (the URL locale segments among them, which change no result), redundant guards, conditions of the drawing check that no input appears to reach, and some word boundaries and repeat marks of the size, id and revision patterns.
- [x] 3.3 Record with `jig suggest` the drawing-check limits of design D3 and the accepted values of D2, if the seat's limit of open suggestions allows; otherwise name them in the PR body
  - No slot was free (five open), so the PR body names them.
- [x] 3.4 Run the local scan of design D4 over the diff, the commit messages and the PR body; verify only the expected hits
  - Run over the diff, the commit messages and the PR body before the push: only made-up test values, the general words and reason texts of design D1 and the source repository's name; the control was flagged. Run it again at close.
- [x] 3.5 Run `bash tools/generate.sh` and `openspec validate facility-document-evidence --strict`; verify both pass with nothing generated changed

## Workflow follow-up

- `openspec archive`, self-review, merge `origin/main`, push, `gh pr ready`; then the approval and the safety second review.
