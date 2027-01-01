import re

_ILLEGAL_CODE_POINTS = re.compile(
    "["
    "\x00-\x08\x0b\x0c\x0e-\x1f"  # C0 controls except tab/newline/CR
    "\x7f-\x9f"  # DEL + C1 controls
    "\ud800-\udfff"  # surrogates
    "\ufdd0-\ufdef"  # BMP noncharacters
    "\ufffe-\uffff"  # BMP noncharacters (plane-end)
    # Supplementary plane noncharacters: U+nFFFE / U+nFFFF for planes 1-16
    "\U0001fffe\U0001ffff\U0002fffe\U0002ffff\U0003fffe\U0003ffff"
    "\U0004fffe\U0004ffff\U0005fffe\U0005ffff\U0006fffe\U0006ffff"
    "\U0007fffe\U0007ffff\U0008fffe\U0008ffff\U0009fffe\U0009ffff"
    "\U000afffe\U000affff\U000bfffe\U000bffff\U000cfffe\U000cffff"
    "\U000dfffe\U000dffff\U000efffe\U000effff\U000ffffe\U000fffff"
    "\U0010fffe\U0010ffff"
    "]"
)

# Unicode space separators (Unicode Zs category) other than ASCII space. Store-side
# tokenizers (Postgres to_tsvector, Vespa) treat them as word characters rather than
# separators, so text using U+00A0 as its word separator tokenizes as one giant token
# and keyword retrieval never matches any of its words.
_SPACE_SEPARATORS = re.compile("[\u00a0\u1680\u2000-\u200a\u202f\u205f\u3000]")

DISALLOWED_CODEPOINTS = re.compile(f"(?:{_ILLEGAL_CODE_POINTS.pattern})")

# Everything a client must normalize away before text reaches a store: the illegal
# code points and the space separators. Consumed by store-side ingest validators to
# reject documents from clients that did not run `sanitize_text`, rather than storing
# text that is unsearchable or unrepresentable.
DISALLOWED_SEARCH_CODEPOINTS = re.compile(f"(?:{_ILLEGAL_CODE_POINTS.pattern}|{_SPACE_SEPARATORS.pattern})")


def sanitize_text(text: str) -> str:
    """Make text storable and searchable: replace illegal code points with U+FFFD
    and normalize Unicode space separators to ASCII space.

    Vespa's ``isTextCharacter`` rejects code points invalid in XML 1.0 text: C0/C1
    control characters (except tab, newline, CR), surrogates, and Unicode
    noncharacters (U+FDD0-U+FDEF, U+nFFFE/U+nFFFF for every plane); Postgres cannot
    store a NUL in text at all. Each of those is replaced 1:1 with U+FFFD. Space
    separators are replaced 1:1 with ASCII space so store tokenizers split on them
    (see ``_SPACE_SEPARATORS``). Both substitutions preserve string length, so
    character offsets computed against the original text stay valid after
    sanitization.
    """
    text = _SPACE_SEPARATORS.sub(" ", text)
    return _ILLEGAL_CODE_POINTS.sub("\ufffd", text)


def markdown_cell(value: str | None) -> str:
    """One table cell, flattened to something a markdown row can hold.

    Cells carry their own newlines (a wrapped column header) and, in financial filings, the odd
    ``|``. Both would end the row early.
    """
    return " ".join((value or "").split()).replace("|", "\\|")
