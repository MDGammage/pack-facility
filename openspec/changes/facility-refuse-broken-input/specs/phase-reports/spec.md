## MODIFIED Requirements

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
