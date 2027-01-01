"""The evidence checks for a manufacturer's document, a building drawing and a measured value.

A product passes its own file names, record name, drawing authority, id pattern and acronyms in an `EvidenceRules`;
none has a default. `check_manufacturer_doc`, `check_facilities_drawing` and `check_measured_source` read a cited
source and return None, or a short reason why it will not do. They read the words only: no file or URL is opened.

`check_dim_evidence` holds one value to the check its basis calls for, and `iter_register_dims` walks the values of a
register and a layout. Nothing here runs a check over a register by itself.
"""
import dataclasses
import datetime
import os
import re
import urllib.parse


@dataclasses.dataclass(frozen=True)
class EvidenceRules:
    """The caller's own values for the evidence checks. None has a default."""
    intake_files: tuple        # file names that summarise what was taken in, and are no evidence
    scaled_plan_files: tuple   # scaled floor-plan files, which are no drawing
    scale: float               # how far a size scaled from them may be out, as a fraction
    record_name: str           # the name of the record a citation may point back to
    drawing_authority: str     # who a building drawing must come from
    non_sheet_ids: str         # pattern of the ids that follow "drawing" or "sheet" and are no sheet number
    own_acronyms: frozenset    # the caller's own names, in upper case; one standing by itself is no observer

    def __post_init__(self):
        """Refuse what would silently turn a check off or never match. An empty list is the caller's explicit
        statement."""
        for name in ("record_name", "drawing_authority", "non_sheet_ids"):
            if not getattr(self, name).strip():
                raise ValueError("%s is blank" % name)
        # A citation is matched on word boundaries, which a space or a punctuation mark at an end of a name defeats.
        for name in ("record_name", "drawing_authority"):
            value = getattr(self, name)
            if not (re.match(r"\w", value) and re.match(r"\w", value[-1])):
                raise ValueError("%s: %r does not begin and end with a letter or digit, so it would never match"
                                 % (name, value))
        if self.non_sheet_ids != self.non_sheet_ids.strip():
            raise ValueError("non_sheet_ids: %r has a space at an end, so it would never match" % self.non_sheet_ids)
        try:
            re.compile(self.non_sheet_ids)      # alone, so that the wrapping cannot balance a stray bracket
            _non_sheet_id_re(self.non_sheet_ids)
        except re.error as e:
            raise ValueError("non_sheet_ids: %r is not a pattern: %s" % (self.non_sheet_ids, e)) from None
        for name in ("intake_files", "scaled_plan_files", "own_acronyms"):
            if not isinstance(getattr(self, name), (tuple, list, set, frozenset)):   # a generator is read only once
                raise ValueError("%s is a text or another thing that is not a list" % name)
            if not all(entry.strip() for entry in getattr(self, name)):
                raise ValueError("%s has a blank entry" % name)
            for entry in getattr(self, name):
                if entry != entry.strip():
                    raise ValueError("%s: %r has a space at an end, so it would never match" % (name, entry))
        for entry in self.own_acronyms:
            if len(entry.split()) > 1:
                raise ValueError("own_acronyms: %r is not one word, so it would never match" % entry)
            if not entry.isupper():
                raise ValueError("own_acronyms: %r is not upper case, so it would never match" % entry)
            # Dotted initials keep their full stop; any other mark at an end is cut from what is read.
            if not re.fullmatch(r"\w(?:.*\w)?|(?:\w\.){2,}", entry):
                raise ValueError("own_acronyms: %r has a mark at an end, so it would never match" % entry)
        for entry in self.intake_files:
            if not _can_be_excluded(entry):
                raise ValueError("intake_files: %r could not be excluded from a citation" % entry)


# Longest phrases first so stripping removes the full document-kind phrase (e.g. "system data sheet").
_DOC_KIND_PHRASES = (
    "site preparation requirements",
    "pre-installation requirements",
    "installation requirements",
    "installation requirement",
    "facility requirements",
    "facility requirement",
    "site requirements",
    "site requirement",
    "product specifications",
    "product specification",
    "technical specifications",
    "technical specification",
    "system specifications",
    "system specification",
    "machine specifications",
    "machine specification",
    "system data sheet",
    "system datasheet",
    "technical data sheet",
    "technical datasheet",
    "technical data",
    "installation manual",
    "operator's manual",
    "operators manual",
    "operator manual",
    "operating manual",
    "user's manual",
    "users manual",
    "user manual",
    "service manual",
    "owner's manual",
    "owners manual",
    "reference manual",
    "pre-installation guide",
    "site preparation guide",
    "installation guide",
    "user's guide",
    "user guide",
    "dimensional drawing",
    "installation drawing",
    "outline drawing",
    "ga drawing",
    "data sheet",
    "datasheet",
    "spec sheet",
    "cut sheet",
    "specifications",
    "specification",
    "catalogue",
    "catalog",
    "brochure",
    "nameplate",
    "manual",
)
_DOC_KIND_RE = re.compile(
    r"\b(?:" + "|".join(re.escape(p) for p in _DOC_KIND_PHRASES) + r")\b",
    re.IGNORECASE,
)

_RAW_URL_RE = re.compile(r"https?://[^\s,;<>\"']+", re.IGNORECASE)
_URL_LOCALE_SEG_RE = re.compile(
    r"^(?:[a-z]{2}[-_][a-z]{2}|en|us|uk|gb|de|fr|es|it|pt|nl|sv|no|da|fi|pl|cs|ja|ko|zh|ru)$",
    re.IGNORECASE,
)
_URL_NON_DOC_SECTIONS = frozenset({
    "about", "about-us", "aboutus", "blog", "career", "careers", "company", "contact",
    "contact-us", "contactus", "cookie-policy", "cookies", "events", "imprint", "investor",
    "investors", "jobs", "legal", "login", "news", "newsroom", "press", "privacy",
    "privacy-policy", "search", "signin", "signup", "terms", "terms-of-service", "terms-of-use",
})
_URL_GENERIC_LANDING_LEAVES = _URL_NON_DOC_SECTIONS | frozenset({
    "2d", "3d", "3d-printers", "3d-printing", "additive-manufacturing", "all", "catalog",
    "catalogue", "categories", "category", "datasheets", "default", "docs", "documentation",
    "downloads", "equipment", "hardware", "home", "index", "industrial-3d-printing", "library",
    "machines", "main", "manuals", "metal", "overview", "polymer", "printers", "product",
    "products", "resources", "services", "software", "solutions", "specs", "specifications",
    "support", "systems",
})
_URL_DOC_COLLECTION_SEGS = frozenset({
    "datasheet", "datasheets", "document", "documents", "manual", "manuals", "publication",
    "publications", "spec", "specification", "specifications", "specs", "techdocs",
})
_URL_DOC_QUERY_KEYS = frozenset({
    "asset", "assetid", "cat", "catalog", "catno", "doc", "docid", "document", "documentid",
    "download", "drawing", "dwg", "file", "fileid", "filename", "id", "item", "itemid",
    "manual", "model", "modelid", "part", "partno", "partnumber", "pdf", "pn", "product",
    "productid", "pub", "pubid", "publication", "serial", "sheet", "sku", "spec", "specid",
})
_URL_NON_ID_DIGITS_RE = re.compile(
    r"(?<![A-Za-z0-9])(?:(?:19|20)\d\d|[234][dD])(?![A-Za-z0-9])"
)
_URL_DOC_EXTS = frozenset({
    ".pdf", ".doc", ".docx", ".xls", ".xlsx", ".dwg", ".dxf", ".png", ".jpg", ".jpeg", ".tif", ".tiff",
})

_UNKNOWN_PLACEHOLDER_WORDS = frozenset({
    "anon", "anonymous", "blank", "ditto", "missing", "n/a", "na", "nil", "none", "null",
    "pending", "same", "tba", "tbd", "todo", "unattributed", "unconfirmed", "undetermined",
    "unidentified", "unk", "unknown", "unnamed", "unrecorded", "unspecified", "xx", "xxx",
})

