## ADDED Requirements

### Requirement: A register whose ids would lose a value is refused
The fit check SHALL raise the register's error, naming the file and the id, for a register with two rooms of one id, two items of equipment of one number, two fixed items of one id, or a fixed item whose id begins with `#`, however the register was made.

#### Scenario: A register built by hand
- **WHEN** a caller passes two fixed items of one id
- **THEN** the check raises and returns no finding
