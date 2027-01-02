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

### D-003 · Should a register cell that runs over two lines, such as a two-line note, be refused?

| | |
|---|---|
| Status | answered 2027-01-02 |
| Raised | 2027-01-01; change `facility-refuse-broken-input`, ChatGPT B's review of PR #15 at `b9cdf7c` |
| Owner | `.jig/phases.toml`, phase `v0`, change `facility-refuse-broken-input` |
| Read | PR #15; its `design.md` (D1 and Risks) under `openspec/changes/archive/` on its branch; card D-002, group 1 |

The change's scope asks for two things that cannot both hold for every file: refuse an unclosed quote, and read input that is valid today as before. Two stray quotes, one in a row and one in the same column of a later row, turn both rows into one row with a two-line cell. The later row, which may be an exit door, is gone, and the row has the right number of cells. The file can be byte for byte what a spreadsheet writes for a real two-line note, so no rule tells every such pair apart. (A quote that is never closed is refused under every option.)

PR #15 now refuses a cell that has a line break and at least as many commas as a whole row has between its cells. In `corridor.csv` (five columns, `note` last) that is four commas, so it refuses this valid note, which reads today:

    corridor_width,7,measured,Tape 2027-01-01,"Checked bays A, B, C, D, E.
    Narrowest point."

At a look on 2027-01-01, no cell of camdi-lab's register CSV files held a line break, so no option refuses its files as they stand on this ground.

**Options**

- **A.** Refuse every line break in a data cell. No quoted cell can then run over rows, so stray quotes cannot swallow a row. It is the simplest rule. Every two-line note is refused, with a message to remove the line break, including short ones that PR #15 still reads. Allowing some later would not refuse any file that reads under A. *(recommended)*
- **B.** Narrow PR #15's rule by where the commas fall, using the cell's column. The note above then reads. Some valid notes are still refused: the same two lines the other way round (`Narrowest point.` first) is one. Rows swallowed by two or three stray quotes were all still refused in Claude B's trials on made-up tables (not committed); with four or more, some rows are lost without an error under PR #15's rule too (option C), and in a few more files under this one.
- **C.** Keep PR #15's rule. It refuses the note above and any two-line cell with that many commas; shorter two-line notes read. With four or more stray quotes, some files that lose rows still read without an error. No new code.
- **D.** Read every two-line cell. No valid note is refused, but the pair of stray quotes described above is read without an error, and a row can vanish. This leaves part of D-002 group 1's unclosed-quote case open.

**Answer (Michael, 2027-01-02):** A. Refuse every line break in a data cell, with a message to remove the line break, short two-line notes included. Written back in `.jig/phases.toml`, phase `v0`, in the scope of `facility-refuse-broken-input`.

### D-002 · Which known safety gaps must be closed before v0.1.0 is tagged?

| | |
|---|---|
| Status | answered 2027-01-01 |
| Raised | 2027-01-01; the designs and reviews of phase `v0`, checked again on the code of PR #11 |
| Owner | `.jig/phases.toml`, phase `v0` |
| Read | `SIDE_QUESTS.md`; `jig suggest list` (S-002 to S-010); the Gaps or Limits section of each `design.md` under `openspec/changes/archive/`; PR #11, design D5 |

The pack's gates pass some unsafe layouts and accept some broken input. The five merged pieces copied camdi-lab's rules and added a few refusals; camdi-lab's own copy has the inherited gaps today. `jig ship`, which only you run, makes the tag, and camdi-lab's pin waits for it. This card holds the tag, not PR #11.

The examples below were run on made-up rooms at commit `200de8c` of PR #11, by helper agents of the seat raising this card; those on the measure list and on estimates, added the same day, were run at commit `7869495`. They are the main ones, not the full list.

**1. Broken input that is read without an error, or stops with a bare Python error.** Each is closed by refusing the input.

