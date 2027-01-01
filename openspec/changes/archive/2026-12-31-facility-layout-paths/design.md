## Context

Card D-001 A: camdi-lab takes its own values and names out of the code first, then the pack copies the definitions. Those seam changes have merged. Sources are camdi-lab at `cc6bdb1`: `model/layout.py` and `model/check_layout.py`. Their loader, `model/lab.py`, holds guards that do not move. The register, zone geometry and fit check are already in the pack. This repository is public, and camdi-lab's tests and fixtures are built from its real register.

## Goals / Non-Goals

**Goals:** the layout reader, phase states and three gates in the pack, behaving as in camdi-lab for every input camdi-lab can give them, apart from the refusals of D6; no fact of any site in the repository; no default for any value a check depends on.

**Non-Goals:** new or stricter rules on layout data, other than D6; renaming files, columns or definitions; the egress, exit, doorway, sprinkler, clearance and station-list gates, the per-phase results and the measure list (later pieces); any change in camdi-lab.

## Decisions

### D1. What moves

Module and definition names are kept, so that later pieces and `pin-facility` change imports only.

| Pack module | Moves | Stays in camdi-lab, or a later piece |
|---|---|---|
| `layout.py` | everything else: the constants, `LayoutError`, `Move`, `Construction`, `GateRules`, `Layout`, `Conflict`, `State`, `_Row`, `_rows`, `halves`, `read_layout`, `read_ehs_figures`, `area`, `_clip`, `_reaches_wall`, `_span`, `state` | `PHASES`, `read`, `read_ehs`, the imports of lab data |
| `check_layout.py` | `FLOOR_STANDING_FT`, `Finding`, `placed`, `_fixed_name`, `_names`, `placement`, `_wall`, `conflicts`; the corridor, exterior and verdict constants, `Step`, `DoorPath`, `graph`, `_routes`, `Gap`, `_gaps`, `_bottleneck`, `_steps`, `_from_room`, `_ft`, `_gap_name`, `door_paths`; `STATION_WORDS`, `_serves` | every other definition, the path insert and the lab imports |

The moved definitions of `check_layout.py` name no other definition of that file that stays (checked by a syntax-tree walk at `cc6bdb1`). `_names`, `_ft` and `area` are called by no moved definition; camdi-lab's report writer and its tests call them, so they move with their modules.

Allowed differences from the source, and no others:
- imports become relative imports within `facility_pack`, and only those the moved definitions use;
- comments and docstrings that name camdi-lab's files, specs, reports or entry functions, or describe the lab itself, are reworded;
- the guards of D2;
- the refusals of D6.

Every message string is kept as it is.

### D2. The reader refuses arguments that switch a check off

camdi-lab's loader refuses a bad phase list and bad gate figures before the reader sees them. It stays there. `read_layout` therefore raises a plain `ValueError`, before reading any file, unless:

| Argument | Accepted | Without the guard |
|---|---|---|
| `phases` | a non-empty list or tuple of `int` (no booleans) equal to 0, 1, 2, … | the last phase decides when an obstructed station fails; a list that does not start at 0 gives a first phase no state before it |
| `undecided` | a dict whose keys are `int` (no booleans) and whose values are non-blank texts | a mistyped key silently waits on nothing, and a value that is not a question turns a failure into a wait |
| `rules.scale` | a finite number above 0 and below 1 | with `nan`, no margin is ever tight, so a result to report reads as a pass |
| `rules.headroom_ft`, `rules.sprinkler_clear_ft` | finite numbers above 0 | with `nan` or 0, the later gates that use them would find nothing in the way |
| `rules.lane_doors`, `rules.passage_walls` | a list or tuple of two different non-blank texts | the later lane gate would have no route |
| `rules.passage_room`, `rules.lane_room` | non-blank texts | the same |
| `panel`, `authority` | the reader's own guards (`_check_panel`, `_check_authority`) | as in `facility-register` |

A number is an `int` or `float`, not a boolean. `read_ehs_figures` can be called alone, so it calls the authority's guard too. `needs_zone`'s answer is already checked where a zone is read.

Two things the guards cannot check are stated in the reader's docstring, and are owed to the README (Risks):
- a built item reaches `needs_zone` with the kind `fixed`, so the classification must know a panel by its label. One that reads only the kind accepts a built panel with no zone;
- `reg` must be read from the same folder, with the same authority. The conflict gate takes the panel's working width from `reg`, so a register read before that figure was entered does not use it.

`GateRules` enters the pack in this piece and has one entry, so all its fields are guarded now (the table above), though this piece's gates read only `scale`. The figures the lab passes meet every guard. Whether a named room or door exists is not checked here. camdi-lab's loader also checks the lane and passage rooms against its room list; that check stays in camdi-lab and is not one of the pack's guards. Whether a door exists is left to the later gate that looks it up.

The guards sit at the reader. A caller that builds a `Layout` by hand bypasses them, as camdi-lab's own tests do.

### D3. Gaps that exist today are carried over

