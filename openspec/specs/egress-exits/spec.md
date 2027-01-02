# egress-exits Specification

## Purpose
Checks that a phase state's ways out stay clear: the egress lane, a way out of every room, and the doorways. The results are data for the product to word. A clean result is not proof that a way out is clear: each requirement states what it does not look at.

## Requirements

### Requirement: The egress lane has a leg for each room it crosses
The egress gate SHALL check two legs: the passage leg, along the middle of the passage between the two rooms named as its walls and on to the lane's first door, and the lane room's leg, the straight line between the centres of the lane's two doors. It assumes an east-west passage with its walls named north first, and it does not check that those rooms border the passage room. Passage floor away from that leg is not searched.

#### Scenario: A blocked passage
- **WHEN** the passage leg is checked, and a body that counts against the lane, recorded in the passage room or a half of it, placed by the layout and not undecided, reaches into it by more than 0.01 ft
- **THEN** the finding is `fail` and names the passage leg

#### Scenario: Passage floor away from the leg
- **WHEN** every part of a body's plan rectangle (a round body's too) is more than half the checked width from the line that runs from the north room's west edge to the south room's east edge and on to the first door
- **THEN** it is not listed in the passage leg

### Requirement: Every low body of a leg's room counts against the lane
A body with any part below the given headroom, except a fixed item whose top is 0.1 ft or less above the floor (raised or not), SHALL be reported when it reaches more than 0.01 ft into a leg's width: `wait` when undecided, otherwise `fail` when the layout placed it, otherwise `report`. Only bodies recorded in the leg's room, or a half of it, are looked at. Any headroom above 0 is taken, and a small one drops raised items. A round body is taken as the rectangle of its width and depth.

#### Scenario: A mounted item narrows the lane
- **WHEN** a mounted item that counts against the lane, recorded in a leg's room, reaches more than 0.01 ft into that leg, and the leg is checked at a known width
- **THEN** it is reported

#### Scenario: An item above the headroom
- **WHEN** a mounted item's underside is at or above the headroom
- **THEN** it is not reported

#### Scenario: A thin item just off the floor
- **WHEN** a fixed item's top is 0.1 ft or less above the floor, whatever its underside
- **THEN** it is not reported

### Requirement: A passage leg that is not checked lists nothing in it
For a passage leg that is not checked, the gate SHALL report the lane failure and MUST NOT list a body or a partition in it. The lane room's leg lists them even when it runs into a wall.

#### Scenario: A passage that runs into a wall
- **WHEN** the passage leg runs into a wall and a body stands in it
- **THEN** the lane failure is reported and that body is not listed in the passage leg

### Requirement: The lane's doors are taken where they are drawn
The gate SHALL draw each leg to a door's drawn position and does not check that the door lies on a wall of its rooms. A door drawn inside a room shortens or bends a leg that still reads as checked.

#### Scenario: A door drawn inside the lane room
- **WHEN** the last door is drawn inside the lane room, short of its wall
- **THEN** the lane room's leg ends there, and what stands more than half the checked width beyond it is not listed

### Requirement: The lane's width is the authority's, or a stated stand-in
The gate SHALL check the lane at the authority's width. While it is blank and the last door is a usable exit, it MUST use as a stand-in the narrower exit of the last door and, if it joins the two legs' rooms, the first, and name it. While blank with no usable last exit, there is no stand-in and no body is listed; a given width still draws and tests each leg it can. The stand-in has no minimum, and no door is compared with the authority's width.

#### Scenario: A width given in a layout built by hand
- **WHEN** a layout that no reader made gives a width whose source is not the authority's
- **THEN** the gate checks at that width: the layout reader holds a width to the authority's source, and the gate does not check it again

#### Scenario: No width from the authority
- **WHEN** the authority's width is blank and the lane's last door is an exit from the lane room to the `exterior`
- **THEN** the result names the door whose width stands in