_FILE_RE = re.compile(
    r"\b([A-Za-z0-9][A-Za-z0-9._-]{2,})\.(pdf|png|jpg|jpeg|tif|tiff|doc|docx|xls|xlsx|htm|html|dwg|dxf)\b",
    re.IGNORECASE,
)
_PREFIXED_ID_RE = re.compile(
    r"\b(?:"
    r"(?:doc(?:ument)?|pub(?:lication)?|cat(?:alog|alogue)?|dwg|drawing|bulletin|form|lit(?:erature)?)\b\.?"
    r"(?:\s*(?:no\b\.?|number\b|#))?"
    r"|(?:part|item|serial)\b\.?\s*(?:no\b\.?|number\b|#)"
    r"|p/n|s/n"
    r")(?:(?<=\.)\s*|\s*[:#]\s*|\s+)"
    r"[A-Za-z0-9][A-Za-z0-9._/-]*\d[A-Za-z0-9._/-]*\b",
    re.IGNORECASE,
)
# Requires a word boundary after rev/ed/ver (so "reviewed", "verbal", "edge" never match) and either a
# digit-bearing code/year (e.g. Rev. 04, rev. 2024-04, ed. 2023, ver. 2.1) or a 1-2 uppercase letter code (Rev. B).
_REV_RE = re.compile(
    r"\b(?:rev(?:ision)?|ed(?:ition)?|ver(?:sion)?)\b\.?(?:(?<=\.)\s*|\s+)[:#]?\s*"
    r"(?:[A-Za-z0-9._-]*\d[A-Za-z0-9._-]*|(?!(?-i:NA|TB|NO)\b)(?-i:[A-Z]{1,2})(?![./][A-Za-z]))\b",
    re.IGNORECASE,
)
_UNDERSCORE_DOC_ID_RE = re.compile(
    r"\b(?=[A-Za-z0-9_-]{7,}\b)(?=[A-Za-z0-9_-]*[A-Za-z])(?=[A-Za-z0-9_-]*\d)"
    r"[A-Za-z0-9]+_[A-Za-z0-9_-]+\b"
)
# Standalone hyphenated technical document IDs: 4+ hyphenated segments (Q-7000-0000-00-Z), or 2+ segments
# carrying either a 5+ digit run (Q10-00000, DOC-00000, 900000-00-Z), an alphanumeric prefix + 4+ digit segment
# (Q10-0000), or two 4+ digit segments. Short model codes such as Q-000-ZZ, QZ-000-ZZ, Q00-000, QZX-0000 do not match.
_STANDALONE_HYPHEN_DOC_ID_RE = re.compile(
    r"\b(?=[A-Za-z0-9-]{7,}\b)(?=[A-Za-z0-9-]*[A-Za-z])(?=[A-Za-z0-9-]*\d)"
    r"(?:"
    r"[A-Za-z0-9]+(?:-[A-Za-z0-9]+){3,}"
    r"|(?=[A-Za-z0-9-]*\d{5})[A-Za-z0-9]+(?:-[A-Za-z0-9]+)+"
    r"|[A-Za-z]+\d+-\d{4,}[A-Za-z0-9-]*"
    r"|[A-Za-z0-9-]*\d{4,}-\d{4,}[A-Za-z0-9-]*"
    r")\b"
)

# Physical dimensions, ratings, and foot/inch mark notations in prose or parentheses: attached and
# space-separated units are stripped, exempting only a single digit followed immediately by uppercase
# L or M (such as "Mark 7L" or "3M").
_PHYS_DIM_RE = re.compile(
    r"(?:"
    r"\b\d[\d,.]*\s*(?:'|’|′|ft\.?)\s*-?\s*\d[\d,.]*(?:\s+\d+/\d+)?\s*(?:\"|”|″|''|in\.?)"
    r"|\b\d+/\d+\s*(?:\"|”|″|''|in\.?\b|inch(?:es)?\b)"
    r"|\b\d[\d,.]*(?:\s+\d+/\d+)?(?:\s*(?:\"|”|″|''|'|’|′))?"
    r"(?:\s*(?:[x×/–-]|by)\s*\d[\d,.]*(?:\s+\d+/\d+)?(?:\s*(?:\"|”|″|''|'|’|′))?)*\s*(?:\"|”|″|''|'|’|′)"
    r"|(?:[±~]\s*)?\b(?!\d(?-i:[LM])\b)\d[\d,.]*(?:\s*(?:[x×/–-]|by)\s*\d[\d,.]*)*\s*"
    r"(?:mm|cm|(?-i:m)|(?<=\s)m|in\.?|inch(?:es)?|ft\.?|foot|feet|yds?|SF|lbs?|oz|kg|mg|(?<=\s)g|tons?"
    r"|VAC|VDC|mV|kV|V|AAC|ADC|mA|kA|A|kVA|VA|mW|kW|MW|W|kHz|MHz|GHz|Hz"
    r"|psig|psia|psi|mbar|bar|kPa|MPa|GPa|Pa|kN|N|HP|CFM|SCFM|ACFM|GPM|LPM|SLPM"
    r"|BTU(?:/hr?)?|RPM|dBA?|gal|mL|L|-?ph(?:ase)?|°\s*[CFK]?|deg\.?\s*[CFK]?|%)"
    r")(?![A-Za-z0-9]|-[A-Za-z])"
    r"(?:\s+(?:standard|installation\s+space))?",
    re.IGNORECASE,
)
_DOC_INTERNAL_LOC_RE = re.compile(
    r"\b(?:pp\.?|p\.|pages?|sec(?:tion)?s?\.?|ch(?:ap(?:ter)?)?s?\.?|fig(?:ure)?s?\.?|tbl\.?|tables?)"
    r"\s*\d[\d.,–-]*\b",
    re.IGNORECASE,
)
_CITATION_DATE_RE = re.compile(
    r"\b(?:"
    r"(?:19|20)\d\d[-/](?:0?[1-9]|1[0-2])[-/](?:0?[1-9]|[12]\d|3[01])"
    r"|(?:0?[1-9]|1[0-2])/(?:0?[1-9]|[12]\d|3[01])/(?:19|20)\d\d"
    r"|(?:0?[1-9]|[12]\d|3[01])\s+"
    r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|"
    r"Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\.?\s+(?:19|20)\d\d"
    r"|(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|"
    r"Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\.?\s+"
    r"(?:0?[1-9]|[12]\d|3[01]),?\s+(?:19|20)\d\d"
    r"|(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|"
    r"Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\.?,?\s+(?:19|20)\d\d"
    r"|(?:19|20)\d\d[-/](?:0[1-9]|1[0-2])(?![-/\d])"
    r"|(?:0?[1-9]|1[0-2])/(?:19|20)\d\d"
    r")\b",
    re.IGNORECASE,
)
_CITATION_ACCESS_YEAR_OR_PLACEHOLDER_RE = re.compile(
    r"\b(?:accessed|retrieved|read|viewed|checked|downloaded|printed|published|issued|released|"
    r"revised|modified|created|archived|compiled|effective|dated|updated|entered|logged|copyright)"
    r"\s*(?:(?:on|in|as\s+of)\s*)?:?\s*(?:19|20)\d\d(?:[-/](?:0?[1-9]|1[0-2]))?(?![-/\d])\b"
    r"|©\s*(?:19|20)\d\d\b"
    r"|\b(?:N/A|T\.B\.D\.?|T\.B\.A\.?|N\.A\.?)(?![A-Za-z0-9])",
    re.IGNORECASE,
)

_MODEL_PREFIX_WORDS = frozenset({"model", "series", "type", "mark", "mk"})
_CORPORATE_WORDS = frozenset({
    "ag", "america", "bv", "co", "company", "corp", "corporation", "engineering", "gmbh", "group",
    "holdings", "inc", "incorporated", "industries", "instruments", "international", "limited",
    "llc", "llp", "lp", "ltd", "nv", "plc", "sa", "sas", "scientific", "solutions",
    "technologies", "technology", "usa",
})
_GENERIC_EQUIP_WORDS = frozenset({
    # stopwords and connectors
    "a", "an", "and", "as", "at", "by", "citing", "for", "from", "in", "into", "of", "on", "or",
    "per", "see", "the", "to", "via", "with",
    # citation, read-date, month, and document words
    "accessed", "apr", "april", "archived", "aug", "august", "brochure", "catalog", "catalogue",
    "checked", "compiled", "copyright", "created", "cut", "data", "datasheet", "dated", "dec",
    "december", "doc", "docs", "document", "documents", "downloaded", "drawing", "drawings", "dwg",
    "ed", "edition", "effective", "entered", "exact", "facility", "facilities", "feb", "february",
    "file", "form", "guide", "id", "image", "info", "information", "installation", "issued", "item",
    "items", "jan", "january", "jul", "july", "jun", "june", "label", "lit", "literature", "logged",
    "manual", "mar", "march", "may", "model", "models", "modified", "nameplate", "no", "note",
    "notes", "nov", "november", "number", "oct", "october", "operating", "operator", "operators",
    "owner", "owners", "page", "pages", "part", "pdf", "photo", "photos", "plan", "plate", "pn",
    "por", "pre", "preparation", "printed", "product", "products", "pub", "publication",
    "published", "read", "record", "ref", "reference", "released", "requirement", "requirements",
    "retrieved", "rev", "reviewed", "revised", "revision", "scan", "sec", "section", "sep", "sept",
    "september", "serial", "series", "service", "sheet", "sheets", "site", "sn", "source",
    "sources", "spec", "specification", "specifications", "specs", "tag", "tbd", "technical",
    "type", "unknown", "updated", "url", "user", "users", "variant", "ver", "verbal", "version",
    "viewed", "vol", "volume",
    # generic technology, equipment, room, and utility words
    "2d", "3d", "accessories", "accessory", "additive", "air", "arm", "assembly", "auto",
    "automatic", "balance", "base", "bath", "bench", "benchtop", "bin", "bins", "blast", "blaster",
    "booth", "box", "cabinet", "cabinets", "cart", "chamber", "chemical", "chest", "chiller",
    "cleaner", "collector", "column", "commercial", "compact", "compressor", "computer", "console",
    "controller", "cooling", "crane", "cutter", "cutting", "cylinder", "cylinders", "deburring",
    "desk", "desktop", "device", "digital", "dispenser", "display", "door", "double", "draft",
    "drain", "drill", "drum", "drums", "dry", "dryer", "drying", "duct", "dust", "edge",
    "electric", "electrical", "electromechanical", "emergency", "enclosure", "equipment",
    "exhaust", "extractor", "eyewash", "fan", "fdm", "feeder", "filter", "filtration", "fixture",
    "flammable", "flammables", "floor", "frame", "freezer", "fume", "furnace", "gas", "grinder",
    "grinding", "hand", "hardware", "heater", "heating", "heavy", "high", "hoist", "hood",
    "horizontal", "hydraulic", "industrial", "instrument", "interim", "lab", "laboratory",
    "large", "laser", "lathe", "light", "load", "locker", "lpbf", "machine", "machines",
    "machining", "main", "manufacturing", "medium", "metal", "metallography", "meter",
    "microscope", "mill", "milling", "mini", "mobile", "module", "monitor", "mount", "mounted",
    "network", "nitrogen", "optical", "oven", "overhead", "pack", "pallet", "panel", "panels",
    "parts", "pedestal", "personal", "plumbed", "pneumatic", "polisher", "polishing", "polyjet",
    "portable", "powder", "power", "precision", "press", "printer", "printers", "printing",
    "process", "processing", "projet", "pump", "purifier", "rack", "recirculating", "refrigerator",
    "regulator", "resin", "robot", "robotic", "roll", "roller", "room", "rotary", "router",
    "safety", "saw", "scale", "scanner", "scope", "screen", "self", "sensor", "separator",
    "server", "shelf", "shelving", "shower", "sieve", "sieving", "single", "sink", "sla", "sls",
    "small", "soft", "solvent", "sonic", "spinner", "stand", "standalone", "standard", "station",
    "steel", "storage", "structure", "suite", "supply", "support", "surface", "system", "systems",
    "table", "tables", "tank", "tanks", "test", "tester", "testing", "thermal", "tool", "tooling",
    "tools", "tower", "transformer", "tray", "trolley", "tube", "tumbler", "ultrasonic", "unit",
    "units", "universal", "utility", "vacuum", "valve", "vent", "ventilation", "vertical", "vise",
    "wall", "wash", "washer", "washing", "water", "waterjet", "welder", "welding", "wet", "wire",
    "wood", "work", "workbench", "workstation", "worktable",
})
_TOKEN_RE = re.compile(r"[A-Za-z0-9]+(?:[.&'-][A-Za-z0-9]+)*")


