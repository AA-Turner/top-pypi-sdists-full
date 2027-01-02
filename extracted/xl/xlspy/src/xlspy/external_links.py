"""Links to other workbooks (``[1]Sheet!A1`` in formulas), read from the package."""

from __future__ import annotations

import posixpath
import re
from dataclasses import dataclass, field
from xml.etree import ElementTree as ET
from ._safe_xml import fromstring as safe_fromstring
from .chart_reader import _REL as _REL
from ._xlsb_metadata import read_wide, records
from ._xlsb_formulas import external_sheet_names
from ._zip_package import ZipPackage

_PKG_REL = "{http://schemas.openxmlformats.org/package/2006/relationships}Relationship"
_MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
_LINK_CONTROL_RE = re.compile(r"[\x00-\x1f\x7f]")


def _check_target(target: object) -> None:
    if not isinstance(target, str) or not target:
        raise TypeError("external link target must be a non-empty string")
    if _LINK_CONTROL_RE.search(target) or target != target.strip():
        raise ValueError("external link target must not contain control characters or surrounding spaces")


@dataclass(slots=True)
class ExternalLink:
    """A workbook that formulas refer to, as ``[index]`` in their text.

    ``index`` counts from 1 as in the formulas, ``target`` is the path or URL
    of the other workbook (``None`` when the file does not say) and
    ``sheet_names`` its sheets. Assign a new path or URL to ``target`` to
    repoint a loaded link; saving rewrites the link's relationships (both the
    relative target and any alternate absolute URL). Relative targets are
    resolved by Excel against the workbook's folder, like the ones Excel
    writes. The cached sheet names and values stay as loaded until Excel
    refreshes the link.
    """

    index: int
    target: str | None
    sheet_names: list[str] = field(default_factory=list)
    part: str | None = None
    _saved_target: str | None = field(default=None, init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        if self.target is not None:
            _check_target(self.target)
        self._saved_target = self.target

    def __setattr__(self, name: str, value: object) -> None:
        if name == "target" and value is not None:
            _check_target(value)
        object.__setattr__(self, name, value)

    def _is_edited(self) -> bool:
        return self.target != self._saved_target


def _read_link_relationships(package: ZipPackage, part: str) -> dict[str, tuple[str, str]]:
    path = posixpath.join(posixpath.dirname(part), "_rels", posixpath.basename(part) + ".rels")
    if not package.has(path):
        return {}
    try:
        root = safe_fromstring(package.get(path))
    except ET.ParseError:
        return {}
    return {
        node.get("Id") or "": (node.get("Target") or "", node.get("Type") or "")
        for node in root.iter(_PKG_REL)
        if node.get("Id")
    }


def _resolve_link_target(part: str, target: str) -> str:
    if target.startswith("/"):
        return target[1:]
    return posixpath.normpath(posixpath.join(posixpath.dirname(part), target))


def _path_target(package: ZipPackage, part: str, rid: str | None) -> str | None:
    if rid is None:
        return None
    target = _read_link_relationships(package, part).get(rid)
    return target[0] if target else None


def read_external_links(package: ZipPackage, *, binary: bool) -> list[ExternalLink]:
    """The workbook's external links in formula order."""
    book = "xl/workbook.bin" if binary else "xl/workbook.xml"
    if not package.has(book):
        return []
    relationships = _read_link_relationships(package, book)
    order: list[str] = []
    if binary:
        for record, payload in records(package.get(book)):
            if record.record_id == 0x163:
                order.append(read_wide(payload, 0)[0])
    else:
        try:
            root = safe_fromstring(package.get(book))
        except ET.ParseError:
            return []
        order = [node.get(f"{{{_REL}}}id") or "" for node in root.iter(f"{{{_MAIN}}}externalReference")]
    links: list[ExternalLink] = []
    for position, rid in enumerate(order, start=1):
        target = relationships.get(rid)
        if target is None or not package.has(_resolve_link_target(book, target[0])):
            # Keep a placeholder: formulas number links by their position, so
            # dropping this one moved every later [n] onto the wrong workbook.
            links.append(ExternalLink(position, None))
            continue
        part = _resolve_link_target(book, target[0])
        link = ExternalLink(position, None, _sheet_names(package, part, binary), part)
        # Read through the validating setter would reject padded/empty targets
        # other generators stored; what the file says is what the model keeps.
        object.__setattr__(link, "target", _path_target(package, part, _target_rid(package, part, binary)))
        link._saved_target = link.target
        links.append(link)
    return links


def _target_rid(package: ZipPackage, part: str, binary: bool) -> str | None:
    data = package.get(part)
    if binary:
        for record, payload in records(data):
            if record.record_id == 0x168:  # BrtSupBookSrc of the part
                return read_wide(payload, 2)[0] or None
        return None
    try:
        root = safe_fromstring(data)
    except ET.ParseError:
        return None
    node = next(root.iter(f"{{{_MAIN}}}externalBook"), None)
    return None if node is None else node.get(f"{{{_REL}}}id")


def _sheet_names(package: ZipPackage, part: str, binary: bool) -> list[str]:
    data = package.get(part)
    if binary:
        return external_sheet_names(data)
    try:
        root = safe_fromstring(data)
    except ET.ParseError:
        return []
    return [node.get("val") or "" for node in root.iter(f"{{{_MAIN}}}sheetName")]
