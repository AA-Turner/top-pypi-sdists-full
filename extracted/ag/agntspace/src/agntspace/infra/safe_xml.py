"""Safe XML parsing for UNTRUSTED documents (threat-model §9.20).

Untrusted files reach the XML parsers: a WhatsApp ``.docx`` (``channels/whatsapp``),
an ingested ``.epub`` (``kb/file_types_defaults``), a OneNote export
(``plugins/bundled/onenote-import``). stdlib ``xml.etree`` expands internal
entities, and ``lxml`` with default settings expands them AND can resolve
external ones — the billion-laughs / XXE class. Measured on Python 3.14.3: a
**347-byte payload expands to 1,000,000 chars (2882x)** through
``xml.etree.ElementTree.fromstring``. Python's own docs say to use ``defusedxml``
for untrusted data.

The load-bearing observation that makes this **zero-dependency**: OOXML
(docx/xlsx/pptx) and EPUB XML never legitimately carry a DTD. So refusing any
``<!DOCTYPE`` before parsing kills billion-laughs (which needs ``<!ENTITY>`` in a
DTD) AND XXE (which needs ``<!DOCTYPE ... SYSTEM>``) while every legitimate file
still parses. The lxml path additionally hardens the parser (no entity
resolution, no network, no DTD load) as defense in depth.

**Route EVERY parse of untrusted XML bytes through here.** The CI guard
``tests/arch/test_no_unsafe_xml_parse.py`` fails the build on a raw
``ET.fromstring`` / ``etree.fromstring`` outside this module that lacks an inline
``# arch:trusted-xml`` marker — so the next parse site cannot silently reopen the
hole (the §9.20 "wired at some call sites, not the boundary" trap).
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as _ET  # aliased with a leading underscore so the CI guard's receiver set ({ET, etree, ElementTree}) never matches this module's own safe call
from typing import Any

__all__ = ["UnsafeXMLError", "parse_xml_safely", "lxml_fromstring_safely"]

# DTDs must appear in the prolog, but a raw ``<!DOCTYPE`` byte sequence cannot
# occur in legitimate OOXML/EPUB content (text is XML-escaped, so a literal
# ``<`` becomes ``&lt;``). Scanning the whole payload is therefore safe and
# strictly conservative — a false positive would require a hand-crafted file
# that is already not a normal document.
_DOCTYPE_RE = re.compile(rb"<!DOCTYPE", re.IGNORECASE)


class UnsafeXMLError(ValueError):
    """Raised when untrusted XML declares a DTD (the billion-laughs/XXE vehicle).

    Subclasses ``ValueError`` so the existing ``except Exception`` /
    ``except ValueError`` blocks around every current call site keep catching it.
    """


def _as_bytes(data: bytes | str) -> bytes:
    if isinstance(data, (bytes, bytearray)):
        return bytes(data)
    return data.encode("utf-8", "replace")


def _reject_doctype(data: bytes | str) -> None:
    if _DOCTYPE_RE.search(_as_bytes(data)):
        raise UnsafeXMLError(
            "XML declares a DTD/DOCTYPE and came from an untrusted source - "
            "refused (billion-laughs / XXE vector). OOXML and EPUB never carry a DTD."
        )


def parse_xml_safely(data: bytes | str) -> _ET.Element:
    """Parse untrusted XML with stdlib ElementTree, refusing any DTD first.

    Returns the root ``Element`` — a drop-in for ``ET.fromstring(data)``, so
    downstream ``.iter()`` / ``.find()`` is unchanged. Raises ``UnsafeXMLError``
    on a DTD and ``ET.ParseError`` on malformed XML (callers already handle both
    via their surrounding try/except).
    """
    _reject_doctype(data)
    return _ET.fromstring(data)


def lxml_fromstring_safely(data: bytes) -> Any:
    """Parse untrusted XML with a hardened lxml parser + DTD refusal.

    ``resolve_entities=False`` means entity references are never expanded;
    ``no_network=True`` + ``load_dtd=False`` mean no external resource is ever
    fetched; and a DTD is refused outright as belt-and-braces. Returns an lxml
    element (the same type the raw ``etree.fromstring`` returned, so downstream
    ``.xpath()`` / ``.find()`` is unchanged).
    """
    from lxml import etree

    _reject_doctype(data)
    parser = etree.XMLParser(
        resolve_entities=False,
        no_network=True,
        load_dtd=False,
        dtd_validation=False,
        huge_tree=False,
    )
    return etree.fromstring(data, parser=parser)
