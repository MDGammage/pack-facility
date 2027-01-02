## ADDED Requirements

### Requirement: A filled cell the row does not use is refused
The layout reader SHALL refuse, naming the file, row and column, a non-blank cell: `x_ft`, `y_ft`, `w_ft`, `d_ft`, `h_ft` or `z_ft` on a partition; `x1`, `y1`, `x2`, `y2` or `thickness_ft` on a built item; any of those, or a position basis or source, on a utility; and `to_room`, `x_ft`, `y_ft`, `rot_deg`, or a position basis or source, on an `out` move.

#### Scenario: A built item typed as a utility
- **WHEN** a built item's row has the kind `utility`
- **THEN** the read fails at its first filled box cell

#### Scenario: A move typed as out
- **WHEN** a move's row has the action `out` and keeps its destination
- **THEN** the read fails at that cell

### Requirement: Colliding rows of a layout are refused
The layout reader SHALL refuse, naming the file, row and column: a second `move` of one item in one phase; a second construction row with the same id, whatever its phases; a built item or partition with the id of a fixed item of the register; a built item's id that begins with `#`; and a second partition of one room.

#### Scenario: Two moves in one phase
- **WHEN** `moves.csv` moves item 1 twice in Phase 1
- **THEN** the read fails at the second row

#### Scenario: A construction row with a fixed item's id
- **WHEN** a built item or partition has the id of a panel or another item of `fixed.csv`
- **THEN** the read fails at that cell

#### Scenario: A second partition
- **WHEN** two partition rows name one room
- **THEN** the read fails at the second row

### Requirement: A partition stands in its room
The layout reader SHALL refuse, naming the file, row and column, a partition whose centre line has no piece longer than 0.01 ft that is inside its room's outline and more than 0.01 ft from every wall.

#### Scenario: A wall beyond the room
- **WHEN** a partition lies wholly outside its room, or along its north or south wall
- **THEN** the read fails at that row

#### Scenario: A wall that overshoots
- **WHEN** a partition crosses the room and ends beyond a side wall
- **THEN** it reads as today

### Requirement: An egress lane width is the authority's
A filled `egress_lane_width` SHALL be refused unless its source meets the rule a panel working width's does.

#### Scenario: A width with no attribution
- **WHEN** the row has a value and the source `TBD`
- **THEN** the layout read fails at the source cell

## MODIFIED Requirements

### Requirement: Layout rows are checked
The reader SHALL refuse a malformed row of the moves, construction or authority-figure files, naming the file, row and column (a missing figure names the file and the figure): a number that is not finite, a size below 0.05 ft, a height above the floor below 0, a phase outside those given, a move of an unknown item or to an unknown room, a partition that is not east-west or has a last phase, and a figure that is missing or given twice.

#### Scenario: A move number in other digit characters
- **WHEN** a move's number is written with a superscript digit
- **THEN** the read fails at that cell with the layout's own error

#### Scenario: A built item with no size
- **WHEN** a built item's width, depth or height, or a partition's thickness, is zero, negative or not finite
- **THEN** the read fails at that cell

#### Scenario: A built panel with no clear zone
- **WHEN** a built item the classification accepts has a blank clear side
- **THEN** the read fails

#### Scenario: How a built item is classified
- **WHEN** a built item is classified
- **THEN** the classification is given the kind `fixed` and the item's label
