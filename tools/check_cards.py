"""Copied from MCS v2 portal/decisions_md.py (2026-11-21), the register format jig projects share. MCS keeps
its own copy, frozen (portal design §5.4); change this one only through a jig PR.

Parse docs/plans/decisions.md, the register of decisions waiting on Michael.

Used by portal/build_portal.py (the Decisions page) and portal/host/answers.py
(the write-back helper). The register's format is strict on purpose, so that a
malformed entry fails the portal build instead of silently vanishing from the
page:

    ## <group heading>                      e.g. "Gates the chamber GA model (D10)"

    ### D-001 · <title>

    | | |
    |---|---|
    | Status | open |                       or "answered YYYY-MM-DD"
    | Raised | 2026-10-17; <origin> |
    | Owner | <owning sections> |
    | Read | <markdown links> |
    | Picture | ![<caption>](<repo-relative path>) |   optional: one picture that shows the
                                                       question (a drawing sheet, an explainer
                                                       or a render), drawn small on the card

    <context: markdown paragraphs>

    **Options**

    - **A.** <option text> *(recommended)*
    - **B.** <option text>

    **Answer (Michael, YYYY-MM-DD):** <what he chose; where it was written back>

A decision with no **Options** block is a free-text question. An answered
decision carries the **Answer** line; an open one must not.
"""

import re

HEAD = re.compile(r"^### (D-\d{3}) · (.+?)\s*$", re.M)
GROUP = re.compile(r"^## (.+?)\s*$", re.M)
ROW = re.compile(r"^\| (Status|Raised|Owner|Read|Picture) \| (.*?) \|\s*$", re.M)
PICTURE = re.compile(r"^!\[[^\]]*\]\([^)\s]+\)$")
OPTS = re.compile(r"^\*\*Options\*\*\s*$", re.M)
OPT = re.compile(r"^- \*\*([A-Z])\.\*\* (.+?)\s*$", re.M)
ANSWER = re.compile(r"^\*\*Answer \(([^)]+)\):\*\* (.+?)\s*$", re.M)
REC = "*(recommended)*"
STATUS = re.compile(r"^(open|answered \d{4}-\d{2}-\d{2})$")


