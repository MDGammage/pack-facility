# clearance-gates Specification

## Purpose
Checks a phase state for equipment and built fixed items too close under the sprinkler heads and for installation spaces that do not fit their rooms, and lists the shower and eyewash stations, the machines near them and the rooms without one. The results are data for the product to word. A clean result is not proof that a layout is safe.

## Requirements

### Requirement: Bodies too close under the sprinkler heads are reported
The sprinkler gate SHALL report each item of equipment and built fixed item whose top is less than the given clearance below its room's sprinkler heads, by more than 0.01 ft as computed: `wait` when undecided, otherwise `fail` when the layout placed it, otherwise `report`. A room with no head height has its heads at its ceiling. A fixed item of the register is not checked; but while a construction item of its id stands, it is checked and classed as placed.

#### Scenario: A placed item under the heads
- **WHEN** an item the layout places, not undecided, has its top more than 0.01 ft inside the clearance
- **THEN** the finding is `fail`, with the shortfall and the heights that decide it

#### Scenario: No head height
- **WHEN** a room's head height is blank and a body there is too close under its ceiling
- **THEN** the clearance is measured from its ceiling height, and the finding's facts say no head height was used

#### Scenario: An existing fixed item
- **WHEN** a fixed item of the register, sharing its id with no construction item, reaches the ceiling
- **THEN** the sprinkler gate does not report it

#### Scenario: An estimated height that just clears
- **WHEN** a body's top is no more than 0.01 ft inside the clearance as computed, and its height or the height of the heads is `estimated`
- **THEN** the gate reports nothing: it makes no allowance for an estimate's uncertainty

### Requirement: An installation space that does not fit its room is reported
For each item with an installation space, the gate SHALL test whether that rectangle, axis-aligned either way round, lies inside the outline of the item's room at a place the search tries, by the fit check's inside test and its tolerance. One that does not is `wait` when the item is undecided, otherwise `fail` when the layout placed it, otherwise `report`. Nothing standing in the room is considered.

#### Scenario: Too large for the room
- **WHEN** an installation space fits the room neither way round and the layout placed the item, which is not undecided
- **THEN** the finding is `fail`, with the space and the room's overall size

#### Scenario: Between two plain walls
- **WHEN** wherever in the outline and whichever way round a space is put it must lie between two opposite walls, it is longer than the distance between them by more than 0.01 ft but less than 0.02 ft, the outline has no diagonal wall, and no other vertex of the outline lies within 0.01 ft of either wall's coordinate
- **THEN** it does not fit: the tolerance is given to one wall, not split between the two

#### Scenario: A stepped outline
- **WHEN** the outline has a diagonal wall, or another vertex lies within 0.01 ft of a wall's coordinate
- **THEN** the search may split the excess between the two walls, and such a space can pass

#### Scenario: The places tried
- **WHEN** a space is tested
- **THEN** its sides are put on vertex coordinates and, where the outline has a diagonal wall, its corners also on diagonal walls, so a space that fits only by using the tolerance at several walls at once can be reported as not fitting

#### Scenario: A half of a split room
- **WHEN** the item's room is a half of a split room
- **THEN** the outline tried runs to the partition's centre line, so a space that reaches up to half the partition's thickness into it can pass

#### Scenario: A space full of other things
- **WHEN** the space fits an outline that is not `estimated` and another body fills the room
- **THEN** the gate reports nothing for it

### Requirement: A space that only fits a drawn outline is reported
When a space fits an outline whose basis is `estimated` and not that outline shrunk about the centre of its bounding box by the given scale uncertainty, the gate SHALL give a `report`, whoever placed the item.

#### Scenario: A tight fit on an estimated outline
- **WHEN** a space fits an estimated outline and does not fit that outline shrunk by the scale uncertainty
- **THEN** the finding is `report`

#### Scenario: A half whose partition is estimated
- **WHEN** a space fits a half of a split room, the parent room's outline is not `estimated` and the partition's position is
- **THEN** the gate reports nothing, even if the space fits only by where the partition is drawn: this test reads the outline's basis and never the partition's

### Requirement: Machines with no installation space are listed, not judged
The pack SHALL list the numbers of the equipment with no installation space. The gate MUST NOT pass or fail them.

#### Scenario: A blank space
- **WHEN** an item has no installation space in the register
- **THEN** its number is listed and no clearance finding names it

### Requirement: Stations and their neighbours are listed
A fixed item whose kind or label holds `shower` or `eyewash`, in any letter case, SHALL be listed as a station with equipment of its own room, up to three unless the caller asks for another number, nearest first by plan distance between bounding rectangles, in inches rounded to 3 decimals, then by `#<number> <name>` compared as text. This order also decides which are listed. Each is given with its rounded distance. The list sets no figure and does not gate.

#### Scenario: A round machine
- **WHEN** a machine near a station is round
- **THEN** its distance is taken from the rectangle of its width and depth, so it can be understated and the order can differ from the true one

#### Scenario: A rounded tie for the last place
- **WHEN** one item is asked for, and `#2 y` is 13.20012 in. and `#10 x` 13.20024 in. from the station
- **THEN** `#10 x` is listed, at 13.2

#### Scenario: Another spelling
- **WHEN** a fixed item's kind is `eye wash`, with a space, and its label names neither word
- **THEN** it is not listed as a station

### Requirement: Rooms without a station of their own are listed
For each room with no shower or no eyewash recorded in it, the pack SHALL list what it lacks and, for each lack that a route through openings, not the exterior, reaches, the station ranked first: a route without the corridor, then fewest openings, then least straight-line length from its first opening through each to the station, in feet rounded to 3 decimals, then step ids, then station id, both compared as text. The list sets no figure and does not gate.

#### Scenario: Two stations at the same rounded length
- **WHEN** eyewashes `E2` and `E10` of one room are reached by the same route at lengths that round to the same value, and no other station or route ranks before them
- **THEN** `E10` is chosen

#### Scenario: No station anywhere
- **WHEN** the phase state holds no shower and no eyewash, neither one of the register nor one built and then standing
- **THEN** every room is listed as lacking both, with none serving it
