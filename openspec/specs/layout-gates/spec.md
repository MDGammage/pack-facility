# layout-gates Specification

## Purpose
Checks a proposed layout for items past their rooms, conflicts between bodies and clear zones, and a door path for each move between rooms, and returns them as data for the product to word.

## Requirements

### Requirement: A placed item lies inside its room
The placement gate SHALL report each moved item and built fixed item that reaches past its room's outline, including past a notch of a room that is not a rectangle, with its id, name, room and how far it reaches. Partitions and utilities are not checked.

#### Scenario: A moved item across a notch
- **WHEN** a moved item's corners are inside its room but its body crosses a notch
- **THEN** it is reported past the wall

#### Scenario: A built item outside a half
- **WHEN** a built item reaches past the outline of the half of a split room that holds it
- **THEN** it is reported past the wall

#### Scenario: An item nothing moved
- **WHEN** an item the layout does not place reaches past its room
- **THEN** the placement gate does not report it

### Requirement: Conflicts are classed by their cause
The conflict gate SHALL report overlaps in plan and height, encroachments on a clear zone, and partition and opening conflicts.

#### Scenario: Apart in height
- **WHEN** two bodies overlap in plan but not in height
- **THEN** no overlap is reported

### Requirement: Only some bodies are checked for conflicts
A fixed item whose top is no more than 0.1 ft above the floor, and that is not a station, is left out of every overlap. Of the rest, the gate SHALL look for an overlap between two items that stand on the floor or are built by the layout, where at least one is equipment or built, and between an emergency shower or eyewash and every other body that is not flush with the floor. It SHALL check equipment, built fixed items and partitions against clear zones, and not existing fixed items.

#### Scenario: A mounted item at a station
- **WHEN** an existing mounted item that is not a station overlaps an eyewash in plan and height
- **THEN** the overlap is reported

#### Scenario: A flush drain
- **WHEN** a moved item stands on a floor drain that is flush with the floor
- **THEN** no overlap is reported

#### Scenario: Two existing fixed items
- **WHEN** two existing fixed items overlap and neither is a station
- **THEN** no overlap is reported

### Requirement: Each conflict has one class
Each conflict finding SHALL be `undetermined` when only a panel's unconfirmed width reaches it; otherwise `fail` for an overlap with an emergency shower or eyewash in the last phase, whoever placed the bodies; otherwise `wait` when an undecided item takes part; otherwise `fail` when the layout placed one of the bodies; and otherwise `report`.

#### Scenario: A conflict with an undecided item
- **WHEN** a body the layout places overlaps an undecided item
- **THEN** the finding is `wait` and carries the question

#### Scenario: A blocked station at the end
- **WHEN** a body overlaps an eyewash in plan and height in the last phase given
- **THEN** the finding is `fail`, even if the item is undecided

#### Scenario: Only the unconfirmed width
- **WHEN** a body is inside a panel's stated width but outside its confirmed width
- **THEN** the finding is `undetermined`

#### Scenario: A door cut by a wall with an undecided item's key for an id
- **WHEN** a partition whose id is `#2` cuts a door and item 2 is undecided
- **THEN** the finding for the door is `fail`, for an opening and a partition are not items

#### Scenario: An item in a wall while a door has the item's key
- **WHEN** undecided item 2 crosses a partition and a door the wall does not cut has the id `#2`
- **THEN** the conflict is item 2's partition conflict, `wait` with its question, and no opening is reported cut

### Requirement: Every move between rooms has a door path
The door-path gate SHALL give each move between rooms of a phase a route through the openings that does not pass through the exterior, and compare it with the item's narrowest plan dimension and its height. Rooms are told apart by id alone.

#### Scenario: No route
- **WHEN** no openings join the two rooms
- **THEN** the move fails

### Requirement: The route shown is the widest that may admit the item
The route SHALL be the one whose narrowest width is widest: among the routes that admit the item; when none does, among those not ruled out; and when all are ruled out, among all.

#### Scenario: A wider route that is ruled out
- **WHEN** no route admits the item, and a wider route is ruled out by a measured figure while a narrower one is narrow only by an estimate
- **THEN** the narrower route is shown

### Requirement: A misfit is certain only when every route is ruled out
A misfit SHALL be `fail` only when every route is ruled out by measured or specified figures; while any route is not ruled out it SHALL be reported as not fitting at the estimates.

#### Scenario: A misfit resting on an estimate
- **WHEN** no route fits but one is narrower only by an estimated figure
- **THEN** the result is `report` and lists what to measure

#### Scenario: A tight fit on an estimate
- **WHEN** an item fits by less than the scale uncertainty, and the narrowest clear width (an opening's or the corridor's) on any of the equally wide widest routes, or the item's footprint, is estimated
- **THEN** the result is `report`, not `pass`

### Requirement: Door heights are compared with the item
The door-path gate SHALL treat a route with a door lower than the item as not admitting it, and MUST NOT rule that route out on height unless both heights are measured or specified. A blank door height on the route shown, or a barely sufficient one where the door's height or the item's is estimated, SHALL keep a fit from a clean pass.

#### Scenario: A blank door height
- **WHEN** an item fits but a door on the route shown has no height
- **THEN** the result is `report` and that door's height is listed to measure

#### Scenario: A tight height
- **WHEN** an item clears a door by less than the scale uncertainty, and the door's height or the item's is estimated
- **THEN** the result is `report`, not `pass`

#### Scenario: A door measured too low
- **WHEN** a door is lower than the item and both heights are measured or specified
- **THEN** that route is ruled out

#### Scenario: A door too low by an estimate
- **WHEN** a door is lower than the item and either height is estimated
- **THEN** the route is not ruled out on height, and a misfit resting only on that height stays at the estimates

### Requirement: The corridor is named, not assumed
A route through the corridor SHALL show it as a step of its own. While the corridor's width is unmeasured the result MUST rest on it as to be determined, and while it is estimated a route through the corridor MUST NOT be a clean pass.

#### Scenario: An unmeasured corridor
- **WHEN** a move's route uses the corridor and its width is blank
- **THEN** the result is not a clean pass

### Requirement: The gates return findings as data and need no CAD application
The gates SHALL return records and MUST NOT print or write a report. They SHALL import and run with the Python standard library only.

#### Scenario: A machine with no CAD installed
- **WHEN** the layout modules are imported and run
- **THEN** they work and no CAD package is loaded