def _norm_placeholder_key(text):
    return re.sub(r"[\s.]", "", (text or "").strip().lower())


def _clean_url_token(raw_url):
    url = raw_url.rstrip(".,;:")
    while url.endswith(")") and url.count(")") > url.count("("):
        url = url[:-1].rstrip(".,;:")
    return url


def _url_seg_base(seg):
    low = seg.lower()
    stem, ext = os.path.splitext(low)
    return stem if ext in (".html", ".htm", ".php", ".aspx", ".jsp") else low


def _has_doc_query_locator(unquoted_query, excluded):
    for k, v in urllib.parse.parse_qsl(unquoted_query, keep_blank_values=False):
        k_low = k.strip().lower()
        if not k_low or k_low.startswith(("utm_", "mc_", "pk_", "hsa_", "ga_", "_")):
            continue
        k_norm = re.sub(r"[-_]", "", k_low)
        v_clean = v.strip()
        if not v_clean or _norm_placeholder_key(v_clean) in _UNKNOWN_PLACEHOLDER_WORDS:
            continue
        v_leaf = v_clean.split("/")[-1].lower()
        if v_leaf in excluded:
            continue
        v_stem, v_ext = os.path.splitext(v_leaf)
        if v_ext in _URL_DOC_EXTS and len(v_stem) >= 2 and _norm_placeholder_key(v_stem) not in _UNKNOWN_PLACEHOLDER_WORDS:
            return True
        if k_norm in _URL_DOC_QUERY_KEYS:
            stripped_v = _URL_NON_ID_DIGITS_RE.sub("", v_clean)
            if any(c.isdigit() for c in stripped_v):
                return True
            if len(v_clean) >= 4 and re.match(r"^[A-Za-z]+[-_][A-Za-z0-9_-]+$", v_clean):
                if v_clean.lower() not in _URL_GENERIC_LANDING_LEAVES:
                    return True
    return False


def _is_valid_doc_url(url, excluded):
    """Return True when `url` is a direct document/product locator rather than a bare homepage or excluded summary."""
    try:
        parsed = urllib.parse.urlsplit(url)
    except ValueError:
        return False
    if parsed.scheme.lower() not in ("http", "https"):
        return False
    host = (parsed.hostname or "").lower()
    if not host or "." not in host:
        return False

    unquoted_path = urllib.parse.unquote(parsed.path or "")
    unquoted_query = urllib.parse.unquote(parsed.query or "")
    unquoted_fragment = urllib.parse.unquote(parsed.fragment or "")
    raw_segments = [seg for seg in unquoted_path.split("/") if seg]

    # Reject any URL whose path, query, or fragment names an excluded intake summary file.
    lowered_full = (unquoted_path + "?" + unquoted_query + "#" + unquoted_fragment).lower()
    for ex in excluded:
        if any(seg.lower() == ex for seg in raw_segments) or ex in lowered_full:
            return False

    has_query_doc = _has_doc_query_locator(unquoted_query, excluded)

    segments = list(raw_segments)
    while segments and _URL_LOCALE_SEG_RE.match(segments[0]):
        segments.pop(0)
    if not segments:
        return has_query_doc

    leaf = segments[-1].lower()
    stem, ext = os.path.splitext(leaf)
    if ext in _URL_DOC_EXTS and len(stem) >= 2 and _norm_placeholder_key(stem) not in _UNKNOWN_PLACEHOLDER_WORDS:
        return True

    if any(_url_seg_base(seg) in _URL_NON_DOC_SECTIONS for seg in segments):
        return has_query_doc

    leaf_base = _url_seg_base(leaf)
    if leaf_base in _URL_GENERIC_LANDING_LEAVES or _norm_placeholder_key(leaf_base) in _UNKNOWN_PLACEHOLDER_WORDS:
        return has_query_doc

    for seg in segments:
        stripped_seg = _URL_NON_ID_DIGITS_RE.sub("", seg)
        if any(c.isdigit() for c in stripped_seg):
            return True

    if any(_url_seg_base(seg) in _URL_DOC_COLLECTION_SEGS for seg in segments[:-1]) and len(leaf_base) >= 3:
        return True

    return has_query_doc


def _strip_phys_dims(text):
    """Strip physical dimensions and ratings while preserving quoted model names such as '\"Model 12\"'."""
    def _repl(m):
        matched = m.group(0)
        prefix = text[:m.start()]
        if matched.endswith('"') and not matched.endswith("''") and prefix.count('"') % 2 == 1:
            return matched
        if matched.endswith("”") and prefix.count("“") > prefix.count("”"):
            return matched
        return " "

    return _PHYS_DIM_RE.sub(_repl, text)


def _record_clause_re(record_name):
    """A citation of the record by name, with the section and row numbers that follow it."""
    return re.compile(
        r"\b" + r"\s+".join(re.escape(w) for w in record_name.split())
        + r"\b(?:\s*,\s*sources)?(?:\s*§\d+(?:\.\d+)*)?(?:\s*#\d+)?",
        re.IGNORECASE,
    )


def _intake_file_re(intake_files):
    """A file name with one of the intake files' extensions, or None when none of them has one."""
    extensions = dict.fromkeys(os.path.splitext(f)[1][1:].lower() for f in intake_files)
    extensions.pop("", None)
    if not extensions:
        return None
    return re.compile(
        r"\b[A-Za-z0-9][A-Za-z0-9._-]*\.(?:%s)\b" % "|".join(re.escape(e) for e in extensions),
        re.IGNORECASE,
    )


def _can_be_excluded(name):
    """Whether every check that reads a file name takes `name` whole, so that it can tell it is excluded."""
    # An extension with a mark in it (`md-bak`) would let another (`md`) cut the name short, by the list's order.
    if not re.fullmatch(r"\.\w+", os.path.splitext(name)[1]):
        return False
    attached = _intake_file_re((name,))
    if not (attached and attached.fullmatch(name)):
        return False
    # Not `_FILE_RE`: where that is used, the whole name has been stripped first.
    return all(m.group(0) == name for m in _FAC_DRAWING_FILE_RE.finditer(name))


def _strip_intake_summaries(text, rules):
    excluded = frozenset(f.lower() for f in rules.intake_files)

    def _keep_non_intake(m):
        full = m.group(0)
        return " " if full.lower() in excluded else full

    attached = _intake_file_re(rules.intake_files)
    if attached:
        text = attached.sub(_keep_non_intake, text)
    text = _record_clause_re(rules.record_name).sub(" ", text)
    text = _strip_phys_dims(text)
    return text


