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
- **THEN** the read fails; the error need not name the file or row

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
From its phase on, a partitioned room SHALL be a north and a south room, cut at the partition's centre line. Each item, fixed item of the register and opening still under the room's unsplit name SHALL go to the half that holds its centre; a built item names its half; a move that names a half keeps it. Anything that reaches into the wall SHALL also be listed as a conflict with the partition.

#### Scenario: An item across the wall
- **WHEN** the footprint of an item under the unsplit name reaches into the partition
- **THEN** it is placed in the half holding its centre and listed as a conflict

#### Scenario: A door beyond the end of the wall
- **WHEN** the split line crosses an opening beyond an end of the partition
- **THEN** the room is still split across its full width and that opening is not listed as a conflict: the wall is only the body between the partition's ends

#### Scenario: A half in separate pieces
- **WHEN** the room's outline leaves a half in separate pieces
- **THEN** the pieces are one room under one id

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
