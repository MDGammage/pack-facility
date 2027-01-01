"""The evidence checks for a manufacturer's document and a building drawing.

A product passes its own file names, record name, drawing authority and id pattern in an `EvidenceRules`; none has a
default. `check_manufacturer_doc` and `check_facilities_drawing` read a cited source and return None, or a short
reason why it will not do. They read the words only: no file or URL is opened.
"""
import dataclasses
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
    own_acronyms: frozenset    # the caller's own names, in upper case, which are no observer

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
