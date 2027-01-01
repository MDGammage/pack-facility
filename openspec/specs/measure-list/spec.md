# measure-list Specification

## Purpose
Collects estimated or unmeasured values of a site behind the results of the phase reports and of today's fit check, ranks them, gives a rectangle's distances from walls, and selects what to measure first from the values a product asks for. It does not collect every value a result turns on.

## Requirements

### Requirement: The values of the site that decide a result are collected
The pack SHALL give, by id and dimension, the estimated or unmeasured values that the phase reports list behind a result (keyed as the next requirement says), and a blank head height behind a sprinkler result, with those results. For fit-check results, marked as today's, it gives estimated footprints, positions, outlines and clear zone depths, found by id as "Today's values are looked up by id" says.

#### Scenario: An item past an estimated wall
- **WHEN** the fit check's outside test (`outside_by` above 0) finds the bounding rectangle of an item of equipment whose id `#<number>` no other equipment or fixed row has, at the estimated position the register gives it, outside the estimated outline of its room (a fixed item is judged only if its id starts with `#`, and a move's position is not today's)
- **THEN** its position and the room's outline are collected, each with a placement result marked as today's

#### Scenario: Blank heads
- **WHEN** a sprinkler result rests on a room whose head height is blank
- **THEN** that room's head height is collected as unmeasured

### Requirement: Today's values are looked up by id
For results marked as today's, the pack SHALL take an id's values from one table: each equipment row as `#<number>`, then each fixed row, a later row replacing an earlier one of the same id. A placement result is made for each of the table's rows whose id starts with `#` and for whose bounding rectangle the fit check's `outside_by` is above 0 against their room's outline. These need not be the fit check's failures where an id repeats or a fixed id starts with `#`.

#### Scenario: A fixed item with an item's number
- **WHEN** the fit check's outside test finds item `#1`, at an estimated position, outside its room's estimated outline, and the only fixed item of id `#1`, one that the doorway gate does not count, stands inside that room
- **THEN** no today's placement result of `#1` is collected, for its position or the outline, though the fit check fails the item

#### Scenario: A fixed item whose id starts with the number sign
- **WHEN** the fit check's outside test finds the only fixed item of id `#cabinet`, a mounted one that the doorway gate does not count, at an estimated position, outside its room's outline
- **THEN** its position is collected with a placement result marked as today's, though the fit check does not fail it

### Requirement: What is not collected, and how a key is formed
A position a move proposes MUST NOT be given, nor a built item's or partition's if its id has no space and is not also registered. A panel's working-space width is never given. A conflict the conflict gate only reports adds no result unless a shower or eyewash overlap. In values from a phase report's list, an id with a space is split at its first space (so such a built id's position is given), and one starting "the " is taken for the corridor width.

#### Scenario: A moved item's place
- **WHEN** an item's estimated position decides a result only after a move places it
- **THEN** its position is not collected for that result

### Requirement: Values are ranked by what they decide
The ranking SHALL put first the value with more results, a result being one check, item or pair, and phase; then the gravest; then an estimate before an unmeasured value; then the name, where one character then decimal digits sorts first, by the digits (item numbers so run in order; a digit that is not decimal there raises `ValueError`). A value that decides nothing comes last.

#### Scenario: One check over two phases
- **WHEN** one value decides one check of one item or pair in two phases and another decides one check of one item or pair in one phase
- **THEN** the first ranks above the second

### Requirement: The first values to measure follow results and the product's priorities
Of the values a product asks for, the pack SHALL select those that decide a result, as keyed when collected, ranked as above, then those its priorities name that decide none, by name as above, ties in the asked order, each with the product's reason if it has one. A priority changes no rank and, for a value not asked for, selects nothing. The priorities have no default; an asked value or a priority key that is not a pair of non-blank strings, or a blank reason, is refused.

#### Scenario: Two products
- **WHEN** two products ask for the same values of one register and name different ones
- **THEN** both select every asked value that, as keyed when collected, decides a result, and each selects, beyond those, only asked values that it named

#### Scenario: A named value that decides nothing
- **WHEN** a product names a value it asks for that decides no result
- **THEN** it is selected with its reason, after every value that decides one

#### Scenario: Names in place of pairs
- **WHEN** an asked value is one string, such as `#1 position`, and not a tuple of two
- **THEN** the selection raises `ValueError`

#### Scenario: A blank reason
- **WHEN** a priority's reason is blank
- **THEN** the selection raises `ValueError`

### Requirement: A place is given from the nearest walls
For a plan rectangle in a room, the pack SHALL give the distance to the nearer of the west and east walls and the nearer of the south and north walls, each square to a north-south or east-west wall segment the rectangle faces. A slanted wall is not measured to.

#### Scenario: A rectangular room
- **WHEN** a rectangle stands 2 ft from the west wall and 5 ft from the east wall of a rectangular room
- **THEN** its distance west is 2 ft and none is given east
