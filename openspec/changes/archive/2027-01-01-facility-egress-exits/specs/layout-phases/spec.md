## ADDED Requirements

### Requirement: Inputs that leave a way out unchecked are refused
The layout reader SHALL refuse, before reading any layout file, gate figures whose passage room is also the lane room, and a register with an opening that has the same room on both its sides.

#### Scenario: One room for both legs
- **WHEN** the passage room and the lane room are the same
- **THEN** the read fails

#### Scenario: A door from a room to itself
- **WHEN** an opening names one room on both sides
- **THEN** the read fails and names the opening
