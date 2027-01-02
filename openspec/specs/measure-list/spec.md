# measure-list Specification

## Purpose
Collects estimated or unmeasured values of a site behind the results of the phase reports and of today's fit check, ranks them, gives a rectangle's distances from walls, and selects what to measure first from the values a product asks for. It does not collect every value a result turns on.

## Requirements

### Requirement: The values of the site that decide a result are collected
The pack SHALL give, by id and dimension, the estimated or unmeasured values that the phase reports list behind a result (keyed as the next requirement says), and a blank head height behind a sprinkler result, with those results. For fit-check results, marked as today's, it gives estimated footprints, positions, outlines and clear zone depths, found by id as "Today's values come from ids that name one row" says.

#### Scenario: An item past an estimated wall
- **WHEN** the fit check's outside test (`outside_by` above 0) finds the bounding rectangle of an item of equipment whose id is `#<number>`, at the estimated position the register gives it, outside the estimated outline of its room (a fixed item is not judged here, and a move's position is not today's)
- **THEN** its position and the room's outline are collected, each with a placement result marked as today's

#### Scenario: Blank heads
- **WHEN** a sprinkler result rests on a room whose head height is blank
- **THEN** that room's head height is collected as unmeasured

### Requirement: What is not collected, and how a key is formed
A position a move proposes MUST NOT be given, nor a built item's or partition's if its id has no space and is not also registered. A panel's working-space width is never given. A conflict the conflict gate only reports adds no result unless a shower or eyewash overlap. In values from a phase report's list, an id with a space is split at its first space (so such a built id's position is given), and one starting "the " is taken for the corridor width.

#### Scenario: A moved item's place
- **WHEN** an item's estimated position decides a result only after a move places it
- **THEN** its position is not collected for that result

### Requirement: Values are ranked by what they decide
The ranking SHALL put first the value with more results, a result being one check, item or pair, and phase; then the gravest; then an estimate before an unmeasured value; then the name, where one character then decimal digits sorts first, by the digits (item numbers so run in order; a name with a digit that is not decimal there sorts as other text does). A value that decides nothing comes last.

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

### Requirement: Today's values come from ids that name one row
For results marked as today's, the pack SHALL take an id's values from the equipment row `#<number>` or the fixed row of that id. A register in which an id names two of them is refused by the fit check, and so no value is collected from it.

#### Scenario: A repeated id
- **WHEN** a register passed to the collection has two rooms or two fixed items of one id, two items of equipment of one number, or a fixed id beginning with `#`
- **THEN** it raises the register's error and gives no values
