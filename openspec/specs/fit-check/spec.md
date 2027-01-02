# fit-check Specification

## Purpose
Finds equipment outside its room, overlaps and clear-zone encroachments from a register, and returns them as data for the product to word.

## Requirements

### Requirement: Equipment outside its room is a failure
The fit check SHALL report a failure for each equipment footprint that reaches more than 0.01 ft past its room's outline, including past a notch of a room that is not a rectangle.

#### Scenario: A footprint across a notch
- **WHEN** an item's corners are inside a room with a notch cut partway along one wall, but its body crosses the notch
- **THEN** it is reported outside the room

#### Scenario: A footprint filling a notch
- **WHEN** an item's corners lie on the walls and its centre is outside the room
- **THEN** it is reported outside the room

### Requirement: Zone intrusions depend on confirmed widths
The fit check SHALL report equipment inside a clear zone at its confirmed width as an encroachment, and equipment inside only the stated width as undetermined.

#### Scenario: No figure from the authority
- **WHEN** an item is within a panel's stated width but outside its face, and no width figure is given
- **THEN** it is reported undetermined and the width is listed as to be determined

### Requirement: Findings are data
The check SHALL return failures, overlaps, encroachments, undetermined cases, values to measure, assumed heights and missing criteria as records. It MUST NOT print or write a report.

#### Scenario: A register with an overlap
- **WHEN** two footprints overlap
- **THEN** a record names both and the overlap in feet

### Requirement: No CAD application is needed
The register reader, the zone geometry and the fit check SHALL import and run with the Python standard library only.

#### Scenario: A machine with no CAD installed
- **WHEN** the three modules are imported and run
- **THEN** they work and no CAD package is loaded

### Requirement: A register whose ids would lose a value is refused
The fit check SHALL raise the register's error, naming the file and the id, for a register with two rooms of one id, two items of equipment of one number, two fixed items of one id, or a fixed item whose id begins with `#`, however the register was made.

#### Scenario: A register built by hand
- **WHEN** a caller passes two fixed items of one id
- **THEN** the check raises and returns no finding