def check_manufacturer_doc(source, rules):
    """Validate an equipment or manufactured-unit spec source.

    Returns None when `source` names a document kind, a retrievable document locator,
    and both maker and credible model; otherwise returns a short failure reason.
    """
    text = (source or "").strip()
    if not text:
        return "empty source"
    if not _DOC_KIND_RE.search(text):
        return "missing document kind (e.g. data sheet, spec sheet, manual, site requirements, catalog, nameplate)"

    excluded = frozenset(f.lower() for f in rules.intake_files)
    locators = []

    # Classify and strip full URLs first so excluded filenames inside URLs cannot leave behind a URL prefix
    # and URL domains/paths cannot leak into file or maker/model matching.
    def _handle_url(m):
        raw = m.group(0)
        cleaned_url = _clean_url_token(raw)
        trailing = raw[len(cleaned_url):]
        if _is_valid_doc_url(cleaned_url, excluded):
            locators.append(cleaned_url)
        return " " + trailing

    without_urls = _RAW_URL_RE.sub(_handle_url, text)
    remainder = _strip_intake_summaries(without_urls, rules)

    for m in list(_FILE_RE.finditer(remainder)):
        # A file named for a placeholder (TBD.pdf, unknown.pdf) cannot be found again, as in a URL's leaf.
        if m.group(0).lower() not in excluded and _norm_placeholder_key(m.group(1)) not in _UNKNOWN_PLACEHOLDER_WORDS:
            locators.append(m.group(0))
    remainder = _FILE_RE.sub(" ", remainder)

    def _collect_and_strip(pattern):
        nonlocal remainder
        matches = list(pattern.finditer(remainder))
        for m in matches:
            locators.append(m.group(0))
        if matches:
            remainder = pattern.sub(" ", remainder)

    _collect_and_strip(_PREFIXED_ID_RE)
    _collect_and_strip(_REV_RE)
    _collect_and_strip(_UNDERSCORE_DOC_ID_RE)

    # Consume a standalone hyphenated technical document ID when no explicit locator was already given
    # (or consume at most one when multiple exist so hyphenated model codes stay available).
    if not locators:
        hyphen_matches = list(_STANDALONE_HYPHEN_DOC_ID_RE.finditer(remainder))
        if hyphen_matches:
            m_doc = hyphen_matches[-1]
            locators.append(m_doc.group(0))
            remainder = remainder[:m_doc.start()] + " " + remainder[m_doc.end():]

    if not locators:
        return "missing retrievable document locator (file name, document/part/catalog/serial ID, revision, or URL)"

    remainder = _DOC_KIND_RE.sub(" ", remainder)
    remainder = _CITATION_DATE_RE.sub(" ", remainder)
    remainder = _CITATION_ACCESS_YEAR_OR_PLACEHOLDER_RE.sub(" ", remainder)
    remainder = _DOC_INTERNAL_LOC_RE.sub(" ", remainder)
    raw_tokens = _TOKEN_RE.findall(remainder)

    candidates = []
    for i, tok in enumerate(raw_tokens):
        prev = raw_tokens[i - 1].lower() if i > 0 else ""
        nxt = raw_tokens[i + 1].lower() if i + 1 < len(raw_tokens) else ""
        after_model_kw = prev in _MODEL_PREFIX_WORDS
        low = tok.lower().strip(".")
        norm_key = _norm_placeholder_key(tok)
        if (
            not low
            or low in _CORPORATE_WORDS
            or norm_key in _UNKNOWN_PLACEHOLDER_WORDS
            or low.startswith(("tbd", "tba"))
        ):
            continue
        is_3d_systems = low == "3d" and nxt == "systems" and not after_model_kw
        if low in _GENERIC_EQUIP_WORDS and not is_3d_systems:
            continue
        if len(tok) == 1 and not (tok.isdigit() or tok.isupper()):
            continue
        candidates.append((i, tok, after_model_kw, is_3d_systems))

    makers = [
        (i, tok)
        for i, tok, after_model_kw, is_3d_systems in candidates
        if not after_model_kw
        and (
            is_3d_systems
            or tok.upper() == "3M"
            or (
                len(tok) >= 2
                and not any(c.isdigit() for c in tok)
                and any(c.isupper() for c in tok)
            )
        )
    ]
    models = []
    for i, tok, after_model_kw, is_3d_systems in candidates:
        if is_3d_systems or tok.upper() in ("2D", "3D", "3M"):
            continue
        has_digit = any(c.isdigit() for c in tok)
        has_internal_upper = bool(re.search(r"[a-z][A-Z]", tok))
        if has_digit or after_model_kw or has_internal_upper:
            models.append((i, tok, has_digit or after_model_kw))

    has_pair = any(
        mi != mdi and (strong_model or mi < mdi)
        for mi, _ in makers
        for mdi, _, strong_model in models
    )
    if has_pair:
        return None
    if not makers and not models:
        return "missing maker and model"
    if not makers:
        return "missing maker"
    return "missing model"


_FAC_NEGATED_KW_RE = re.compile(r"\b(?:no|without)\s+$", re.IGNORECASE)
_FAC_PREFIXED_DRAWING_RE = re.compile(
    r"\b(?:"
    r"(?:drawing|dwg|sheet)\s*(?:no\b\.?|number\b|#)?\s*[:#]?\s*([A-Za-z0-9][A-Za-z0-9._/-]*\d[A-Za-z0-9._/-]*)"
    r"|plan\s+(?:(?:no\b\.?|number\b|#)\s*[:#]?\s*([A-Za-z0-9][A-Za-z0-9._/-]*\d[A-Za-z0-9._/-]*)"
    r"|([A-Za-z]{1,4}[-.]?\d[A-Za-z0-9._/-]*))"
    r")\b",
    re.IGNORECASE,
)
# Discipline sheet numbers (e.g. A-900, M-700, E9.09, FP-900); 3-4 digits or a decimal sheet
# avoids mistaking a 2-digit row id of a register for a sheet designator.
_FAC_SHEET_CODE_RE = re.compile(r"\b([A-Z]{1,3}(?:[-.]?\d{3,4}(?:\.\d+)?|\d{1,2}\.\d{1,3}))\b")
_FAC_DRAWING_FILE_RE = re.compile(
    r"\b([A-Za-z0-9][A-Za-z0-9._-]{2,})\.(?:pdf|dwg|dxf|tif|tiff|png|jpg|jpeg)\b",
    re.IGNORECASE,
)
_FAC_DETAIL_RE = re.compile(
    r"\b(?:"
    r"(?:door|room|panel|opening|window|finish|ceiling|sprinkler|equipment|fixture|partition|wall|frame)"
    r"\s+(?:schedule|detail|section|elevation|callout)\b"
    r"(?:\s+(?:detail|item|line|row|mark|no\b\.?|number\b|#))?\s*[:#]?\s*([A-Za-z0-9][A-Za-z0-9._-]*)"
    r"|schedule\b(?:\s+(?:item|line|row|mark|no\b\.?|number\b|#))?\s*[:#]?\s*([A-Za-z0-9][A-Za-z0-9._-]*)"
    r"|(?:detail|section|elevation|callout|grid\s+line|gridline|grid|column\s+line|wall\s+type|partition\s+type|"
    r"door\s+mark|room\s+mark|keynote|note)\b"
    r"(?:\s+(?:no\b\.?|number\b|#))?\s*[:#]?\s*([A-Za-z0-9][A-Za-z0-9._-]*)"
    r")(?![./][A-Za-z](?![A-Za-z0-9._-]))",
    re.IGNORECASE,
)
_FAC_ROMAN_RE = re.compile(r"^(?:II|III|IV|VI|VII|VIII|IX|XI|XII)$")
_FAC_PAIRED_MARK_RE = re.compile(r"^[A-Z]{1,2}-[A-Z]{1,2}$")
_FAC_BAD_2LETTER_MARKS = frozenset({
    "AM", "AN", "AS", "AT", "BY", "DO", "GO", "IF", "IN", "IS", "NA", "NO", "OF", "OK", "ON",
    "OR", "PM", "SO", "TB", "TO", "UP",
})


def _is_valid_fac_detail_id(raw_tok):
    """Return True when `raw_tok` looks like an actual detail/schedule/section/mark identifier."""
    clean = (raw_tok or "").strip(".")
    if not clean:
        return False
    low = clean.lower()
    if _norm_placeholder_key(clean) in _UNKNOWN_PLACEHOLDER_WORDS or low.startswith(("tbd", "tba")):
        return False
    if any(c.isdigit() for c in clean):
        if _ISO_DATE_CANDIDATE_RE.fullmatch(clean):
            return False
        return True
    # Digitless architectural marks must be short uppercase designators (e.g. A, C, B-B, II), never lowercase prose.
    if "." in clean or "_" in clean:
        return False
    if len(clean) == 1 and clean.isupper():
        return True
    if len(clean) == 2 and clean.isupper() and clean not in _FAC_BAD_2LETTER_MARKS:
        return True
    if _FAC_PAIRED_MARK_RE.match(clean) or _FAC_ROMAN_RE.match(clean):
        return True
    return False


def _authority_re(drawing_authority):
    return re.compile(r"\b" + re.escape(drawing_authority.lower()) + r"\b", re.IGNORECASE)


def _non_sheet_id_re(non_sheet_ids):
    return re.compile("^(?:%s)$" % non_sheet_ids, re.IGNORECASE)


