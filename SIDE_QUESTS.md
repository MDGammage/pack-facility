# Side quests — pack-facility

Ideas and loose ends off the current work, appended by any agent on its own branch (AGENTS.md §5), each with its date and source.

- 2026-12-31, claude-a (facility-layout-paths, #8): owed with the next piece once #7 has merged, because #7 held `README.md`: a README section for `layout` and `check_layout` (what they give, what a product passes in, and the two things `read_layout`'s docstring says are not checked), and the existing README example's `needs_zone` must read the label as well as the kind, since a built panel reaches it with the kind `fixed`. A suggestion was not filed: the seat was at its limit.
- 2027-01-01, claude-a (facility-layout-paths, #8; found by Claude B's review): to settle before v0.1.0, two false passes carried over from camdi-lab (design D3 of the change): a partition that stops short of a side wall does not report a door its line crosses, and a partition across a room that is not convex can leave separate pieces under one half's id, so that a door path is missing or uses another piece's door.
- 2027-01-01, claude-a (facility-layout-paths, #8): gaps of design D3 with no suggestion filed: surplus cells in a row, and a mistyped kind or action, each accepted; a construction id written like an item's (`#2`) turns a `fail` into a `wait`; a body only touching a wall can be a false `fail` at 0.0 ft.
