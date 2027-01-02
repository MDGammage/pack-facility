## MODIFIED Requirements

### Requirement: Every move between rooms has a door path
The door-path gate SHALL give each move between rooms of a phase a route through the openings that does not pass through the exterior, and compare it with the item's narrowest plan dimension and its height. Rooms are told apart by id alone.

#### Scenario: No route
- **WHEN** no openings join the two rooms
- **THEN** the move fails