def check_facilities_drawing(source, rules):
    """Validate an opening, fixed building feature, or building-placement spec source.

    Rejects the scaled floor-plan files and requires the drawing authority plus distinct identifiable
    drawing/sheet and detail locators.
    """
    text = (source or "").strip()
    if not text:
        return "empty source"
    low = text.lower()
    for fname in rules.scaled_plan_files:
        if fname.lower() in low:
            return "cites the ±%s %% scaled intake floor-plan excerpt (%s) rather than a %s drawing" % (
                "%g" % (rules.scale * 100), fname, rules.drawing_authority
            )
    if not _authority_re(rules.drawing_authority).search(text):
        return "missing %s authority" % rules.drawing_authority

    excluded = frozenset(f.lower() for f in rules.intake_files)
    non_sheet_id = _non_sheet_id_re(rules.non_sheet_ids)
    drawing_spans = []
    for m in _FAC_DRAWING_FILE_RE.finditer(text):
        full_file = m.group(0).lower()
        stem_key = _norm_placeholder_key(m.group(1))
        if full_file not in excluded and stem_key not in _UNKNOWN_PLACEHOLDER_WORDS:
            drawing_spans.append((m.span(), full_file))
    # Where nothing is a drawing or sheet number: an excluded file's name, and an id the caller says is none.
    attached = _intake_file_re(rules.intake_files)
    file_spans = [m.span() for m in attached.finditer(text) if m.group(0).lower() in excluded] if attached else []
    refused_spans = list(file_spans)

    def _refused(span, spans):
        return any(start <= span[0] and span[1] <= end for start, end in spans)

    for m in _FAC_PREFIXED_DRAWING_RE.finditer(text):
        if _FAC_NEGATED_KW_RE.search(text[:m.start()]):
            continue
        sheet_id = next(g for g in m.groups() if g is not None)
        if non_sheet_id.match(sheet_id):
            refused_spans.append(m.span(m.lastindex))
        elif (
            not _refused(m.span(m.lastindex), refused_spans)
            and not _ISO_DATE_CANDIDATE_RE.fullmatch(sheet_id)
            and _norm_placeholder_key(sheet_id) not in _UNKNOWN_PLACEHOLDER_WORDS
            and not sheet_id.lower().startswith(("tbd", "tba"))
        ):
            drawing_spans.append((m.span(), sheet_id.lower()))
    for m in _FAC_SHEET_CODE_RE.finditer(text):
        # Wholly inside only: a code run on from its keyword starts before the id, and counts as it did.
        if _refused(m.span(), refused_spans):
            continue
        drawing_spans.append((m.span(), m.group(1).lower()))

    detail_spans = []
    for m in _FAC_DETAIL_RE.finditer(text):
        if _FAC_NEGATED_KW_RE.search(text[:m.start()]):
            continue
        raw_detail_id = m.group(m.lastindex)
        # The id takes the marks written after it with it, which are no part of an excluded file's name.
        id_span = (m.start(m.lastindex), m.start(m.lastindex) + len(raw_detail_id.rstrip("._-")))
        if not _refused(id_span, file_spans) and _is_valid_fac_detail_id(raw_detail_id):
            detail_spans.append((m.span(), raw_detail_id.strip(".").lower()))

    if not drawing_spans:
        return "missing identifiable drawing or sheet identifier"
    if not detail_spans:
        return "missing specific detail, schedule, section, or callout"

    has_distinct = any(
        (s_end <= d_start or d_end <= s_start) and d_id != s_id
        for (s_start, s_end), s_id in drawing_spans
        for (d_start, d_end), d_id in detail_spans
    )
    if not has_distinct:
        return "drawing/sheet identifier and detail must be distinct locators"
    return None


_ISO_DATE_CANDIDATE_RE = re.compile(r"(?<!\d)(\d{4})-(\d{1,2})-(\d{1,2})(?!\d)")


_MONTHS = {
    "jan": 1, "january": 1,
    "feb": 2, "february": 2,
    "mar": 3, "march": 3,
    "apr": 4, "april": 4,
    "may": 5,
    "jun": 6, "june": 6,
    "jul": 7, "july": 7,
    "aug": 8, "august": 8,
    "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "october": 10,
    "nov": 11, "november": 11,
    "dec": 12, "december": 12,
}
_DMY_DATE_CANDIDATE_RE = re.compile(
    r"(?<!\d)(\d{1,2})\s+"
    r"(Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|"
    r"Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\.?\s+"
    r"(\d{4})(?!\d)",
    re.IGNORECASE,
)
_MDY_DATE_CANDIDATE_RE = re.compile(
    r"\b(Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|"
    r"Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\.?\s+"
    r"(\d{1,2}),?\s+(\d{4})(?!\d)",
    re.IGNORECASE,
)
_KNOWN_FILE_EXTS = frozenset({
    "3mf", "7z", "avi", "bak", "blend", "bmp", "csv", "dat", "doc", "docx", "dwg", "dxf",
    "fcstd", "gif", "glb", "gltf", "gz", "heic", "htm", "html", "ifc", "iges", "igs", "jpeg",
    "jpg", "json", "jsonl", "log", "md", "mov", "mp4", "obj", "ods", "odt", "pdf", "png",
    "ppt", "pptx", "rst", "rvt", "scad", "skp", "step", "stl", "stp", "svg", "tar", "tif",
    "tiff", "toml", "tsv", "txt", "webp", "xls", "xlsx", "xml", "yaml", "yml", "zip",
})
_FILENAME_CANDIDATE_RE = re.compile(
    r"\b(?P<stem>[A-Za-z0-9][A-Za-z0-9._-]*)\.(?P<ext>[A-Za-z0-9]{2,12})\b"
)
_FILE_PATH_RE = re.compile(
    r"(?:[A-Za-z]:|~|\.{1,2})/[A-Za-z0-9._/-]+"
    r"|(?<![A-Za-z0-9])/[A-Za-z0-9._-]+(?:/[A-Za-z0-9._-]+)+"
    r"|\b[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+){2,}\b"
    r"|\b(?=[^\s,;()]*[A-Za-z])[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]*(?:\d[A-Za-z0-9_.-]*|\.[A-Za-z0-9]{2,12})\b"
    r"|\b(?=[^\s,;()]*[A-Za-z])[A-Za-z0-9_.-]*\d[A-Za-z0-9_.-]*/[A-Za-z0-9_.-]+\b"
)
_NON_OBS_CLAUSE_WORD_RE = re.compile(
    r"\b(?:"
    r"not|never|unmeasured|calibrated|calibration|entered|entry|logged|transcribed|typed|added|"
    r"updated|edited|imported|committed|uploaded|filed|posted|copied|read|accessed|retrieved|"
    r"viewed|downloaded|reviewed|printed|published|expired|expires|due|planned|scheduled|expected"
    r"|to\s+be|will\s+be"
    r"|no\s+(?:date|measurement|record|tape)"
    r")\b",
    re.IGNORECASE,
)
_STANDALONE_DATE_CLAUSE_RE = re.compile(
    r"^\s*(?:(?:measured|taped|surveyed)\s+)?(?:on\s+)?<DATE_(\d+)>\s*\.?\s*$",
    re.IGNORECASE,
)
_METHOD_BEFORE_DATE_CLAUSE_RE = re.compile(
    r"^\s*(?:[A-Za-z0-9/+.-]+\s+){0,2}?"
    r"(?:tape(?:/laser)?|taped|taping|laser|disto|calipers?|ruler|rule|meter|measured|surveyed|"
    r"wheel|level|plumb|ultrasonic|gauge)(?:\s+on)?\s+<DATE_(\d+)>"
    r"(?:(?:\s*[.(]|\s+(?:by|observer\s*:|in|at|on|from|near|with|using|via|for|photo|photos)\b).*)?\s*$",
    re.IGNORECASE,
)
_METHOD_BY_BEFORE_DATE_CLAUSE_RE = re.compile(
    r"^\s*(?:[A-Za-z0-9/+.-]+\s+){0,2}?"
    r"(?:tape(?:/laser)?|taped|taping|laser|disto|calipers?|ruler|rule|meter|measured|surveyed|"
    r"wheel|level|plumb|ultrasonic|gauge)\s+by\s+[^,;|<>]+?\s+(?:on\s+)?<DATE_(\d+)>"
    r"(?:(?:\s*[.(]|\s+(?:in|at|on|from|near|with|using|via|for|photo|photos)\b).*)?\s*$",
    re.IGNORECASE,
)
_UNWRAP_DATE_PAREN_RE = re.compile(
    r"\(\s*((?:(?:measured|taped|surveyed)\s+)?(?:on\s+)?<DATE_\d+>)\s*\)",
    re.IGNORECASE,
)
_BOOKKEEPING_CLAUSE_RE = re.compile(
    r"^\s*(?:(?:data|value|row|note|record)\s+)?"
    r"(?:entered|logged|transcribed|typed|added|updated|edited|imported|committed|"
    r"uploaded|filed|posted|copied|reviewed|accessed|retrieved|viewed|downloaded|calibrated)\b",
    re.IGNORECASE,
)
_OBSERVER_COLON_RE = re.compile(r"\bobserver\s*:\s*(?P<cand>[^,;|]+)", re.IGNORECASE)
_BY_CLAUSE_RE = re.compile(r"^(?P<before>.*?)\bby\s+(?P<cand>[^,;|]+)$", re.IGNORECASE)
_ALLOWED_BEFORE_BY_WORD_RE = re.compile(
    r"^(?:tape|taped|taping|measure|measured|survey|surveyed|recorded|laser|disto|"
    r"caliper|calipers|ruler|rule|meter|wheel|plumb|level|ultrasonic|gauge|"
    r"steel|metal|cloth|fiberglass|digital|electronic|pocket|long|on)$",
    re.IGNORECASE,
)
_STOP_PLACEHOLDER_TOKEN_RE = re.compile(r"\s*<(?:DATE|META_DATE|URL|FILE)>.*$")
_TRAILING_PREP_CLAUSE_RE = re.compile(
    r"\s+\b(?:in|at|on|from|near|with|using|via|for|to|photo|photos)\b.*$",
    re.IGNORECASE,
)
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[^\W\d_]{3})\.\s+.*$")
_PAREN_GROUP_RE = re.compile(r"\(([^()]*)\)")
_METHOD_HINT_RE = re.compile(
    r"\b(?:tape|taped|taping|laser|disto|caliper|calipers|ruler|rule|meter|measured|"
    r"wheel|plumb|level|ultrasonic|gauge|survey)\b",
    re.IGNORECASE,
)
_LOWERCASE_BY_OBJECT_RE = re.compile(
    r"^(?:hand|eye|sight|(?:[a-z]+\s+)*(?:tape|laser|disto|caliper|calipers|ruler|rule|meter|"
    r"door|doors|wall|walls|corner|corners|jamb|jambs|panel|panels|hood|sink|drain|window|"
    r"opening|corridor|column|floor|ceiling|bench|table|cabinet|machine|printer|room))$",
)

