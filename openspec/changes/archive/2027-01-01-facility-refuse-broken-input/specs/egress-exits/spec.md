## MODIFIED Requirements

### Requirement: The lane's width is the authority's, or a stated stand-in
The gate SHALL check the lane at the authority's width. While it is blank and the last door is a usable exit, it MUST use as a stand-in the narrower exit of the last door and, if it joins the two legs' rooms, the first, and name it. While blank with no usable last exit, there is no stand-in and no body is listed; a given width still draws and tests each leg it can. The stand-in has no minimum, and no door is compared with the authority's width.

#### Scenario: A width given in a layout built by hand
- **WHEN** a layout that no reader made gives a width whose source is not the authority's
- **THEN** the gate checks at that width: the layout reader holds a width to the authority's source, and the gate does not check it again

#### Scenario: No width from the authority
- **WHEN** the authority's width is blank and the lane's last door is an exit from the lane room to the `exterior`
- **THEN** the result names the door whose width stands in

### Requirement: The three gates return findings as data and need no CAD application
They SHALL return records, MUST NOT print or write a report, and SHALL run with the Python standard library only. The readers refuse a fixed or built item whose id begins with `#`, the mark of equipment. In a state built by hand the lane classes bodies by id, so such an item that the gates count and the equipment with that number can take each other's class, and the doorway gate raises an error.

#### Scenario: A machine with no CAD installed
- **WHEN** the gates are imported and run
- **THEN** they work and no CAD package is loaded
