# dimension-evidence Specification

## Purpose
Holds each value to the kind of source its basis calls for, and walks the values of a register and a layout, leaving out the authority's figures. It runs no check over a register by itself.

## Requirements

### Requirement: The basis chooses the check
`check_dim_evidence` SHALL hold a `measured` value to the measured-source check and a `spec` value to a manufacturer's document for `equipment`, or a drawing for `opening`, `building`, `fixed` or `placement`. A `spec` value of any other subject kind MUST raise `ValueError`.

#### Scenario: A value that fails
- **WHEN** a `measured` value labelled `room SHOP outline` has the source `tape`
- **THEN** the reason begins `room SHOP outline: a measured value must carry a calendar date and its observer`

#### Scenario: An estimate or no value
- **WHEN** the value is `None` or its basis is `estimated`
- **THEN** the check returns nothing

### Requirement: Any other basis is not checked
`check_dim_evidence` SHALL return nothing for a basis that is none of `measured`, `spec` and `estimated`. A caller that builds values itself MUST hold the basis to those three; the pack's readers do for every value the walk yields.

#### Scenario: A basis in another case
- **WHEN** a value's basis is `Measured` and its source is `tape`
- **THEN** the check returns nothing

### Requirement: The register's values are walked
`iter_register_dims` SHALL yield a key, label, subject kind and value for each value that is not `None` among: a room's outline, height and head height; an opening's clear width and height; the corridor width; an item's footprint, height, installation space and position; and a fixed item's position, clear depth and width.

#### Scenario: Subject kinds of a register
- **WHEN** every such value is filled
- **THEN** rooms and the corridor are `building`, openings `opening`, an item's position `placement`, its other values `equipment`, and fixed items `fixed`

#### Scenario: The authority's figure
- **WHEN** the register holds a `panel_working_width`
- **THEN** it is not yielded

### Requirement: A layout's values are walked
Given a layout, `iter_register_dims` SHALL also yield each move's position as `placement`, and each construction item's position, clear depth and clear width that is not `None`, a partition's position as `building` and the rest as `fixed`. It MUST NOT yield the layout's authority figures.

#### Scenario: A removal
- **WHEN** a move has no position
- **THEN** nothing is yielded for it

#### Scenario: A partition and a built item
- **WHEN** a layout holds a partition and a built item with a zone
- **THEN** the partition's position is `building`, and the item's position and zone are `fixed`