_NAME_PARTICLES = frozenset({
    "af", "al", "av", "bin", "binti", "da", "das", "de", "dei", "del", "della", "den", "der",
    "des", "di", "do", "dos", "du", "e", "el", "het", "ibn", "la", "le", "les", "ten", "ter",
    "van", "von", "y", "zu", "zum", "zur",
})
_HONORIFIC_OR_SUFFIX_TOKENS = frozenset({"dr.", "jr.", "sr.", "st.", "ii", "iii", "iv"})
_BARE_ACRONYMS_OR_COMPASS = frozenset({
    "ADA", "AM", "ANSI", "ASME", "CAD", "CDT", "CFM", "CM", "CST", "CSV", "DWG",
    "EHS", "ETC", "FT", "GPM", "HVAC", "IBC", "IFC", "IN", "KG", "LB", "LBS", "LED", "MM",
    "NA", "NE", "NEC", "NFPA", "NW", "OSHA", "PDF", "PM", "POR", "PSI", "RPM", "SE", "SF",
    "SVG", "SW", "TBA", "TBD", "UTC", "VAC", "VDC",
})
_WHOLE_PHRASE_NON_OBSERVERS = frozenset({
    "anon", "anonymous", "anyone", "anybody", "approx", "approximate", "approximately", "blank",
    "blind", "caliper", "calipers", "ceiling", "cf", "checked", "clear", "closed", "confirmed",
    "corridor", "depth", "disto", "ditto", "door", "doors", "eg", "estimate", "estimated",
    "et al", "etal", "etc", "everyone", "exact", "eyewash", "feet", "floor", "foot", "height",
    "ie", "inch", "inches", "laser", "manual", "measure", "measured", "measurement", "meter",
    "missing", "n/a", "na", "nil", "no name", "no observer", "no one", "nobody", "nominal",
    "none", "not applicable", "not available", "not given", "not known", "not listed",
    "not noted", "not recorded", "null", "observer", "once", "one", "open", "opening", "other",
    "others", "outline", "overall", "panel", "pending", "photo", "photos", "recheck", "rechecked",
    "recorded", "redo", "room", "rough", "ruler", "same", "see above", "see below", "see note",
    "see notes", "self", "shower", "site", "somebody", "someone", "sprinkler", "staff", "stair",
    "stairs", "survey", "tape", "taped", "tba", "tbd", "team", "three", "thrice", "todo",
    "to be announced", "to be determined", "total", "twice", "two", "ultrasonic", "unattributed",
    "unconfirmed", "undetermined", "unidentified", "unk", "unknown", "unnamed", "unrecorded",
    "unspecified", "user", "verified", "visit", "vs", "wheel", "width",
})
_PLACEHOLDER_PHRASE_RE = re.compile(
    r"^(?:no|not)\s+(?:name|named|observer|one|person|record|recorded|known|noted|listed|"
    r"given|available|applicable|specified|confirmed|sure|idea|data|info)\b"
    r"|^the\s+"
    r"|(?-i:^(?:a|an)\s+[a-z])"
    r"|\b(?:tbd|tba|unknown|unrecorded|unnamed|anonymous|pending|unspecified|unattributed)\b",
    re.IGNORECASE,
)
# Applied ONLY when the entire candidate phrase has zero uppercase letters (e.g. "inner faces", "doors open").
# Never contains given names or surnames like max, west, east, north, south, hall, an.
_LOWERCASE_ONLY_NOTE_WORDS = frozenset({
    "active", "aisle", "approx", "approximate", "baseboard", "between", "blind", "both",
    "bottom", "cabinet", "caliper", "calipers", "ceiling", "checked", "clear", "clearance",
    "closed", "closer", "column", "confirmed", "corner", "corners", "corridor", "depth",
    "disto", "doors", "down", "drain", "edge", "edges", "egress", "estimated", "exact",
    "excluded", "eyewash", "eye", "faces", "feet", "floor", "folded", "foot", "footprint",
    "front", "full", "hand", "header", "height", "hinge", "hood", "in", "inch", "inches",
    "included", "inactive", "inner", "inside", "jamb", "jambs", "laser", "leaves", "left",
    "length", "level", "measured", "meter", "narrowest", "nominal", "once", "one", "open",
    "opening", "openings", "other", "others", "outer", "outline", "outside", "overall", "panel",
    "panels", "partition", "photo", "photos", "plumb", "pocket", "position", "rear", "recheck",
    "rechecked", "recorded", "redo", "right", "room", "rough", "rounded", "ruler", "shower",
    "side", "sides", "sight", "sill", "slab", "sprinkler", "sprinklers", "stair", "stairs",
    "stop", "table", "tape", "taped", "three", "thrice", "threshold", "tile", "top", "total",
    "twice", "two", "under", "up", "verified", "visit", "walls", "wheel", "widest", "width",
    "without",
})
_TITLE_LOCATION_MODIFIERS = frozenset({
    "active", "back", "baseboard", "bottom", "clear", "closed", "doors", "east", "floor",
    "front", "full", "inactive", "inner", "inside", "left", "lower", "main", "north",
    "open", "outer", "outside", "overall", "rear", "right", "rounded", "south", "top",
    "upper", "west",
})
_TITLE_LOCATION_NOUNS = frozenset({
    "aisle", "ceiling", "clearance", "corner", "corners", "corridor", "depth", "door",
    "doors", "down", "drain", "edge", "edges", "face", "faces", "floor", "height",
    "hood", "included", "jamb", "jambs", "leaf", "leaves", "open", "opening", "panel",
    "panels", "room", "side", "sides", "up", "wall", "walls", "width",
})


_COMPACT_NAME_PREFIXES = frozenset({"st", "dr", "mr", "ms", "mrs"})
# The writer naming nobody (`tape, me, <date>`). Capitals (`ME`, `US`) are left to stand as initials.
_SELF_REFERENCES = frozenset({"me", "myself", "we", "us", "ourselves"})


def _strip_attached_filenames(text):
    """Replace attached filenames with ` <FILE> ` without touching dotted personal names like `Q.Z.Sample` or `St.Sample`."""
    def _repl(m):
        stem = m.group("stem")
        ext = m.group("ext")
        # File extensions are lowercase (`dwg`, `pdf`) or uppercase (`DWG`, `PDF`), never TitleCase (`.Sample`, `.Tester`).
        if len(ext) >= 2 and ext[0].isupper() and any(ch.islower() for ch in ext[1:]):
            return m.group(0)
        ext_low = ext.lower()
        has_file_punct_or_digit = any(ch.isdigit() or ch in "_-" for ch in stem)
        if ext_low in _KNOWN_FILE_EXTS and (len(stem) >= 2 or has_file_punct_or_digit):
            return " <FILE> "
        if has_file_punct_or_digit and any(ch.isalpha() for ch in ext):
            return " <FILE> "
        return m.group(0)

    return _FILENAME_CANDIDATE_RE.sub(_repl, text)


def _split_top_level_clauses(text):
    """Split `text` on commas and semicolons outside parentheses."""
    clauses = []
    buf = []
    depth = 0
    for ch in text:
        if ch == "(":
            depth += 1
            buf.append(ch)
        elif ch == ")":
            depth = max(0, depth - 1)
            buf.append(ch)
        elif ch in ",;" and depth == 0:
            clauses.append("".join(buf).strip())
            buf = []
        else:
            buf.append(ch)
    clauses.append("".join(buf).strip())
    return [c for c in clauses if c]


def _is_dotted_initial_token(tok, require_upper=False):
    """Return True for dotted initials such as 'Q.', 'Q.Z.', or 'Q.Z.X.' (Unicode-aware)."""
    if not tok.endswith(".") and "." not in tok:
        return False
    parts = [p for p in tok.split(".") if p]
    if not parts or not all(len(p) == 1 and p.isalpha() for p in parts):
        return False
    if require_upper and not all(p.isupper() for p in parts):
        return False
    return True


def _is_compact_dotted_name_token(tok, acronyms, require_upper=False):
    """Return True for unspaced initials/honorific + surname tokens such as 'Q.Sample', 'Q.Z.Sample', or 'St.Sample'."""
    if "." not in tok or tok.startswith(".") or tok.endswith("."):
        return False
    parts = tok.split(".")
    if len(parts) < 2 or any(not p for p in parts):
        return False
    surname = parts[-1]
    if len(surname) < 2:
        return False
    for prefix in parts[:-1]:
        if len(prefix) == 1 and prefix.isalpha():
            if require_upper and not prefix.isupper():
                return False
        elif prefix.lower() in _COMPACT_NAME_PREFIXES:
            if require_upper and not prefix[0].isupper():
                return False
        else:
            return False
    if require_upper:
        return _is_capitalized_name_token(surname, acronyms)
    return _is_name_word_token(surname, allow_single_letter=False)


