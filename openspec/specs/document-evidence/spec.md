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
- **WHEN** with the record name `Site Ledger` and no intake files, a source is `Quillford ZT-8800 data sheet, quill_zt.<ext>`, and `<ext>` is `pdf`, `png`, `jpg`, `jpeg`, `tif`, `tiff`, `doc`, `docx`, `xls`, `xlsx`, `htm`, `html`, `dwg` or `dxf`
- **THEN** the check returns nothing

#### Scenario: Each part left out
- **WHEN** with the record name `Site Ledger` and no intake files, a source is, in turn, empty, `Quillford ZT-8800, quill_zt.pdf`, `Quillford ZT-8800 data sheet`, `ZT-8800 data sheet, quill_zt.pdf`, `Quillford data sheet, quill_zt.pdf` or `data sheet, quill_zt.pdf`
- **THEN** the check returns the reason for, in the same order, an empty source, a missing document kind, locator, maker, model, and maker and model

### Requirement: What is taken for a maker and a model
Only a word of two or more characters with a capital anywhere in it and no digit, or `3M`, or `3D` read just before `systems`, SHALL be taken for a maker, never one read directly after a word such as `model`. Only a token with a digit, with inner capitals or read as following a word such as `model` SHALL be taken for a model, never `2D`, `3D` or `3M`. Apart from that `3D`, a listed word spelled as listed, in any case, is neither. A model known only by inner capitals MUST follow the maker.

#### Scenario: A listed word
- **WHEN** with the record name `Site Ledger` and no intake files, a source is `<word> data sheet, ZT-8800, flyer.pdf`, and `<word>` is on the module's list of company suffixes, general equipment words or placeholder words, spelled as listed in any case of letters
- **THEN** the check returns the missing-maker reason, while another spelling of such a word can count

#### Scenario: The only maker word follows `model`
- **WHEN** with the record name `Site Ledger` and no intake files, a source is `data sheet, model Quillford, ZT-8800, flyer.pdf`
- **THEN** the check returns the missing-maker reason

#### Scenario: A letter outside ASCII
- **WHEN** with the record name `Site Ledger` and no intake files, a source is `Éolane ZT-8800 data sheet, flyer.pdf`
- **THEN** the check returns the missing-maker reason, because words are read in ASCII letters only

#### Scenario: Inner capitals before the maker
- **WHEN** with the record name `Site Ledger` and no intake files, a source is `qvJet Quillford data sheet, flyer.pdf`
- **THEN** the check returns the missing-model reason

### Requirement: What serves as a locator
Only a URL that has a path or query, a file name, or what reads as a document, part, serial or revision number SHALL serve as a locator. An intake file's own name, and the record's name with its `§` and `#` numbers, MUST NOT serve as the locator by themselves where no `_` stands against them. A size or rating is stripped from the source first, so a file name that holds a number and unit can fail to count.

#### Scenario: Only an intake file or the record
- **WHEN** with the record name `Site Ledger` and the one intake file `intake-digest.pdf`, a source is `Quillford ZT-8800 data sheet, intake-digest.pdf` or `Quillford ZT-8800 data sheet, Site Ledger §4 #17`
- **THEN** the check returns the locator reason

#### Scenario: A bare homepage
- **WHEN** with the record name `Site Ledger` and no intake files, a source is `Quillford ZT-8800 data sheet, https://quillford.example/` or `Quillford ZT-8800 data sheet, https://quillford.example/contact`
- **THEN** the check returns the locator reason

### Requirement: A building drawing names the authority, a drawing and a detail
`check_facilities_drawing` SHALL return a reason unless it reads in the source the caller's drawing authority, a drawing or sheet identifier (a sheet number or some drawing or image file names) and a detail, schedule, section or callout, the last two read at separate places as texts that are not identical. It MUST refuse a source that holds one of the caller's scaled plan file names that is all ASCII, in any case of letters, saying how far a size scaled from it may be out.

#### Scenario: A complete citation
- **WHEN** with the authority `Estates Office`, the id pattern `kx\d+` and no intake or scaled plan files, a source is `Estates Office drawing A-900, door schedule 12`
- **THEN** the check returns nothing

#### Scenario: A scaled plan
- **WHEN** a source holds a scaled plan file's name that is all ASCII, whatever else it says, and the scale is a float
- **THEN** the check returns the reason with the file, the scale and the authority

#### Scenario: Another authority
- **WHEN** with the authority `Estates Office`, the id pattern `kx\d+` and no intake or scaled plan files, a source is `Records Office drawing A-900, door schedule 12`
- **THEN** the check returns the missing-authority reason

#### Scenario: An id the caller says is no sheet
- **WHEN** with the authority `Estates Office`, the id pattern `kx-?\d+` and no intake or scaled plan files, a source is `Estates Office drawing KX100, door schedule 12` or `Estates Office drawing kx-1000, door schedule 12`
- **THEN** the check returns the missing-identifier reason

#### Scenario: A date or a placeholder
- **WHEN** with the authority `Estates Office`, the id pattern `kx\d+` and no intake or scaled plan files, a source is `Estates Office drawing <word>, door schedule 12` or `Estates Office drawing A-900, detail <word>`, and `<word>` is `TBD`, `TBA`, `unknown`, `none`, `pending`, `N/A` or `2026-05-04`
- **THEN** the check returns, for the first form, the missing-identifier reason and, for the second, the missing-detail reason
