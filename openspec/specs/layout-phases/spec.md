# layout-phases Specification

## Purpose
Reads a proposed layout's moves, construction items and authority figures with the product's values passed in, and forms the facility's state after each phase from them and the register.

## Requirements

### Requirement: The facility's values are required arguments of the layout reader
The layout reader SHALL take the phases, the undecided items, the gates' figures, the panel rules, the clear-zone classification and the authority from its caller. It MUST have no default for any of them and MUST hold no site's data.

#### Scenario: An argument is left out
- **WHEN** a caller omits any one of them
- **THEN** the call fails and no layout is returned

### Requirement: Phases and undecided items that would switch a check off are refused
The layout reader SHALL refuse, before reading any file, phases that are not a non-empty list or tuple of integers starting at 0 and rising by 1, and undecided items that are not a mapping from integer item numbers to non-blank questions.

#### Scenario: Phases with a gap
- **WHEN** the phases are empty, start above 0, skip a number or hold a boolean
- **THEN** the read fails

#### Scenario: An undecided item with no question
- **WHEN** an item number is not an integer or its question is blank
- **THEN** the read fails

### Requirement: Gate figures that would switch a check off are refused
The layout reader SHALL refuse, before reading any file: a scale uncertainty that is not a finite number above 0 and below 1; a headroom or sprinkler clearance that is not a finite number above 0; lane doors or passage walls that are not two different non-blank texts; and a blank passage or lane room.

#### Scenario: A figure that compares false
- **WHEN** the scale uncertainty, headroom or sprinkler clearance is `nan`, infinite, zero, negative or a boolean
- **THEN** the read fails

### Requirement: Panel rules and authority are held as the register holds them
The layout reader and the authority-figure reader SHALL refuse the panel rules and the authority that the register reader would refuse.

#### Scenario: A blank authority
- **WHEN** the authority's name is blank
- **THEN** the read fails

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

### Requirement: Ambiguous names are refused
The layout reader SHALL refuse, naming the file, row and column, a move of a number that the register gives to more than one item, and a partition that would make a room id the register already has. It SHALL refuse, naming `rooms.csv` and the room, a room id the register gives to more than one room, and a room whose id is `outside` or `exterior`, which openings give the corridor and the exterior. It SHALL refuse, naming `openings.csv` and the opening, an opening whose id is `corridor`.

#### Scenario: A move of a shared number
- **WHEN** a move, into a room or out, names a number that two items of the register share
- **THEN** the read fails at that cell

#### Scenario: A half that is already a room
- **WHEN** a partition's north or south half would have the id of a room of the register
- **THEN** the read fails at that cell

#### Scenario: A room id given twice
- **WHEN** two rooms of the register share an id
- **THEN** the read fails, naming the room

#### Scenario: A room with a reserved id
- **WHEN** a room of the register is named `outside` or `exterior`
- **THEN** the read fails, naming the room

#### Scenario: An opening with the corridor's id
- **WHEN** an opening of the register has the id `corridor`
- **THEN** the read fails, naming the opening

### Requirement: A phase state is the register with that phase's changes applied
The state after a phase SHALL be the register with every move and construction item of the first phase up to that one applied, an interim item only up to its last phase. Forming it MUST NOT change the register or the layout it was formed from.

#### Scenario: An item that leaves
- **WHEN** a move takes an item out in a phase
- **THEN** the item is absent from that phase's state and every later one

#### Scenario: A measurement in the register
- **WHEN** an item's size in the register changes
- **THEN** every phase state shows the new size

### Requirement: A partition makes two rooms
From its phase on, a partitioned room SHALL be a north and a south room, cut at the partition's centre line. Each item, fixed item of the register and opening still under the room's unsplit name SHALL go to the half that holds its centre; a built item names its half; a move that names a half keeps it. What reaches into the wall SHALL be listed as a conflict with the partition; for an opening, the wall counts as running on along its centre line to the room's walls.

#### Scenario: An item across the wall
- **WHEN** the footprint of an item under the unsplit name reaches into the partition
- **THEN** it is placed in the half holding its centre and listed as a conflict

#### Scenario: A door beyond the end of the wall
- **WHEN** the partition ends 0.005 ft, or several feet, short of the side wall that has a door its centre line crosses
- **THEN** the room is split across its full width and the door is listed as a conflict, as with a wall that reaches the side wall

#### Scenario: A door that ends on the line
- **WHEN** a door in that side wall ends on the centre line, and the partition stops short of it
- **THEN** the door is listed as a conflict

#### Scenario: A door clear of the wall
- **WHEN** a door in that side wall lies wholly north or south of the wall's thickness
- **THEN** it is not listed

#### Scenario: A half in separate pieces
- **WHEN** the room's outline would leave a half in separate pieces
- **THEN** the layout is refused when read, and no state is formed with that half

#### Scenario: A built item under the unsplit name
- **WHEN** a built item placed from the partition's phase on names the room by its unsplit name, and that phase is formed
- **THEN** forming the state fails, naming the item and the room

#### Scenario: A built item in a room partitioned later
- **WHEN** a built item is placed in a room in a phase before that room's partition and still stands in the partition's phase, and that phase is formed
- **THEN** forming the state fails, naming the item and the room

### Requirement: Inputs that leave a way out unchecked are refused
The layout reader SHALL refuse, before reading any layout file, gate figures whose passage room is also the lane room, and a register with an opening that has the same room on both its sides.

#### Scenario: One room for both legs
- **WHEN** the passage room and the lane room are the same
- **THEN** the read fails

#### Scenario: A door from a room to itself
- **WHEN** an opening names one room on both sides
- **THEN** the read fails and names the opening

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
- **THEN** overshooting does not refuse it

### Requirement: An egress lane width is the authority's
A filled `egress_lane_width` SHALL be refused unless its source meets the rule a panel working width's does.

#### Scenario: A width with no attribution
- **WHEN** the row has a value and the source `TBD`
- **THEN** the layout read fails at the source cell

### Requirement: A partition leaves each side in one piece
The layout reader SHALL refuse, naming the file, row and column, a partition whose centre line runs through its room's floor in more than one piece, or beyond either face of which, half the thickness off that line, the floor is in more than one piece. The message SHALL say that a partial wall meant this way is refused too.

#### Scenario: Across one arm of a U
- **WHEN** the centre line runs through both arms of a U-shaped room, and the partition spans one arm or both
- **THEN** the read fails at that row

#### Scenario: A notch that ends inside the wall
- **WHEN** a notch from the north wall ends between the centre line and the wall's north face
- **THEN** the read fails at that row

#### Scenario: Walls that cross
- **WHEN** two walls of an outline that crosses itself cross between the heights of its vertices, and the floor beyond a face of the wall is two pieces that meet only there
- **THEN** the read fails at that row

#### Scenario: An L-shaped room cut once
- **WHEN** the line crosses an L-shaped room in one piece and the floor beyond each face is in one piece
- **THEN** the partition reads as today

#### Scenario: A convex room
- **WHEN** the room is convex
- **THEN** no partition in it is refused by this rule
