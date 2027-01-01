# document-evidence Specification

## Purpose
Says whether a source cited for a size or a position reads as a manufacturer's document or a building drawing, with the caller's own values passed in, and returns the reason when it does not.

## Requirements

### Requirement: The caller's values are required
The evidence checks SHALL take the intake files, the scaled plan files and their scale, the record's name, the drawing authority, the ids that are no sheet number and the caller's own acronyms from the caller, in one `EvidenceRules`. Neither it nor a check's `rules` argument MUST have a default, and the module MUST hold no site's values.

#### Scenario: A value is left out
- **WHEN** a caller omits any one field, or calls a check without `rules`
- **THEN** the call fails

### Requirement: Listed values that cannot work are refused
`EvidenceRules` SHALL refuse: a blank record name, drawing authority or id pattern; a record name or authority without a letter, digit or underscore at each end; an id pattern with a space at an end or that does not compile; a list that is not a tuple, list, set or frozenset; a blank or padded entry of a list; an own acronym that is not one upper-case word, or has a mark other than an underscore at an end, dotted initials apart; and an intake file that the checks could not take whole.

#### Scenario: A blank authority
- **WHEN** the drawing authority is blank
- **THEN** no rules are made

#### Scenario: A list given as one string
- **WHEN** the scaled plan files are a string
- **THEN** no rules are made

### Requirement: A manufacturer's document names a kind, a locator, a maker and a model
`check_manufacturer_doc` SHALL return a reason unless it reads in the source a document-kind phrase, a locator, a word it takes for a maker and another it takes for a model.

#### Scenario: A complete citation
- **WHEN** a source is `Quillford ZT-8800 data sheet, ` and a file name ending `.pdf`, `.png`, `.jpg`, `.jpeg`, `.tif`, `.tiff`, `.doc`, `.docx`, `.xls`, `.xlsx`, `.htm`, `.html`, `.dwg` or `.dxf`, whose name before that has three or more ASCII letters, digits, `.`, `_` or `-`, starts with a letter or digit, holds no number followed by a unit and is no placeholder word, and the source holds neither the record's name nor an intake file's
- **THEN** the check returns nothing

#### Scenario: Each part left out
- **WHEN** the source is empty, or lacks the document kind, the locator, the maker, the model, or both maker and model
- **THEN** the check returns the reason for what is lacking

### Requirement: What is taken for a maker and a model
Only a word of two or more characters with a capital anywhere in it and no digit, or `3M` or `3D Systems`, SHALL be taken for a maker, never one directly after a word such as `model`. Only a token with a digit, with inner capitals or read as following a word such as `model` SHALL be taken for a model, never `2D`, `3D` or `3M`. Listed words are neither, as a scenario below bounds. A model known only by inner capitals MUST follow the maker.

#### Scenario: A listed word
- **WHEN** a source is `<word> data sheet, ZT-8800, flyer.pdf`, and `<word>` is on the module's list of company suffixes, general equipment words or placeholder words, spelled as listed in any case of letters
- **THEN** the check returns the missing-maker reason, while another spelling of such a word can count

#### Scenario: The only maker word follows `model`
- **WHEN** the only word that could be a maker stands directly after `model`
- **THEN** the check returns the missing-maker reason

#### Scenario: A letter outside ASCII
- **WHEN** the only word that could be a maker has one capital, its first letter, which is not an ASCII letter
- **THEN** the check returns the missing-maker reason, because words are read in ASCII letters only

#### Scenario: Inner capitals before the maker
- **WHEN** the only word that could be a model has inner capitals and no digit, and stands before the only other maker word, and the source holds no word such as `model`
- **THEN** the check returns the missing-model reason

### Requirement: What serves as a locator
Only a URL that has a path or query, a file name, or what reads as a document, part, serial or revision number SHALL serve as a locator. An intake file's own name, and the record's name with its `§` and `#` numbers, MUST NOT serve as the locator by themselves. A size or rating is stripped from the source first, so a file name that holds a number and unit can fail to count.

#### Scenario: Only an intake file or the record
- **WHEN** the only candidate for a locator is an intake file's name with no `_` against it, or the record's name with its `§` and `#` numbers
- **THEN** the check returns the locator reason

#### Scenario: A bare homepage
- **WHEN** the only locator is the URL of a home or contact page, with no query and no file name
- **THEN** the check returns the locator reason

### Requirement: A building drawing names the authority, a drawing and a detail
`check_facilities_drawing` SHALL return a reason unless it reads in the source the caller's drawing authority, a drawing or sheet identifier (a sheet number or some drawing or image file names) and a detail, schedule, section or callout, the last two at separate places and not identical. It MUST refuse a source that holds one of the caller's scaled plan file names as written, in any case of letters, saying how far a size scaled from it may be out.

#### Scenario: A complete citation
- **WHEN** the authority is `Estates Office`, the caller's id pattern does not match `A-900`, and the source is `Estates Office drawing A-900, door schedule 12` and holds no scaled plan file's name
- **THEN** the check returns nothing

#### Scenario: A scaled plan
- **WHEN** a source holds a scaled plan file's name, whatever else it says, and the scale is a number
- **THEN** the check returns the reason with the file, the scale and the authority

#### Scenario: Another authority
- **WHEN** a source names a drawing and a detail but not the caller's authority
- **THEN** the check returns the missing-authority reason

#### Scenario: An id the caller says is no sheet
- **WHEN** the only candidate identifier is written as `drawing <id>`, neither `no` nor `without` stands before `drawing`, and the id is one to three letters, an optional hyphen and three or four digits, and is matched by the caller's pattern
- **THEN** the check returns the missing-identifier reason

#### Scenario: A date or a placeholder
- **WHEN** the only word after `drawing`, or after `detail`, is `TBD`, `TBA`, `unknown`, `none`, `pending`, `N/A` or a date written `YYYY-MM-DD`, with a comma or nothing after it, and nothing else could serve
- **THEN** the check returns the reason for the missing part
