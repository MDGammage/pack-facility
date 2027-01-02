## MODIFIED Requirements

### Requirement: The values of the site that decide a result are collected
The pack SHALL give, by id and dimension, the estimated or unmeasured values that the phase reports list behind a result (keyed as the next requirement says), and a blank head height behind a sprinkler result, with those results. For fit-check results, marked as today's, it gives estimated footprints, positions, outlines and clear zone depths, found by id as "Today's values come from ids that name one row" says.

#### Scenario: An item past an estimated wall
- **WHEN** the fit check's outside test (`outside_by` above 0) finds the bounding rectangle of an item of equipment whose id is `#<number>`, at the estimated position the register gives it, outside the estimated outline of its room (a fixed item is not judged here, and a move's position is not today's)
- **THEN** its position and the room's outline are collected, each with a placement result marked as today's

#### Scenario: Blank heads
- **WHEN** a sprinkler result rests on a room whose head height is blank
- **THEN** that room's head height is collected as unmeasured

### Requirement: Values are ranked by what they decide
The ranking SHALL put first the value with more results, a result being one check, item or pair, and phase; then the gravest; then an estimate before an unmeasured value; then the name, where one character then decimal digits sorts first, by the digits (item numbers so run in order; a name with a digit that is not decimal there sorts as other text does). A value that decides nothing comes last.

#### Scenario: One check over two phases
- **WHEN** one value decides one check of one item or pair in two phases and another decides one check of one item or pair in one phase
- **THEN** the first ranks above the second

## ADDED Requirements

### Requirement: Today's values come from ids that name one row
For results marked as today's, the pack SHALL take an id's values from the equipment row `#<number>` or the fixed row of that id. A register in which an id names two of them is refused by the fit check, and so no value is collected from it.

#### Scenario: A repeated id
- **WHEN** a register passed to the collection has two rooms or two fixed items of one id, two items of equipment of one number, or a fixed id beginning with `#`
- **THEN** it raises the register's error and gives no values

## REMOVED Requirements

### Requirement: Today's values are looked up by id
**Reason**: It described what was lost or swapped when an id repeated or a fixed id began with `#`; such a register is now refused.
**Migration**: Give each item and fixed item its own id, with no `#` on a fixed id.
