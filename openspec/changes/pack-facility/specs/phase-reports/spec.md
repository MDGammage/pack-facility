## ADDED Requirements

### Requirement: Every gate runs on every phase
For each phase of a layout the pack SHALL form the phase state and run placement, conflicts, door paths, egress, room exits, doorways, sprinkler, installation space and the two station lists. Door paths take each item from the state before the phase (the first phase's is the register with none of the layout applied) and route it through the phase's own rooms and openings.

#### Scenario: One report per phase
- **WHEN** a layout has phases 0 to 3
- **THEN** there are four reports, in that order, each with its own phase's changes

### Requirement: A report keeps failures, waits and reports apart
A report SHALL hold what fails in the order of the gates, what waits on an open question, the conflicts that are only reported, and what only a panel's unconfirmed width decides. Door paths, egress, exits, doorways, sprinkler, installation space and the station lists are also held whole.

#### Scenario: A failure is listed once as a failure
- **WHEN** a placed item fails the sprinkler gate
- **THEN** the report's failures hold that finding and its sprinkler results hold it too

### Requirement: Estimates that decide a result are listed and ranked
A report SHALL list estimated values behind findings and door paths, and blank ones a door path rests on, with value, basis, source and results; no panel working-space width; a reported conflict's only for a shower or eyewash overlap; no height behind other overlaps. Rank: most distinct results (check, items, class, case); then gravest (`fail`, at the estimates, `wait`, `undetermined`, `report`); then estimate before unmeasured; then name (one character then digits sorts first, by the digits).

#### Scenario: More results come first
- **WHEN** one estimate decides two results and another decides one
- **THEN** the first is listed before the second

#### Scenario: A height behind another gate
- **WHEN** a mounted body's estimated height decides an egress finding
- **THEN** only its position is listed: a height is listed only behind a sprinkler result, a door path or a station overlap

#### Scenario: A measured value
- **WHEN** a value's basis is `measured`
- **THEN** it is not listed