- An unclosed quote swallows the rows after it; in one run a second exit door vanished. A `fixed.csv` row cut short can drop the clear zone of an item that is not a panel. An unquoted comma in a built item's `por_ref` can take it out of later phases.
- A built item mistyped as `utility`, or a move mistyped as `out`, is not checked (refusing their unused cells would catch it). A second move of one item in one phase silently wins. A built item with a panel's id is left out of that panel's zone check.
- An `ehs.csv` panel working width replaces the register's wider one even with `TBD` as its source, and removes the "undetermined" result. The egress lane width's source is not checked either.
- A fixed or built item's id beginning with `#`, or two partitions in one room, can crash the gates.
- The measure list looks today's values up by id. With a repeated equipment number or fixed id, or a fixed id beginning with `#`, it can drop a value to measure behind a fit-check finding, ask for another row's, or list one for a finding the fit check does not have. The fit check's failures, overlaps and encroachments are not changed, but its own list of values to measure can lose entries to a repeated equipment number.
- Also in this group: repeated room rows (the fit check used alone takes the last), repeated equipment, fixed or construction ids, room outlines or openings with no size, a partition outside its room, and superscript digits in a number.

**2. Partitions: two false passes already marked "settle before v0.1.0".**

- A partition ending just short of a side wall reports no cut door there, and a move through that door can pass.
- A partition across a room that is not convex can leave a sealed piece that no gate reports.

**3. Things the gates do not look at.** Each needs a new or changed rule, and can change results on a real layout.

- A panel's working space turned past a wall reads clean. An existing fixed item is not checked against the room outline, clear zones or sprinkler heads (a cabinet in a panel's working space gives nothing).
- The egress lane misses an item recorded in another room but standing in it, and a notch in its own room's outline. No gate compares a lane door's width with the lane.
- A door to `outside` not marked as an exit counts as a way out.
- An estimated door wider than a route's narrowest opening is not tested for scale error, so one the item barely clears passes with nothing to measure (S-008). A half of a split room runs to the partition's centre line, so a space can "fit" into the wall's thickness.
- A blank head height puts the sprinkler heads at the ceiling. A machine's installation space is tried against the room's outline only, not against what stands in the room.
- A station labelled `eye wash`, with a space, is not recognised, so a last-phase overlap with it is not a `fail`.
- The sprinkler gate takes an estimated height, of a body or of the heads or ceiling, as exact: with 1.25 ft required under a 10 ft ceiling, a body estimated at 8.75 ft gets no finding from it, and one at 8.77 ft fails.
- The installation-space gate takes an estimated partition as drawn: in a half of a split room with a measured outline, a space that fits with 0.1 ft to spare gets no finding from it, and it does not ask for the partition's position. For this and the sprinkler case, the smallest rule found would add a `report` and a value to measure, not a `fail`.

**4. Evidence text rules.** They pass some citations that name no real document or measurement, such as a pending datasheet (S-007). No gate or command in the pack runs them.

Every option leaves some limits documented only: the 0.01 ft tolerance, floor between a room's places and its door (a rack can cut part of a room off unseen; a large new rule), the area beside a door, and list ordering.

A fix or refusal departs from "move the code unchanged" (D-001). At the pin, camdi-lab's files could be refused or give different results; this has not been checked against camdi-lab's data. Every fix is a critical change with an approval and a safety second review. Change counts below are estimates. A or B adds those changes to phase `v0`, which only you can do, or ask a seat to do from your answer.

**Options**

- **A.** Close groups 1 and 2 before the tag (about 2 changes): refuse the broken input, and refuse or report the partition cases, which may also refuse a partial wall you intend. Groups 3 and 4 are documented in the README and left for a later phase, so v0.1.0 still passes the group 3 layouts, those resting on an estimated height or partition included. *(recommended)*
- **B.** Close groups 1, 2 and 3 before the tag (about 5 changes or more). The tag and camdi-lab's pin wait longer, and camdi-lab's results are more likely to change. Rules that need a new figure, such as a minimum exit width, come back to you on another card. Group 4 is left until a gate uses those rules.
- **C.** Tag v0.1.0 once PR #11 merges, with every gap documented and none closed. No extra changes, and camdi-lab's results stay as they are. Any project that pins the pack can get a clean result, a wrong measure list or a crash from the cases above.

**Answer (Michael, 2027-01-01):** A. Close groups 1 and 2 before the tag; groups 3 and 4 are documented in the README and left for a later phase. Written back in `.jig/phases.toml`, phase `v0`, as two changes after `pack-facility`: `facility-refuse-broken-input` (group 1), then `facility-partition-passes` (group 2, and the README's list of what v0.1.0 does not catch). v0.1.0 is not tagged until both have merged.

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
