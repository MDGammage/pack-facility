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

### Requirement: A damaged CSV file is refused
Every file the register and layout readers open SHALL be refused for: a quoted cell left open or with text after its closing quote; a record whose cell count is not the header's, blank extra cells included; a header cell holding a line break; and another cell holding a line break and at least as many commas as the header has columns, less one. The error is the reader's own and names the file, the row, and the column where there is one. Blank lines after the first are skipped.

#### Scenario: A quote a later row closes
- **WHEN** an exit door's row opens a quote that the next row closes, both rows having as many cells as the header
- **THEN** the read fails rather than returning fewer openings

#### Scenario: A row cut short
- **WHEN** a row of `fixed.csv` ends before its clear-zone cells
- **THEN** the read fails at the first missing column

#### Scenario: An unquoted comma
- **WHEN** a built item's `por_ref` is written `P-4, 2` in a row that otherwise has as many cells as the header
- **THEN** the read fails rather than taking `2` as its last phase

#### Scenario: A quote opened in the header
- **WHEN** a header cell opens a quote that the last row closes
- **THEN** the read fails rather than returning no rows

#### Scenario: A note on two lines
- **WHEN** a quoted note holds a line break and no comma
- **THEN** it reads as today

#### Scenario: A note on two lines with many commas
- **WHEN** a quoted note holds a line break and at least as many commas as the header has columns, less one
- **THEN** the read fails

### Requirement: Repeated rows and number-sign ids are refused
The register reader SHALL refuse, naming the file, row and column: a second row of `rooms.csv` for one room; a second equipment row with the same number, compared as a number; a second fixed row with the same id; and a fixed item's id that begins with `#`, the mark of equipment.

#### Scenario: A number written two ways
- **WHEN** `equipment.csv` numbers two rows `1` and `01`
- **THEN** the read fails at the second

#### Scenario: A fixed item with an item's mark
- **WHEN** a fixed item's id is `#1`
- **THEN** the read fails at that cell

### Requirement: A room or opening with no size is refused
The reader SHALL refuse a room outline whose net (signed) area divided by the greatest distance between two of its points is below 0.05 ft, and an opening whose ends are less than 0.05 ft apart (the distance rounded to 6 places), naming the file, row and column.

#### Scenario: Points on one line
- **WHEN** a room's outline points lie on one line
- **THEN** the read fails at that outline

#### Scenario: A door with one end
- **WHEN** an opening's two ends are the same point
- **THEN** the read fails at that row

### Requirement: An equipment number is written in digits a number can be read from
The reader SHALL refuse an equipment number with a superscript or circled digit, naming the file, row and column.

#### Scenario: A superscript digit
- **WHEN** an equipment number is `²`
- **THEN** the read fails at that cell with the register's own error

### Requirement: A panel working width is the authority's
A filled `panel_working_width` SHALL be refused, naming the file, row and column, unless its source begins with the authority's name, holds a full date and has none of `tbd`, `assumption` or `estimate`, in any case. A blank value with a blank source stays not given.

#### Scenario: A width marked TBD
- **WHEN** the row has a value and the source `TBD`
- **THEN** the read fails rather than replacing the register's width

#### Scenario: Not yet given
- **WHEN** the value and the source are both blank
- **THEN** the register reads with no working width from the authority
