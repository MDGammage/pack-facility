## MODIFIED Requirements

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
