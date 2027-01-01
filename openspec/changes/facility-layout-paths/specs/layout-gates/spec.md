## ADDED Requirements

### Requirement: A placed item lies inside its room
The placement gate SHALL report each moved or built item that reaches past its room's outline, including past a notch of a room that is not a rectangle, with its id, name, room and how far it reaches.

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
The conflict gate SHALL report overlaps in plan and height, clear-zone encroachments, and partition and opening conflicts. Existing mounted items that are not emergency showers or eyewashes are left out of the overlaps.

#### Scenario: Apart in height
- **WHEN** two bodies overlap in plan but not in height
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

### Requirement: Every move between rooms has a door path
The door-path gate SHALL give each move between rooms of a phase a route through the openings, and compare it with the item's narrowest plan dimension and its height.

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
- **WHEN** an item fits by less than the scale uncertainty, and the route's narrowest opening or the item's footprint is estimated
- **THEN** the result is `report`, not `pass`

### Requirement: Door heights are compared with the item
The door-path gate SHALL treat a route with a door lower than the item as not admitting it, and MUST NOT rule that route out on height unless both heights are measured or specified. A blank or barely sufficient door height SHALL keep a fit from a clean pass.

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
A route through the corridor SHALL show it as a step of its own. While the corridor's width is unmeasured the result MUST rest on it as to be determined.

#### Scenario: An unmeasured corridor
- **WHEN** a move's route uses the corridor and its width is blank
- **THEN** the result is not a clean pass

### Requirement: The gates return findings as data and need no CAD application
The gates SHALL return records and MUST NOT print or write a report. They SHALL import and run with the Python standard library only.

#### Scenario: A machine with no CAD installed
- **WHEN** the layout modules are imported and run
- **THEN** they work and no CAD package is loaded