### Requirement: A lane with a missing or misjoined door is a failure
The gate SHALL report a lane failure when the last door is missing, is not an exit or does not join the lane room to the exterior; when the first door is missing or does not open from the lane room; and when the doors do not join the two legs. It compares no door's height with the headroom, and two doors at one place give a leg with no length that reads as checked.

#### Scenario: A lane with no exit
- **WHEN** the lane's last door is not marked as an exit
- **THEN** a lane failure is reported

### Requirement: A leg that cannot be drawn or runs into a wall is a failure
The gate SHALL report a lane failure when a room beside the passage has no outline, when no passage lies between them, when a leg runs more than 0.01 ft into the outline of a room beside the passage, and when a partition of a leg's own room reaches more than 0.01 ft into that leg.

#### Scenario: A leg through a wall
- **WHEN** a leg at the checked width reaches more than 0.01 ft across an edge of a room beside the passage
- **THEN** a lane failure is reported and the leg is not marked checked

### Requirement: A leg is tested only against what is named
The gate SHALL test a leg for walls only at the edges of the rooms beside the passage, so a leg wholly inside one of those rooms, clear of all edges, reads as checked. The outlines of the lane room and passage room are not tested, and a partition recorded outside the leg's room can go unseen.

#### Scenario: A leg inside an outline
- **WHEN** the lane room's leg lies inside a room beside the passage, over half the checked width from both such rooms' edges
- **THEN** that leg is marked checked

### Requirement: Every room keeps a way out
Every room of a phase state SHALL reach `outside` or `exterior` through the openings, and each half of a split room MUST have its own opening to one of them. Any opening to `outside` or `exterior` counts, marked as an exit or not. Rooms are told apart by id alone, and neither a door's width nor what stands in it is looked at by this check.

#### Scenario: A room cut off
- **WHEN** no chain of openings joins a room to `outside` or the `exterior`
- **THEN** it is reported

### Requirement: Nothing stands in an exit or an only way out
For each exit, and each opening whose closing would take a room's last way out, the doorway gate SHALL fail a body or partition that stands in the opening, whoever placed it. Bodies are those the lane counts (all equipment, and each fixed item below the headroom whose top is more than 0.1 ft above the floor), taken by where they are. It looks only between the opening's two ends, which are not compared with its clear width. A round body is taken as the rectangle of its width and depth.

#### Scenario: A blocked exit door
- **WHEN** an existing item of equipment stands in an exit that can be measured
- **THEN** the finding is `fail`

#### Scenario: A blocked only door of a split half
- **WHEN** a body the doorway gate counts stands in the only opening of a half of a split room, that opening can be measured, and through it the half reaches `outside` or the `exterior`
- **THEN** the finding is `fail`

### Requirement: What stands in an opening
In an opening with a length that runs east-west or north-south, a body or partition SHALL count as standing in it exactly when it overlaps the drawn span by more than 0.01 ft and reaches the opening's line, or stops 0.01 ft or less short of it on either side. One that overlaps the span by 0.01 ft or less counts as beside it, so the opening can pass. Wherever this spec gives 0.01 ft as a limit, float rounding can decide a value at exactly 0.01 ft either way.

#### Scenario: A body at a jamb
- **WHEN** a body overlaps a checked opening's span by 0.005 ft
- **THEN** it is not reported as in the opening

#### Scenario: A body just short of the line
- **WHEN** a body overlaps a checked opening's span by more than 0.01 ft and stops 0.005 ft short of its line
- **THEN** it is reported as in the opening

### Requirement: An only way out is told by the blocked openings alone
The gate SHALL judge whether an opening is an only way out with every other opening open, and again with only the blocked ones closed. A short or unmeasurable opening does not count as closed, so the door beside one may go unchecked: it gets no depth and no report, and a short side of an unchecked opening raises no finding of its own. No door's height is looked at.

#### Scenario: The other door is short of the depth
- **WHEN** one of a room's two doors is short of the authority's depth, the other is not blocked, and neither is an exit or any room's only way out by this rule
- **THEN** neither is checked for depth

