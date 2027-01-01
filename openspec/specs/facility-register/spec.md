# facility-register Specification

## Purpose
Reads a facility's register from CSV files and refuses a row that could empty a clear zone or a body, with the facility's rooms and rules given by the caller.

## Requirements

### Requirement: The facility's rules are required arguments
The reader SHALL take the allowed room ids, the panel rules, the clear-zone classification, the authority and the head-height citation from its caller. It MUST have no default for any of them and MUST hold no site's data.

#### Scenario: An argument is left out
- **WHEN** a caller omits any one of them
- **THEN** the call fails and no register is returned

#### Scenario: A room the caller did not allow
- **WHEN** `rooms.csv` names an id that is not in the allowed rooms
- **THEN** the read fails, naming the file, row and column

### Requirement: An argument that would switch a check off is refused
The reader SHALL refuse, before reading any file: a panel depth or width that is not a finite number above 0; allowed rooms that are not a non-empty list or tuple of non-blank strings; and a blank authority name. It SHALL refuse a clear-zone classification whose answer is not true or false.

#### Scenario: A minimum that compares false
- **WHEN** the panel depth or width is `nan`, infinite, zero, negative or a boolean
- **THEN** the read fails

#### Scenario: Rooms given as one string
- **WHEN** the allowed rooms are a string
- **THEN** the read fails

#### Scenario: A classification with no answer
- **WHEN** the classification returns nothing for a fixed item
- **THEN** the read fails

### Requirement: Sizes and positions are checked
The reader SHALL refuse a number that is not finite, a size, width or depth below 0.05 ft, and a height above the floor below 0, naming the file, row and column. Of the `ehs.csv` values it reads and checks only `panel_working_width`; a layout read has to check the others.

#### Scenario: A size or depth that is not above zero or not finite
- **WHEN** an equipment size, a room height or a clear depth is `0`, negative, `nan` or `inf`
- **THEN** the read fails at that cell

### Requirement: A panel keeps its clear zone
A fixed item the classification accepts SHALL have a clear side, and a clear depth and width at least the panel rules'. An item it does not accept MUST NOT carry a width, and no item may carry a zone cell without a side.

#### Scenario: A panel with a blank side
- **WHEN** a panel's clear side is blank
- **THEN** the read fails

#### Scenario: A zone shallower than the rules
- **WHEN** a panel's clear depth or width is below the rule given
- **THEN** the read fails, stating the rule

### Requirement: A malformed register stops the read
The reader SHALL raise one register error, and return nothing, for a missing column, a value outside its allowed set, a repeated opening id, a second row in `corridor.csv` or a second `panel_working_width` row in `ehs.csv`.

#### Scenario: A misspelled figure that carries a value
- **WHEN** `ehs.csv` has a value under a figure name the reader does not know
- **THEN** the read fails rather than treating the figure as not given