def _is_name_word_token(tok, allow_single_letter=False):
    """Return True for a Unicode person-name word (e.g. 'McSample', 'Zoé', 'O'Sample', 'Al-Sample', 'Bo', 'dana')."""
    if tok.lower() in _HONORIFIC_OR_SUFFIX_TOKENS:
        return True
    if len(tok) == 1:
        return allow_single_letter and tok.isalpha()
    if len(tok) < 2:
        return False
    subparts = re.split(r"['’-]", tok)
    return all(p and p.isalpha() for p in subparts)


def _is_capitalized_name_token(tok, acronyms):
    """Return True when `tok` is capitalized as a person's name word, honorific, or uppercase initials."""
    if (_is_dotted_initial_token(tok, require_upper=True)
            or _is_compact_dotted_name_token(tok, acronyms, require_upper=True)):
        return True
    if tok.lower() in ("dr.", "jr.", "sr.", "st.") and tok[0].isupper():
        return True
    if tok in ("II", "III", "IV"):
        return True
    if 2 <= len(tok) <= 4 and tok.isalpha() and tok.isupper():
        return tok not in acronyms
    if not _is_name_word_token(tok, allow_single_letter=True):
        return False
    if tok[0].isupper():
        return True
    # Support names such as d'Exemple or l'Exemple where the leading elided particle is lowercase.
    if len(tok) >= 3 and tok[1] in ("'", "’") and tok[0].lower() in ("d", "l", "o") and tok[2].isupper():
        return True
    return False


def _is_non_observer_phrase(cand, acronyms):
    """Return True when `cand` as a whole is a placeholder, qualifier, acronym, or non-person note."""
    norm_space = " ".join(cand.strip().lower().split())
    norm_compact = _norm_placeholder_key(cand)
    if (
        not norm_space
        or norm_space in _WHOLE_PHRASE_NON_OBSERVERS
        or norm_compact in _UNKNOWN_PLACEHOLDER_WORDS
        or norm_compact in _WHOLE_PHRASE_NON_OBSERVERS
    ):
        return True
    if _PLACEHOLDER_PHRASE_RE.search(cand.strip()):
        return True
    if norm_space in _SELF_REFERENCES and not cand.strip().isupper():
        return True
    tokens = cand.split()
    if len(tokens) == 1 and tokens[0].upper() in acronyms and tokens[0].isupper():
        return True
    if len(tokens) == 2 and tokens[0].lower() in _TITLE_LOCATION_MODIFIERS and tokens[1].lower() in _TITLE_LOCATION_NOUNS:
        return True
    if not any(ch.isupper() for ch in cand):
        low_words = [t.strip(".").lower() for t in tokens]
        if any(w in _LOWERCASE_ONLY_NOTE_WORDS for w in low_words):
            return True
        if low_words == ["wall", "to", "wall"]:
            return True
    return False


def _is_observer_phrase(phrase, acronyms, require_capitalized=False, allow_bare_compass_initials=False):
    """Return True when `phrase` (from a defined observer slot) is a person's name or initials."""
    cand = (phrase or "").strip()
    if not cand or any(ch in cand for ch in "<>/=+#§\":0123456789"):
        return False
    if sum(ch.isalpha() for ch in cand) < 2:
        return False
    # Strip a sentence-ending period on a multi-letter name word (e.g. "by Dana.") while keeping "Q. Z." and "T.B.D.".
    if cand.endswith(".") and len(cand) >= 4 and cand[-2].isalpha() and cand[-3].isalpha():
        cand = cand[:-1].strip()

    if _is_non_observer_phrase(cand, acronyms):
        if not (
            allow_bare_compass_initials
            and len(cand.split()) == 1
            and cand in ("NE", "NW", "SE", "SW")
        ):
            return False

    tokens = cand.split()
    if not (1 <= len(tokens) <= 6):
        return False

    if require_capitalized:
        if tokens[-1].lower() in _NAME_PARTICLES:
            return False
        has_cap_main = False
        for tok in tokens:
            if len(tokens) >= 2 and tok.islower() and tok in _NAME_PARTICLES:
                continue
            if allow_bare_compass_initials and len(tokens) == 1 and tok in ("NE", "NW", "SE", "SW"):
                has_cap_main = True
                continue
            if not _is_capitalized_name_token(tok, acronyms):
                return False
            has_cap_main = True
        return has_cap_main

    allow_single = len(tokens) >= 2
    for tok in tokens:
        if (_is_dotted_initial_token(tok, require_upper=False)
                or _is_compact_dotted_name_token(tok, acronyms, require_upper=False)):
            continue
        if len(tokens) >= 2 and tok.lower() in _NAME_PARTICLES:
            continue
        if 2 <= len(tok) <= 4 and tok.isalpha() and tok.isupper():
            if tok in acronyms and not (
                allow_bare_compass_initials and len(tokens) == 1 and tok in ("NE", "NW", "SE", "SW")
            ):
                return False
            continue
        if _is_name_word_token(tok, allow_single_letter=allow_single):
            continue
        return False
    return True


def _valid_prefix_before_by(before_text):
    """Return True when `before_text` inside a comma clause may precede `by <observer>`.

    Accepts empty prefix (`by Dana`), observation verbs (`measured by`), measurement method/tool
    words (`tape by`, `laser disto <DATE> by`, `Acme tape <DATE> by`), and `<DATE>`. Rejects
    other roles and phrases (`off by`, `out by`, `data entered by`, `photo by`).
    """
    cleaned = re.sub(r"<DATE>", " ", before_text or "").strip()
    if not cleaned:
        return True
    has_date = "<DATE>" in (before_text or "")
    has_method_or_verb = bool(_METHOD_HINT_RE.search(cleaned)) or bool(
        re.search(r"\b(?:measured|taped|surveyed|recorded)\b", cleaned, re.IGNORECASE)
    )
    if not (has_date or has_method_or_verb):
        return False
    words = [w for tok in cleaned.split() for w in tok.split("/") if w]
    for idx, w in enumerate(words):
        if _ALLOWED_BEFORE_BY_WORD_RE.match(w):
            continue
        # Allow a single capitalized tool brand immediately before a method word (e.g. "Acme Disto", "Acme tape").
        if (
            idx == 0
            and len(words) >= 2
            and w[0].isupper()
            and w.isalpha()
            and _METHOD_HINT_RE.match(words[1])
        ):
            continue
        return False
    return True


def _obs_date_indices_in_clause(raw_clause, acronyms):
    """Return the set of `<DATE_idx>` indices in `raw_clause` that belong to the observation itself."""
    def _strip_obs_paren(m):
        inner = m.group(1).strip()
        if not _BOOKKEEPING_CLAUSE_RE.match(inner) and _is_observer_phrase(
            inner, acronyms, require_capitalized=True, allow_bare_compass_initials=False
        ):
            return " "
        return m.group(0)

    unwrapped = _UNWRAP_DATE_PAREN_RE.sub(r" \1 ", raw_clause)
    without_obs_parens = _PAREN_GROUP_RE.sub(_strip_obs_paren, unwrapped)
    if _NON_OBS_CLAUSE_WORD_RE.search(without_obs_parens):
        return set()
    # A note in brackets after the date (`<date> (doors closed)`) leaves the date in a field of its own: the
    # bookkeeping and negation words above were read with the note still in place.
    without_notes = _PAREN_GROUP_RE.sub(" ", without_obs_parens)
    for pat in (_STANDALONE_DATE_CLAUSE_RE, _METHOD_BEFORE_DATE_CLAUSE_RE, _METHOD_BY_BEFORE_DATE_CLAUSE_RE):
        m = pat.match(without_notes)
        if m:
            return {int(m.group(1))}
    return set()


