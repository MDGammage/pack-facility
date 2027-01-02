# phase-reports Specification

## Purpose
Runs the layout gates on each phase of a layout, keeps apart what fails, what waits, the conflicts that are only reported and what only a panel's unconfirmed width decides, holds gate findings whole besides, and lists and ranks estimates behind the results, for the product to word. It does not list every estimate a result turns on, and a clean report is not proof that a layout is safe.

## Requirements

### Requirement: Every gate runs on every phase
For each phase of a layout the pack SHALL form the phase state and run placement, conflicts, door paths, egress, room exits, doorways, sprinkler, installation space and the two station lists. Door paths take each item from the state before the phase (the first phase's is the register with none of the layout applied) and route it through the phase's own rooms and openings.

#### Scenario: One report per phase
- **WHEN** a layout has phases 0 to 3
- **THEN** there are four reports, in that order, each with its own phase's changes

### Requirement: A report keeps failures, waits and reports apart
A report SHALL hold what fails in the order of the gates, the findings classed `wait` on an open question, the conflicts that are only reported, and what only a panel's unconfirmed width decides. Door paths, egress, exits, doorways, sprinkler, installation space and the station lists are also held whole.

#### Scenario: A failure is listed once as a failure
- **WHEN** a placed item fails the sprinkler gate
- **THEN** the report's failures hold that finding and its sprinkler results hold it too

#### Scenario: A room shut by undecided items
- **WHEN** a room is shut only by undecided items
- **THEN** the shut room is held among the failures; its facts give their questions only for an opening they leave short of the authority's depth, not for one an item stands in

### Requirement: Estimates that decide a result are listed and ranked
A report SHALL list, with value, basis, source and results, the estimates it attributes to findings and non-passing door paths, and blank values those paths rest on. This is not every estimate a result turns on. Rank: most distinct results (check, items, class, case); then gravest (`fail`, any other non-passing door path, `wait`, `undetermined`, `report`); then estimate before unmeasured; then name.

#### Scenario: More results come first
- **WHEN** one estimate decides two results and another decides one
- **THEN** the first is listed before the second

#### Scenario: A height behind another gate
- **WHEN** a mounted body's estimated height decides an egress finding
- **THEN** for that finding the body's position is listed and no height of it; a height is listed only behind a sprinkler result, a door path or a station overlap, so the body's height still appears if it has one of those

#### Scenario: What is not listed
- **WHEN** a result turns on an estimated partition position that shapes a half, on an estimated item position that picks the half, on an estimated clear width not among those a door path reports on, on a panel's working-space width, on a height behind an overlap that is not with a station, or on a conflict only reported that is no shower or eyewash overlap
- **THEN** that estimate need not be listed for that result, and a door path may pass with nothing listed

#### Scenario: Names
- **WHEN** two values tie on the other keys
- **THEN** a name of one character then decimal digits comes before other names, by the digits and then the rest of it, its first character not compared; others are alphabetical

#### Scenario: A measured value
- **WHEN** a value's basis is `measured`
- **THEN** it is not listed
