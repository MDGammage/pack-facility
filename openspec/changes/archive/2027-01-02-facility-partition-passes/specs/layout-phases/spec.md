## MODIFIED Requirements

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

### Requirement: A partition stands in its room
The layout reader SHALL refuse, naming the file, row and column, a partition whose centre line has no piece longer than 0.01 ft that is inside its room's outline and more than 0.01 ft from every wall.

#### Scenario: A wall beyond the room
- **WHEN** a partition lies wholly outside its room, or along its north or south wall
- **THEN** the read fails at that row

#### Scenario: A wall that overshoots
- **WHEN** a partition crosses the room and ends beyond a side wall
- **THEN** overshooting does not refuse it

## ADDED Requirements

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