def check_measured_source(source, rules):
    """Validate a measured dimension source.

    Requires a valid calendar date (parsed with datetime.date) in the observation citation itself
    and an observer in a defined attribution position. The URLs, paths and file names recognised
    here are taken out before the date is read, and a calibration or bookkeeping note holding a
    listed word does not give it; other such text can still count. The positions:
    - the observer field between method and date (`tape, <observer>, <date>`, or
      `<date>, <Observer>, <method>`);
    - explicit `by <observer>` (preceded only by what `_valid_prefix_before_by` allows)
      or `observer: <observer>`;
    - capitalized parenthetical `(<Observer>)`.
    """
    text = (source or "").strip()
    if not text:
        return "empty source"
    acronyms = _BARE_ACRONYMS_OR_COMPASS | rules.own_acronyms

    # Strip URLs, file paths, and filenames first so dates or tokens in the links and attachments recognised here do not count.
    sanitized = _RAW_URL_RE.sub(" <URL> ", text)
    sanitized = _FILE_PATH_RE.sub(" <FILE> ", sanitized)
    sanitized = _strip_attached_filenames(sanitized)

    raw_date_matches = []
    invalid_dates = []

    for m in _ISO_DATE_CANDIDATE_RE.finditer(sanitized):
        y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
        try:
            raw_date_matches.append((m.span(), datetime.date(y, mo, d)))
        except ValueError:
            invalid_dates.append(m.group(0))

    for m in _DMY_DATE_CANDIDATE_RE.finditer(sanitized):
        d, mon_key, y = int(m.group(1)), m.group(2).lower().rstrip("."), int(m.group(3))
        try:
            raw_date_matches.append((m.span(), datetime.date(y, _MONTHS[mon_key], d)))
        except ValueError:
            invalid_dates.append(m.group(0))

    for m in _MDY_DATE_CANDIDATE_RE.finditer(sanitized):
        mon_key, d, y = m.group(1).lower().rstrip("."), int(m.group(2)), int(m.group(3))
        try:
            raw_date_matches.append((m.span(), datetime.date(y, _MONTHS[mon_key], d)))
        except ValueError:
            invalid_dates.append(m.group(0))

    if invalid_dates:
        return "invalid calendar date %r" % invalid_dates[0]

    dedup_spans = []
    for (start, end), dt in sorted(raw_date_matches, key=lambda item: item[0]):
        if dedup_spans and start < dedup_spans[-1][1]:
            continue
        dedup_spans.append((start, end, dt))

    if not dedup_spans:
        return "missing calendar date (YYYY-MM-DD)"

    # Tag each candidate date span as <DATE_i> before top-level comma splitting so "April 2, 2031" stays intact.
    tagged_pieces = []
    cursor = 0
    for idx, (start, end, _) in enumerate(dedup_spans):
        tagged_pieces.append(sanitized[cursor:start])
        tagged_pieces.append(" <DATE_%d> " % idx)
        cursor = end
    tagged_pieces.append(sanitized[cursor:])
    tagged_text = "".join(tagged_pieces)

    obs_date_indices = set()
    for raw_clause in _split_top_level_clauses(tagged_text):
        obs_date_indices |= _obs_date_indices_in_clause(raw_clause, acronyms)

    if not obs_date_indices:
        return (
            "missing calendar date (YYYY-MM-DD) of the measurement: the date written is not in a field of its own, "
            "as in `tape, <observer>, <date>`"
        )

    def _replace_date_tag(m):
        idx = int(m.group(1))
        return "<DATE>" if idx in obs_date_indices else "<META_DATE>"

    with_placeholders = re.sub(r"<DATE_(\d+)>", _replace_date_tag, tagged_text)

    top_obs_clauses = [
        seg
        for seg in _split_top_level_clauses(with_placeholders)
        if not _BOOKKEEPING_CLAUSE_RE.match(seg)
    ]
    obs_with_parens = ", ".join(top_obs_clauses)

    # Slot 1: capitalized parenthetical attribution `(<Observer>)`.
    for m in _PAREN_GROUP_RE.finditer(obs_with_parens):
        inner = m.group(1).strip()
        if _BOOKKEEPING_CLAUSE_RE.match(inner):
            continue
        if _is_observer_phrase(inner, acronyms, require_capitalized=True, allow_bare_compass_initials=False):
            return None

    without_parens = _PAREN_GROUP_RE.sub(" ", obs_with_parens)
    obs_clauses = [
        seg.strip()
        for seg in re.split(r"[,;]", without_parens)
        if seg.strip() and not _BOOKKEEPING_CLAUSE_RE.match(seg)
    ]

    # Slot 2: explicit `observer: <observer>` or scoped `by <observer>`.
    for cl in obs_clauses:
        m_obs = _OBSERVER_COLON_RE.search(cl)
        if m_obs:
            cand = _STOP_PLACEHOLDER_TOKEN_RE.sub("", m_obs.group("cand")).strip()
            cand = _SENTENCE_SPLIT_RE.sub("", cand)
            cand = _TRAILING_PREP_CLAUSE_RE.sub("", cand).strip()
            if _is_observer_phrase(cand, acronyms, require_capitalized=False, allow_bare_compass_initials=True):
                return None
        m_by = _BY_CLAUSE_RE.match(cl)
        if m_by and _valid_prefix_before_by(m_by.group("before")):
            cand = _STOP_PLACEHOLDER_TOKEN_RE.sub("", m_by.group("cand")).strip()
            cand = _SENTENCE_SPLIT_RE.sub("", cand)
            cand = _TRAILING_PREP_CLAUSE_RE.sub("", cand).strip()
            if _LOWERCASE_BY_OBJECT_RE.match(cand):
                continue
            if _is_observer_phrase(cand, acronyms, require_capitalized=False, allow_bare_compass_initials=False):
                return None

    # Slot 3: positional comma/semicolon field (`tape, <observer>, <date>` or `<date>, <Observer>, <method>`).
    if (
        len(obs_clauses) >= 3
        and "<DATE>" not in obs_clauses[0]
        and _METHOD_HINT_RE.search(obs_clauses[0])
        and not _NON_OBS_CLAUSE_WORD_RE.search(obs_clauses[0])
    ):
        if "<DATE>" in obs_clauses[2] and _is_observer_phrase(
            obs_clauses[1], acronyms, require_capitalized=False, allow_bare_compass_initials=False
        ):
            return None
    if len(obs_clauses) >= 2 and "<DATE>" in obs_clauses[0]:
        if _is_observer_phrase(obs_clauses[1], acronyms, require_capitalized=True, allow_bare_compass_initials=False):
            return None

    return "missing observer (person name or initials)"


def check_dim_evidence(dim, subject_kind, label, rules):
    """Check `dim` against the basis-and-source evidence rules.

    `subject_kind` is one of:
    - "equipment": manufactured unit specification (equipment footprint, height, or installation space);
    - "opening", "building", "fixed", or "placement": opening, room, corridor, partition, fixed building
      feature, or installed/planned position in the suite (the drawing authority's drawing and detail).

    Returns None when valid, when there is nothing to check (no value or an estimate) and for any
    other basis, which is not checked; otherwise an error string naming `label`, basis, requirement, and written source.
    """
    if dim is None or dim.basis == "estimated":
        return None
    if dim.basis == "measured":
        problem = check_measured_source(dim.source, rules)
        if problem:
            return "%s: a measured value must carry a calendar date and its observer (%s), not %r" % (
                label, problem, dim.source
            )
        return None
    if dim.basis == "spec":
        if subject_kind == "equipment":
            problem = check_manufacturer_doc(dim.source, rules)
            if problem:
                return (
                    "%s: a spec value must cite a retrievable manufacturer datasheet or document "
                    "with maker and model (%s), not %r" % (label, problem, dim.source)
                )
            return None
        if subject_kind in ("opening", "building", "fixed", "placement"):
            problem = check_facilities_drawing(dim.source, rules)
            if problem:
                return "%s: a spec %s value must cite an identifiable %s drawing and detail (%s), not %r" % (
                    label, subject_kind, rules.drawing_authority, problem, dim.source
                )
            return None
        raise ValueError("unknown subject_kind: %r" % (subject_kind,))
    return None


def iter_register_dims(reg, lay=None):
    """Yield (key, label, subject_kind, dim) for each value that `reg` (and `lay` when present) holds
    with a basis of its own. The safety authority's figures are not yielded."""
    for r in reg.rooms:
        for attr, key_field, desc in (
            ("outline_dim", "outline", "outline"),
            ("height", "height", "ceiling height"),
            ("head_height", "head_height", "sprinkler head height"),
        ):
            dim = getattr(r, attr, None)
            if dim is not None:
                yield (("room", r.room, key_field), "room %s %s" % (r.room, desc), "building", dim)

    for o in reg.openings:
        for field in ("clear_width", "height"):
            dim = getattr(o, field, None)
            if dim is not None:
                yield (("opening", o.id, field), "opening %s %s" % (o.id, field), "opening", dim)

    if reg.corridor_width is not None:
        yield (("corridor", "corridor_width", "value"), "corridor corridor_width", "building", reg.corridor_width)

    for e in reg.equipment:
        for field, kind in (
            ("footprint", "equipment"),
            ("height", "equipment"),
            ("install", "equipment"),
            ("position", "placement"),
        ):
            dim = getattr(e, field, None)
            if dim is not None:
                yield (("equipment", e.number, field), "#%d %s %s" % (e.number, e.name, field), kind, dim)

    for f in reg.fixed:
        for field in ("position", "clear_depth", "clear_width"):
            dim = getattr(f, field, None)
            if dim is not None:
                yield (("fixed", f.id, field), "fixed %s (%s) %s" % (f.id, f.kind, field), "fixed", dim)

    if lay is not None:
        for m in lay.moves:
            if m.position is not None:
                yield (
                    ("move", "%d@%d" % (m.number, m.phase), "position"),
                    "move #%d (Phase %d) position" % (m.number, m.phase),
                    "placement",
                    m.position,
                )
        for c in lay.construction:
            pos_kind = "building" if c.kind == "partition" else "fixed"
            if c.position is not None:
                yield (
                    ("construction", c.id, "position"),
                    "construction %s (%s) position" % (c.id, c.kind),
                    pos_kind,
                    c.position,
                )
            for field in ("clear_depth", "clear_width"):
                dim = getattr(c, field, None)
                if dim is not None:
                    yield (
                        ("construction", c.id, field),
                        "construction %s (%s) %s" % (c.id, c.kind, field),
                        "fixed",
                        dim,
                    )
