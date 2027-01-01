# measured-evidence Specification

## Purpose
Says whether a source cited for a measured value is worded as carrying the date of the measurement and who made it, and returns the reason when it is not. It reads the words of the source only.

## Requirements

### Requirement: A measured source carries a real date
`check_measured_source` SHALL return nothing only for a source with a date written year-month-day with hyphens and a four-digit year, or with an English month name, left after the URLs, paths and file names the module recognises are taken out. A date left there that no calendar has MUST give a reason when written year-month-day, or `D Month YYYY` or `Month D, YYYY` with no `_` in or against it and, in the second, no letter or digit against the month's start.

#### Scenario: Three forms of date
- **WHEN** the source is `tape, Dana, 2031-04-02`, `tape, Dana, April 2, 2031` or `tape, Dana, 2 April 2031`
- **THEN** the check returns nothing

#### Scenario: No date of a form it reads
- **WHEN** the source is `tape, Dana, 2031/04/02` or `tape, Dana, 04/02/2031`
- **THEN** the check returns the missing-date reason

#### Scenario: A date no calendar has
- **WHEN** the source is `tape, Dana, 2031-04-02, 2031-02-30`
- **THEN** the check returns `invalid calendar date '2031-02-30'`

#### Scenario: Nothing cited
- **WHEN** the source is `None`, empty or spaces only
- **THEN** the check returns `empty source`

### Requirement: The date is the measurement's own
In a source without `<date` in any letter case, the start of the module's own tag, a date SHALL count only where its comma or semicolon field holds it alone or after a measuring word, with the words the module allows around them. There, a date in a field with one of the module's listed entry, calibration, plan or negation words, not against a letter, digit or `_`, outside URLs, paths, file names and any bracket read as an observer, MUST NOT count.

#### Scenario: A date of something else
- **WHEN** the source is `tape, Dana, due 2031-04-02`
- **THEN** the check returns the reason that the date written is not in a field of its own

### Requirement: An observer stands in a defined place
In a source without `<DATE`, the check SHALL return nothing only where words the module reads as a name or initials stand in brackets, after `observer:`, after an allowed `by`, as the second field of method, observer and date, or as the field after a first field that holds the date. Fields are counted with bookkeeping fields, and brackets that hold no other bracket, taken out.

#### Scenario: Each place
- **WHEN** the source is `(Dana) 2031-04-02`, `observer: dana, 2031-04-02`, `measured by Dana, 2031-04-02`, `tape, Dana, 2031-04-02` or `2031-04-02, Dana`
- **THEN** the check returns nothing

#### Scenario: No observer
- **WHEN** the source is `tape, 2031-04-02`, `2031-04-02, dana` or `guess by Dana, 2031-04-02`
- **THEN** the check returns `missing observer (person name or initials)`

### Requirement: The caller's own acronyms are no observer
With own acronyms given as a set or frozenset, one of them that is, in the caller's capitals, the whole of a comma field, of a bracket or of the text after `observer:` MUST NOT count as the observer, unless it is `NE`, `NW`, `SE` or `SW`, ends in a full stop, or holds `OBSERVER:`, a comma, semicolon, `|`, slash, backslash or bracket. A caller SHALL only add to the module's own list of words that are no observer.

#### Scenario: The caller's name
- **WHEN** the own acronyms are `{"QRV"}` and the source is `tape, QRV, 2031-04-02`
- **THEN** the check returns the missing-observer reason

#### Scenario: A listed word with no acronyms given
- **WHEN** the own acronyms are an empty set and the source is `tape, TBD, 2031-04-02`
- **THEN** the check returns the missing-observer reason
