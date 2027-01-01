## Context

Card D-001 A: camdi-lab takes its own values and names out of the code first, then the pack copies the definitions. Those seam changes have merged. Sources are camdi-lab at `cc6bdb1`: `model/register.py`, `model/zones.py`, `model/check_fit.py`. Line numbers below are at that commit. This repository is public, and camdi-lab's tests and fixtures are built from its real register.

## Goals / Non-Goals

**Goals:** the three modules in the pack, behaving as in camdi-lab for every input camdi-lab can give them; no fact of any site in the repository; no default for any value a check depends on.

**Non-Goals:** new or stricter rules on register data; renaming files, columns or definitions; the layout gates, evidence rules and measure list (later pieces); any change in camdi-lab.

## Decisions

### D1. What moves

Module and definition names are kept, so that later pieces and `pin-facility` change imports only.

| Pack module | Moves | Stays in camdi-lab |
|---|---|---|
| `register.py` | the constants; `RegisterError`, `Dim`, `Room`, `Opening`, `Equipment`, `Fixed`, `Register`, `_Row`; `_is_date`, `_from_authority`, `_rows`, `_outline`, `_install`, `read_corridor`, `read_panel_width`, `read_register` | the import from `model.lab`, `is_panel`, `read` |
| `zones.py` | all of it | nothing |
| `check_fit.py` | `TOL`, `_EDGE`, `STATION_WORDS`, `footprint`, `_dist_to_poly`, `_corner_excess`, `_wall_crosses`, `inside`, `outside_by`, `overlap`, `check`, `zone_boxes` | `ROOT`, the path insert, `main` |

The underscore names move too: camdi-lab's modules that are not moving, and later pieces, use `_Row`, `_rows`, `_from_authority` and `zones._inside`.

`is_panel` stays although it names no site: it is the product's statement of which fixed items need a clear zone, which the phase scope says is passed in.

Allowed differences from the source, and no others:
- imports become relative imports within `facility_pack`;
- comments and docstrings that name camdi-lab's files, specs, reports or entry function are reworded;
- one comment in `check_fit.py` that illustrates float roundoff with coordinates taken from camdi-lab's rooms uses made-up ones;
- the guards of D3.

Every message string is kept as it is, including the fixed example date in the reader's message about a source that begins with a number. The column `por_ref` and the file name `ehs.csv` are the register's format and stay.

### D2. Rooms are passed in, as the seam left them

The phase scope says both "the rooms read from the register" and "move the code as camdi-lab's seam changes leave it". The seam has `read_register` take `rooms`, the ids a register may name. The pack holds no room list: every `Room` comes from a `rooms.csv` row, and the caller says which ids are allowed.

Alternative not taken: accept any id `rooms.csv` declares. It would drop the refusal of an unknown room, so a mistyped id would become a new room, and it would change a message camdi-lab records today.

### D3. The reader refuses arguments that switch a check off

camdi-lab's data loader refuses a bad panel limit, room list or authority name before the reader sees it, and its entry function fixes the classification. Both stay there. Without them: a panel depth of `nan`, zero or below lets every panel pass the minimum; `rooms` given as one string makes the room test a substring test that accepts a blank room; a blank authority name is recorded as a figure's basis; a classification that forgets to return lets a panel with no clear zone through.

`read_register` therefore raises `ValueError`, before reading any file, unless:
- `panel.depth_ft` and `panel.width_ft` are finite numbers above 0, and not booleans;
- `rooms` is a non-empty list or tuple of non-blank strings;
- `authority.name` is a non-blank string.

`_Row.zone` raises `ValueError` when `needs_zone` returns anything but `True` or `False`. camdi-lab's values pass all four, so nothing changes for it. This follows camdi-lab's evidence seam, where the object the pack copies refuses what would turn a check off. `head_rule`, the example texts and `panel.section` only appear in messages and are not checked. `read_panel_width`, which takes the authority by itself, calls its guard too. Later pieces that take `panel` or `authority` by another entry call the same guards.

### D4. Gaps that exist today are carried over

The reading of the source found register data that the reader or the fit check accepts and arguably should not. camdi-lab behaves the same way today. Closing one is a new rule that changes results, which a move must not do. Each is recorded with `jig suggest` for a later change.

### D5. The constants that stay in the code

`MIN_SIZE`, `TOL`, the 0.1 ft floor-standing limit, the station words, `"crane"`, the opening kinds, the figure ids and the placeholder words are the reader's and the check's own, as camdi-lab's seam designs settled. None is a site's number. The panel limits and the authority are passed in, with no default.

### D6. Tests and proof

- New tests on made-up rooms. No camdi-lab test or fixture is copied.
- `python3 -m unittest discover -s tests -t .` runs in the `generated` job, with no SolidCraft installed.
- Parity with camdi-lab is shown by a local run, not in CI, since CI here does not read camdi-lab: a syntax-tree comparison of each moved definition (docstrings apart) shows only the differences of D1, and camdi-lab's register and invalid fixtures give the same findings and messages through the pack. The PR body reports pass or fail and counts only.
- A local scan of the new files for camdi-lab's ids, names and figures. The list of words is not committed. The allowed hits are the fixed example date of the reader's message (D1) and the source repository's name, camdi-lab, which `main` already carries.

## Left for pin-facility

- camdi-lab's modules must import the pack's classes, not define their own: two `RegisterError` classes would slip past its handlers.
- Two of its entry points catch no register error, and its recorded output holds the class path `model.register.RegisterError`. From the pack the traceback names `facility_pack.register.RegisterError`. The message after it is unchanged; `pin-facility` decides how its record treats the path.
- Its tests that read the moved modules' source need rewriting.

## Risks / Trade-offs

- A copied comment keeps a site fact → the local scan, and both reviews read the whole diff.
- The copy drifts from camdi-lab before the pin → the comparison of D6 is run again by `pin-facility` against the tag.