### Requirement: The free depth is judged only against the authority's figure
The gate SHALL give the free depth on each side of a checked opening that is a room. While the authority's depth is blank such a side MUST NOT pass. Once given, a side short of it SHALL be `fail`, or `wait` when the opening is empty and only undecided items make it short, and a side with less than the scale uncertainty to spare SHALL be `report`. Only bodies the doorway gate counts are measured, none that overlaps the opening's strip by 0.01 ft or less, and no side in `outside` or `exterior`.

#### Scenario: No depth from the authority
- **WHEN** the authority's depth is blank, and a checked opening can be measured and is not blocked
- **THEN** its result is `undetermined`

#### Scenario: A short side
- **WHEN** a body the doorway gate counts, overlapping the opening's span by more than 0.01 ft, placed by the layout and not undecided, leaves less than the authority's depth on a side, that is a room, of a checked opening that can be measured, and no partition is as near the opening
- **THEN** the finding is `fail`

### Requirement: A partition can be taken for an undecided item
Undecided is told by id alone, so the gate SHALL take a partition with the id `#` and an undecided item's number for that item. By exception, an empty opening's side is then `wait` when that partition, overlapping the opening's span by more than 0.01 ft, is the nearest wall or partition, leaves it short and no decided body stands short in front of it. The room's failure carries it only if that opening is empty and measured and all that is seen to short it is undecided or so taken.

#### Scenario: A partition with an item's id
- **WHEN** only such a partition, overlapping the opening's span by more than 0.01 ft, makes a side of an empty opening short of the authority's depth
- **THEN** that side is `wait`, with the item's question

#### Scenario: A decided body hidden by such a partition
- **WHEN** that side also has a decided body level with or behind the partition that would alone make it `fail`
- **THEN** the body is not seen and the side is still `wait`

### Requirement: A side is measured to its own room's outline
The gate SHALL measure each side's depth to its own room's outline, and to any partition or counted body in front of the opening that overlaps its span by more than 0.01 ft, wherever it is recorded. At the same distance in front of the opening's line, the room's wall is taken before a partition, and a partition listed earlier in `construction.csv` before a later one. Float rounding can decide a tie either way. Another room's outline drawn in front of the opening is not seen.

#### Scenario: An overlapping outline
- **WHEN** another room's outline lies in front of an opening
- **THEN** the depth does not stop at it

### Requirement: An opening that cannot be measured fails
An opening with no length (its ends 0.01 ft or less apart in both x and y), one that runs neither east-west nor north-south (its ends more than 0.01 ft apart in both x and y), and one that does not lie, to within 0.01 ft, on the outline of a side that is a room SHALL be reported as not checked, whether or not it is an exit. Ends up to 0.01 ft apart across the line are taken as straight and their mean is held to the outline, so one end can be further than 0.01 ft off it.

#### Scenario: A slanted opening
- **WHEN** an opening's two ends are more than 0.01 ft apart in both x and y
- **THEN** a failure names it as not checked

### Requirement: A room keeps a way out past what stands in its openings
A room that has a way out, and none once the blocked openings (and, with the authority's depth, the short or unmeasured ones) are closed, SHALL be a failure naming the room and the openings. An opening into `outside` or `exterior` is not tested against other rooms' walls. It follows openings only: the floor between a room's places and its openings is not searched, so bodies or a partition beyond the depth that cut part of a room off from its door are not seen.

#### Scenario: Both doors blocked
- **WHEN** a room that has a way out has two doors, both can be measured, and a body the doorway gate counts stands in each
- **THEN** the room is reported as shut

### Requirement: The three gates return findings as data and need no CAD application
They SHALL return records, MUST NOT print or write a report, and SHALL run with the Python standard library only. The readers refuse a fixed or built item whose id begins with `#`, the mark of equipment. In a state built by hand the lane classes bodies by id, so such an item that the gates count and the equipment with that number can take each other's class, and the doorway gate raises an error.

#### Scenario: A machine with no CAD installed
- **WHEN** the gates are imported and run
- **THEN** they work and no CAD package is loaded