A move must not change results (D6 is the exception). These were found while proposing; camdi-lab's code does the same today. They are for a later change and not closed here:
- the scale uncertainty is tested only at a route's narrowest opening, so a slightly wider estimated opening the item barely clears still reads `pass`;
- construction ids may repeat, and a built item with a panel's id is left out of that panel's zone check;
- a second move of one item in one phase is accepted, and the last row wins;
- two partitions in one room are accepted, and forming the state then fails with no file or row; a partition outside its room is accepted;
- a built item in a room partitioned in a later phase stops the state, under either name;
- the reader does not compare `reg`'s panel width with the one it reads (D2);
- a body inside a station's clear zone, but not overlapping the station, is classed by the other causes in the last phase;
- an existing fixed item inside another item's clear zone is not reported: the gate checks equipment, built fixed items and partitions against zones.

Found in the apply, each reproduced on made-up rooms:
- a clear zone is not tested against the room's outline, so a panel whose working space lies past a wall reads clean;
- a construction or moves row with more cells than the header is accepted. An unquoted comma in `por_ref` of a construction row moves the next text into `until_phase`, and a digit there takes the built item out of later phases;
- cells that a row's kind or action does not use are ignored. A built item mistyped as a utility, or a move mistyped as `out`, leaves the gates with nothing to check;
- a repeated equipment number, which the register reader accepts, is refused only where a move names it (D6);
- a move number in digit characters that `isdigit` accepts and `int` refuses (a superscript), and a file that is not UTF-8, stop the read with an error that names no row; other decimal digit characters are read as their value.

Found while checking the review fix, each reproduced on made-up rooms:
- where no move names a shared equipment number, a partition conflict on it takes its overlap in ft from the first such item;

Found by the safety second review, both reproduced on made-up rooms. Both are false passes, **to be settled before v0.1.0** (`SIDE_QUESTS.md`); the specs state each limit:
- the room is split across its full width, but an opening is listed as cut only where it lies within the partition's two ends: a partition that stops just short of a side wall reports no conflict with a door there that its line crosses, and a move through that door can pass;
- a partition across a room that is not convex can leave separate pieces under one half's id: a move from one piece to another gets no door path, and a move out of one piece can be routed through another piece's door.

Also from that review:
- a construction id written like an item's (`#2`) waits on that item's open question, which turns a `fail` into a `wait`;
- a body that only touches a wall's face or a partial wall's end can be listed as `fail` at 0.0 ft (a false fail).

One more is left to the caller: the layout keeps the phases, undecided items and figures it was given, not copies, so a caller that changes one after the read is past the guards of D2.

### D4. The constants that stay in the code

The action and kind words, the station words, the 0.1 ft floor-standing limit, `TOL` and the verdict texts are the model's own, as camdi-lab's seam designs settled. None is a site's number.

### D5. Tests and proof

- New tests on made-up rooms, in new files, with a helper that writes the layout's files beside the made-up register of `tests/rooms.py` and has its own classification that reads the label. No camdi-lab test or fixture is copied. `tests/rooms.py` is not edited.
- The `generated` job already runs every test.
- Parity with camdi-lab is shown by a local run, not in CI: a syntax-tree comparison of each moved definition (docstrings apart) shows only the differences of D1; and camdi-lab's register, layout files and invalid layout files give the same phase states, findings, door paths and messages through the pack. The PR body reports pass or fail and counts only.
- A local scan of the new files for camdi-lab's ids, names and figures. The list of words is not committed.

### D6. Refusals of ambiguous names, added in review

The review of PR 8, and the checks of its fixes, found inputs on which the gates passed a move they should have judged or passed it too cleanly, against `layout-gates`. All are ambiguous names, so the reader refuses them with a `LayoutError`, which camdi-lab's code does not. A refused row is named with its file, row and column; a room or opening of the register carries no row, so it is named with its file and id:

| Input | Refused when | Without the refusal |
|---|---|---|
| a move, into a room or out | the register gives its number to more than one item | the state moves the first item and the door path measures the last, so a smaller item's size passes a larger one's move |
| a partition | a half's id (`<room> N` or `<room> S`) is a room of the register | two rooms share an id, and a move between them has no door path |
| a room of the register | `rooms.csv` gives its id more than once | the same; two partitions in that room would also form each half twice |
| a room of the register | its id is `outside` or `exterior`, which `openings.csv` gives the corridor and the exterior | the room and that place are one node of the door paths, so a move can get a route no opening makes |
| an opening of the register | its id is `corridor`, which the door paths give the corridor's width | the corridor's width replaces the opening's among those that decide a result, so a tight estimated door can read `pass` |

None of them picks a value or a rule for a site: an input is refused, never read another way. The register reader still accepts a repeated number, a repeated room row and the reserved ids (`facility-register` is not changed here). The room and opening checks run after the guards of D2 and before any layout file is read. All hold for the `reg` the layout is read against (D2).

## Left for pin-facility

- one of camdi-lab's clearance tests appends a machine's row to its copied register once per call and calls twice on one folder, so the second read holds that number twice and moves it. D6 refuses it; the test needs a fresh folder or one append.
- camdi-lab's modules must import the pack's classes, not define their own, or two `LayoutError` and `Finding` classes would pass each other's handlers.
- camdi-lab's `read` and `read_ehs` entries call the pack's reader with the lab's values.

## Risks / Trade-offs

- A copied comment keeps a site fact → the local scan, and both reviews read the whole diff.
- A guard refuses something camdi-lab passes today → the parity run reads camdi-lab's files with its own values through the guards.
- `README.md` is held by another open change (#7), which had not merged at close → the PR says so, and the section is taken with the next piece, with the label-reading classification in the existing example. Until then the README does not name the layout modules.
