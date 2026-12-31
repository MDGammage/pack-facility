# Decisions waiting on Michael

Each card is answered in the jig portal; `jig cards pending` lists the answers to write back. Format (one card):

    ### D-001 · <the question, under 120 characters>

    | | |
    |---|---|
    | Status | open |
    | Raised | <date>; <where it came from> |
    | Owner | <the section or file that owns the answer> |
    | Read | <links> |

    <context: what is at stake, and what each option would cost and change>

    **Options**

    - **A.** <option> *(recommended)*
    - **B.** <option>

An answered card keeps its options and gains `**Answer (<who>, <date>):** <what was chosen; where it was written back>`, with its Status set to `answered <date>`.

A card raised by a change names it in its Raised row as ``change `<name>` ``: pausing the card holds that change, the first one the row names. A card that names no change holds nothing when paused.

## Open

## Answered

### D-001 · How should the `pack-facility` change be split, and where is its code made generic?

| | |
|---|---|
| Status | answered 2026-12-31 |
| Raised | 2026-12-29; change `pack-facility`, before its proposal |
| Owner | `.jig/phases.toml`, phase `v0` (and camdi-lab's, for option A) |
| Read | `.jig/phases.toml`; `AGENTS.md` sections 2 and 7; camdi-lab, `docs/design/2026-12-19-camdi-lab-replan-design.md` sections 2 and 5.1 |

The one change `pack-facility` would bring in about 3,350 source lines. `AGENTS.md` section 2 asks for a change to be one piece of work a reviewer can read at one sitting, and to be split before it is proposed. Only you add entries to a `.jig/phases.toml`.

The design (section 2) chose two steps: the lab-specific parts are taken out in camdi-lab, proved by identical output, and the generic modules then move unchanged. The two camdi-lab changes for that are archived, but the code at camdi-lab `58fa1d3` still cannot move unchanged: it imports lab modules and SolidCraft, reads lab constants and names, and holds some numbers that a pack may not default. So you also choose where that remaining work is done.

Every piece in the pack is critical: it needs an approval and a safety second review, and none is marked `build`. The v0.1.0 tag and camdi-lab's pin wait for the last one.

**The six pieces,** for A and B (each `after` the ones named):

| Change | What moves | Source lines | Test lines, rough | After |
|---|---|---|---|---|
| `facility-register-fit` | register and row validation; fit and clear-zone geometry | 522 | 610 | `camdi-lab:gates-return-findings` (A: also `camdi-lab:facility-last-seams`) |
| `facility-document-evidence` | evidence rules for document and drawing citations | 559 | 170 | `facility-register-fit` |
| `facility-measured-evidence` | evidence rules for a measured source, and the check for each basis | 613 | 165 | `facility-document-evidence` |
| `facility-layout-paths` | layout and phase state; placement and conflict gates; door paths | 566 | 900 | `facility-register-fit` |
| `facility-egress-exits` | egress lane; exit openings and doorways | 503 | 640 | `facility-layout-paths` |
| `pack-facility` | sprinkler, clearance and station gates; per-phase results and ranking; measure-list core and priority selection | 587 | 875 | `facility-egress-exits`, `facility-measured-evidence` |

Source lines are non-blank, non-comment lines, docstrings included, at `58fa1d3` (counted 2026-12-29). They leave out the selection of items by priority, which the design's test with two made-up products needs. Test lines are an unchecked estimate of the existing tests that go with each piece; some will need rewriting on made-up rooms. The last change keeps the name `pack-facility` because camdi-lab's `pin-facility` waits on it.

**A. Finish the seams in camdi-lab, then move in six pieces.** Keeps the design. A new camdi-lab change, `facility-last-seams` (critical, both reviews), takes out the lab imports, names and numbers and must leave every generated file identical on the lab's data. Its size is not counted; if its proposal finds it too large for one review, you get another card. The pack waits for it, and there is at least one more PR with two reviews.

**B. Move in six pieces and make each generic on the way.** Departs from the design's two steps. No camdi-lab change, so the pack starts now. But each review reads changed code as well as moved code, and whether behaviour changed on the lab's data is proved only at `pin-facility`, after all six have merged.

**C. One change,** read commit by commit, made generic in the pack as in B. No new phase entries, but one PR of about 3,350 source lines and its tests, as an exception to the size rule. A finding in one part holds all of it.

**Options**

- **A.** Seams first in camdi-lab, then six pieces *(recommended)*
- **B.** Six pieces, made generic in the pack
- **C.** One change

**Answer (Michael, 2026-12-31):** A. Seams first in camdi-lab, then six pieces. Written back in `.jig/phases.toml`, phase `v0`: the six changes of the table, with the first after `camdi-lab:facility-last-seams`. camdi-lab's `.jig/phases.toml` already has that entry.
