"""Save repointed external workbook links into loaded packages.

`ExternalLink.target` is the model: a changed target rewrites the ``Target``
of the links' ``externalLinkPath`` relationships (the relative path referenced
by ``externalBook``/``BrtSupBookSrc`` and any ``xxl21:alternateUrls`` fallback
relationship). The external link part itself keeps its bytes.
"""

from __future__ import annotations

from typing import Any
from xml.etree import ElementTree as ET

from .._metadata import PKG_REL, element_bytes
from .._package_handle import PackageHandle
from .._safe_xml import fromstring as safe_fromstring
from ..exceptions import UnsupportedFeatureError
from ..external_links import _target_rid
from ._objects import _rels_path

_REL_NS = "{http://schemas.openxmlformats.org/package/2006/relationships}"


def _check_edit(link: Any) -> None:
    if link.target is None or not isinstance(link.target, str) or not link.target:
        raise ValueError(f"external link {link.index} target must be a non-empty string")
    if not link.part:
        raise UnsupportedFeatureError(
            f"external link {link.index} has no part in the package, so it cannot be repointed"
        )


def check_external_link_edits(workbook: Any) -> None:
    """Refuse repointing links that have no part a save could patch."""
    for link in getattr(workbook, "external_links", ()) or ():
        if link._is_edited():
            _check_edit(link)


def _repoint_rels(data: bytes, package: Any, link: Any) -> bytes:
    try:
        root = safe_fromstring(data)
    except ET.ParseError as error:
        raise UnsupportedFeatureError(
            f"external link {link.index} ({link.part}) has unreadable relationships: {error}"
        ) from error
    primary = _target_rid(package, link.part, link.part.endswith(".bin"))
    updated = False
    for node in root.findall(f"{_REL_NS}Relationship"):
        kind = node.get("Type") or ""
        if node.get("Id") != primary and "externalLinkPath" not in kind:
            continue
        if node.get("Target") != link.target:
            node.set("Target", link.target)
        updated = True
    if not updated:
        raise UnsupportedFeatureError(
            f"external link {link.index} ({link.part}) has no externalLinkPath relationship to repoint"
        )
    ET.register_namespace("", PKG_REL)
    return element_bytes(root)


def save_external_link_edits(workbook: Any, updater: Any) -> None:
    """Rewrite the relationships of external links whose target changed."""
    edits = [link for link in getattr(workbook, "external_links", ()) or () if link._is_edited()]
    if not edits:
        return
    package = PackageHandle(updater).package
    updates: dict[str, bytes] = {}
    for link in edits:
        _check_edit(link)
        rels_path = _rels_path(link.part)
        if not package.has(link.part):
            raise UnsupportedFeatureError(
                f"external link {link.index} part {link.part!r} is missing from the package"
            )
        if not package.has(rels_path):
            raise UnsupportedFeatureError(
                f"external link {link.index} ({link.part}) has no relationships part to repoint"
            )
        updates[rels_path] = _repoint_rels(updates.get(rels_path, package.get(rels_path)), package, link)
    package.apply_parts(updates)
    for link in edits:
        link._saved_target = link.target