def parse(text):
    """Return the register's decisions, in file order, as a list of dicts:
    id, title, group, status, raised, owner, read, context (markdown),
    options [{key, text, recommended}], answer (markdown or None), answered_by,
    picture (the Picture row's markdown image, or None).
    Raises ValueError naming the decision (or the line) on any format error:
    the register is edited by hand, so a slip must stop the build rather than
    quietly relabel a decision."""
    text = text.replace("\r\n", "\n")
    for m in re.finditer(r"^###(?!#).*$", text, re.M):
        if not HEAD.match(m.group(0)):
            raise ValueError("decisions.md: malformed decision heading %r; want '### D-NNN · title'" % m.group(0)[:80])
    heads = list(HEAD.finditer(text))
    groups = [(m.start(), m.group(1)) for m in GROUP.finditer(text)]
    out, seen = [], set()
    for i, h in enumerate(heads):
        did, title = h.group(1), h.group(2).strip()
        body = text[h.end():heads[i + 1].start() if i + 1 < len(heads) else len(text)]
        group = ([g for s, g in groups if s < h.start()] or [""])[-1]

        def bad(msg):
            raise ValueError("decisions.md: %s: %s" % (did, msg))

        if did in seen:
            bad("duplicate id")
        seen.add(did)
        if len(title) > 120:
            bad("title longer than 120 characters")
        # a "## " group heading ends the decision; nothing of the decision may follow it
        g = GROUP.search(body)
        if g:
            tail = body[g.start():]
            if ROW.search(tail) or OPTS.search(tail) or OPT.search(tail) or ANSWER.search(tail):
                bad("a '## ' heading inside the decision (its table, options or answer follow it)")
            body = body[:g.start()]
        rows = ROW.findall(body)
        if sorted(k for k, _ in rows if k != "Picture") != ["Owner", "Raised", "Read", "Status"]:
            bad("needs exactly one Status, Raised, Owner and Read row, has %s" % [k for k, _ in rows])
        if [k for k, _ in rows].count("Picture") > 1:
            bad("more than one Picture row")
        rows = dict(rows)
        picture = rows.get("Picture", "").strip() or None
        if picture and not PICTURE.match(picture):
            bad("the Picture row must be one markdown image, '![caption](path)', not %r" % picture[:60])
        status = rows["Status"].strip()
        if not STATUS.match(status):
            bad("Status must be 'open' or 'answered YYYY-MM-DD', not %r" % status)
        rows_end = max(m.end() for m in ROW.finditer(body))
        om, am = OPTS.search(body, rows_end), ANSWER.search(body, rows_end)
        stops = [m.start() for m in (om, am) if m]
        context = body[rows_end:min(stops) if stops else len(body)].strip()
        if not context:
            bad("no context paragraph")
        if OPT.search(context):
            bad("an option line outside the **Options** block")
        options = []
        if om:
            if am and am.start() < om.start():
                bad("the **Answer** line must come after the options")
            block = body[om.end():am.start() if am else len(body)]
            for line in block.splitlines():
                if not line.strip():
                    continue
                m = OPT.match(line)
                if not m:
                    bad("a line in the **Options** block that is not '- **X.** option': %r" % line.strip()[:60])
                key, txt = m.groups()
                if REC in txt and not txt.endswith(REC):
                    bad("option %s: %s must end the line" % (key, REC))
                rec = txt.endswith(REC)
                options.append({"key": key, "text": txt[:-len(REC)].rstrip() if rec else txt, "recommended": rec})
            if not options:
                bad("an **Options** heading with no '- **A.** ...' lines")
            keys = [o["key"] for o in options]
            if keys != [chr(65 + j) for j in range(len(keys))]:
                bad("options must be lettered A, B, C ... in order, not %s" % "".join(keys))
            if sum(o["recommended"] for o in options) > 1:
                bad("more than one option marked %s" % REC)
        if status == "open" and am:
            bad("an open decision carries an **Answer** line")
        if status != "open" and not am:
            bad("an answered decision needs its **Answer (Michael, date):** line")
        if am and body[am.end():].strip():
            bad("text after the **Answer** line")
        out.append({"id": did, "title": title, "group": group, "status": status,
                    "raised": rows["Raised"].strip(), "owner": rows["Owner"].strip(),
                    "read": rows["Read"].strip(), "context": context, "options": options,
                    "answer": am.group(2).strip() if am else None,
                    "answered_by": am.group(1).strip() if am else None, "picture": picture})
    return out


def faults(text, name):
    """The register's faults as `<name>: <D-nnn>: <fault>` lines, or `<name>: <fault>` for one before any card.
    `parse` stops at the first, so this is at most one line."""
    try:
        parse(text)
    except ValueError as e:
        msg = str(e)
        return ["%s: %s" % (name, msg[len("decisions.md: "):] if msg.startswith("decisions.md: ") else msg)]
    return []


# --- check_cards main: everything above this line is lib/cards/decisions_md.py, held identical by a test ---
if __name__ == "__main__":
    import os
    import sys
    if len(sys.argv) > 2:
        print("usage: check_cards.py [<file>]", file=sys.stderr)
        sys.exit(2)
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs", "plans", "decisions.md")
    try:
        with open(path, encoding="utf-8") as f:
            body = f.read()
    except (OSError, UnicodeDecodeError) as e:
        print("check_cards: %s: %s" % (path, getattr(e, "strerror", None) or e), file=sys.stderr)
        sys.exit(1)
    found = faults(body, path)
    for line in found:
        print(line)
    sys.exit(1 if found else 0)
