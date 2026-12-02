"""The edit document (VID1-02 spec section 2.1; VID1-03 spec section 2;
VID1-16 spec section 2), schema version 3.

One JSON document per revision. Anchors are WORD INDICES, never times: a cut
removes everything between the end of ``after_word`` and the start of
``before_word``. Output times are computed from the transcript when previewing
and rendering (``edit_times``), so a re-transcription or a padding change never
has to rewrite stored cuts.

Schema 2 (VID1-03) adds ``overlays``: template overlays anchored to an
inclusive word range. A schema 1 document is read as one with no overlays
(:func:`upgrade_document`); every new revision is written as schema 3.

Schema 3 (VID1-16) adds ``effects`` (footage effects on a region of the screen
picture: zoom, magnify, spotlight, blur) and ``layouts`` (word ranges shown as
the camera full frame), both anchored to inclusive word ranges like overlays.

Validation is structural only. Whether a cut is a good idea is the skill's and
the person's call; whether it is well-formed is this module's.
"""

from __future__ import annotations

import secrets
from typing import Any

__all__ = [
    "AUTHORS",
    "CUT_REASONS",
    "CUT_STATUSES",
    "EFFECT_TYPES",
    "LAYOUT_MODES",
    "OVERLAY_STATUSES",
    "SCHEMA_VERSION",
    "EditDocumentError",
    "empty_document",
    "new_cut_id",
    "new_effect_id",
    "new_layout_id",
    "new_overlay_id",
    "validate_region",
    "upgrade_document",
    "validate_document",
]

SCHEMA_VERSION = 3
# arch:deterministic — the schema's own vocabularies (stored identifiers, not content policy).
CUT_REASONS = ("dead_air", "retake", "false_start", "filler", "user")
AUTHORS = ("engine", "agent", "user")
CUT_STATUSES = ("applied", "restored")
OVERLAY_STATUSES = ("applied", "removed")
# arch:deterministic — the effects the render graph implements (engine capabilities, not policy).
EFFECT_TYPES = ("zoom", "magnify", "spotlight", "blur")
# arch:deterministic — the one non-default layout (the default is screen with the camera box).
LAYOUT_MODES = ("camera_full",)


class EditDocumentError(ValueError):
    """A document, a cut or an overlay that does not fit the schema."""


def new_cut_id() -> str:
    return f"c_{secrets.token_hex(4)}"


def new_overlay_id() -> str:
    return f"o_{secrets.token_hex(4)}"


def new_effect_id() -> str:
    return f"e_{secrets.token_hex(4)}"


def new_layout_id() -> str:
    return f"l_{secrets.token_hex(4)}"


def empty_document(transcript_id: str) -> dict[str, Any]:
    return {"schema": SCHEMA_VERSION, "transcript_id": transcript_id, "cuts": [], "overlays": [], "effects": [],
            "layouts": [], "captions": {"enabled": True, "style": "default"}}


def upgrade_document(doc: dict[str, Any]) -> dict[str, Any]:
    """An earlier document as schema 3: schema 1 gains overlays, effects and
    layouts; schema 2 gains effects and layouts, all empty. Returns ``doc``
    itself when it is already schema 3; never mutates its input."""
    if isinstance(doc, dict) and doc.get("schema") in (1, 2):
        return {**doc, "schema": SCHEMA_VERSION, "overlays": list(doc.get("overlays") or []),
                "effects": [], "layouts": []}
    return doc


def _whole(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _validate_overlay(ov: Any, word_count: int) -> None:
    if not isinstance(ov, dict):
        raise EditDocumentError("an overlay must be an object")
    oid = ov.get("id")
    if not isinstance(oid, str) or not oid:
        raise EditDocumentError("an overlay needs an id")
    if not isinstance(ov.get("template"), str) or not ov["template"]:
        raise EditDocumentError(f"overlay {oid}: needs a template")
    if not isinstance(ov.get("params"), dict):
        raise EditDocumentError(f"overlay {oid}: params must be an object")
    a, b = ov.get("start_word"), ov.get("end_word")
    if not _whole(a) or not _whole(b) or not (0 <= a <= b < max(1, word_count)):
        raise EditDocumentError(f"overlay {oid}: needs 0 <= start_word <= end_word < {word_count}")
    for key in ("lead_ms", "hold_ms"):
        v = ov.get(key, 0)
        if not _whole(v) or v < 0:
            raise EditDocumentError(f"overlay {oid}: {key} must be a non-negative integer")
    if ov.get("author") not in AUTHORS:
        raise EditDocumentError(f"overlay {oid}: author must be one of {', '.join(AUTHORS)}")
    if ov.get("status") not in OVERLAY_STATUSES:
        raise EditDocumentError(f"overlay {oid}: status must be one of {', '.join(OVERLAY_STATUSES)}")


def validate_region(region: Any, *, min_size: float = 0.0) -> dict[str, float]:
    """A region as fractions of the screen picture: ``x, y, w, h`` with the
    box inside ``[0, 1]`` and each side at least ``min_size``. Returns the
    region with floats; raises :class:`EditDocumentError`."""
    if not isinstance(region, dict):
        raise EditDocumentError("a region must be an object with x, y, w and h")
    out: dict[str, float] = {}
    for key in ("x", "y", "w", "h"):
        v = region.get(key)
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            raise EditDocumentError(f"region {key} must be a number between 0 and 1")
        out[key] = float(v)
    if out["x"] < 0 or out["y"] < 0 or out["x"] + out["w"] > 1.0001 or out["y"] + out["h"] > 1.0001:
        raise EditDocumentError("the region must lie inside the picture")
    if out["w"] <= max(0.0, min_size) or out["h"] <= max(0.0, min_size):
        raise EditDocumentError(f"the region is too small (each side must be more than {min_size:g} of the picture)")
    return out


def _validate_ranged(item: Any, kind: str, word_count: int, statuses: tuple[str, ...]) -> str:
    if not isinstance(item, dict):
        raise EditDocumentError(f"{kind} must be an object")
    iid = item.get("id")
    if not isinstance(iid, str) or not iid:
        raise EditDocumentError(f"{kind} needs an id")
    a, b = item.get("start_word"), item.get("end_word")
    if not _whole(a) or not _whole(b) or not (0 <= a <= b < max(1, word_count)):
        raise EditDocumentError(f"{kind} {iid}: needs 0 <= start_word <= end_word < {word_count}")
    if item.get("author") not in AUTHORS:
        raise EditDocumentError(f"{kind} {iid}: author must be one of {', '.join(AUTHORS)}")
    if item.get("status") not in statuses:
        raise EditDocumentError(f"{kind} {iid}: status must be one of {', '.join(statuses)}")
    return iid


def _validate_effect(ef: Any, word_count: int) -> None:
    eid = _validate_ranged(ef, "an effect", word_count, OVERLAY_STATUSES)
    if ef.get("type") not in EFFECT_TYPES:
        raise EditDocumentError(f"effect {eid}: type must be one of {', '.join(EFFECT_TYPES)}")
    validate_region(ef.get("region"))
    if not isinstance(ef.get("params"), dict):
        raise EditDocumentError(f"effect {eid}: params must be an object")
    for key in ("lead_ms", "hold_ms"):
        v = ef.get(key, 0)
        if not _whole(v) or v < 0:
            raise EditDocumentError(f"effect {eid}: {key} must be a non-negative integer")


def _validate_layout(lay: Any, word_count: int) -> None:
    lid = _validate_ranged(lay, "a layout", word_count, OVERLAY_STATUSES)
    if lay.get("mode") not in LAYOUT_MODES:
        raise EditDocumentError(f"layout {lid}: mode must be one of {', '.join(LAYOUT_MODES)}")


def _validate_cut(cut: Any, word_count: int) -> None:
    if not isinstance(cut, dict):
        raise EditDocumentError("a cut must be an object")
    cid = cut.get("id")
    if not isinstance(cid, str) or not cid:
        raise EditDocumentError("a cut needs an id")
    a, b = cut.get("after_word"), cut.get("before_word")
    if not isinstance(a, int) or not isinstance(b, int) or isinstance(a, bool) or isinstance(b, bool):
        raise EditDocumentError(f"cut {cid}: after_word and before_word must be integers")
    if not (-1 <= a < b <= word_count):
        raise EditDocumentError(f"cut {cid}: needs -1 <= after_word < before_word <= {word_count}")
    reasons = cut.get("reasons") or [cut.get("reason")]
    if not reasons or any(r not in CUT_REASONS for r in reasons):
        raise EditDocumentError(f"cut {cid}: reason must be one of {', '.join(CUT_REASONS)}")
    if cut.get("author") not in AUTHORS:
        raise EditDocumentError(f"cut {cid}: author must be one of {', '.join(AUTHORS)}")
    if cut.get("status") not in CUT_STATUSES:
        raise EditDocumentError(f"cut {cid}: status must be one of {', '.join(CUT_STATUSES)}")
    keep = cut.get("keep_ms")
    if keep is not None and (not isinstance(keep, int) or isinstance(keep, bool) or keep < 0):
        raise EditDocumentError(f"cut {cid}: keep_ms must be a non-negative integer")


def validate_document(doc: Any, word_count: int) -> dict[str, Any]:
    """Return ``doc`` when it is a valid schema 3 document for a transcript of
    ``word_count`` words; raise :class:`EditDocumentError` otherwise."""
    if not isinstance(doc, dict):
        raise EditDocumentError("the edit must be an object")
    if doc.get("schema") != SCHEMA_VERSION:
        raise EditDocumentError(f"unknown edit schema {doc.get('schema')!r}")
    if not isinstance(doc.get("transcript_id"), str) or not doc["transcript_id"]:
        raise EditDocumentError("the edit needs its transcript id")
    cuts = doc.get("cuts")
    if not isinstance(cuts, list):
        raise EditDocumentError("cuts must be a list")
    seen: set[str] = set()
    for cut in cuts:
        _validate_cut(cut, word_count)
        if cut["id"] in seen:
            raise EditDocumentError(f"duplicate cut id {cut['id']}")
        seen.add(cut["id"])
    overlays = doc.get("overlays")
    if not isinstance(overlays, list):
        raise EditDocumentError("overlays must be a list")
    seen_o: set[str] = set()
    for ov in overlays:
        _validate_overlay(ov, word_count)
        if ov["id"] in seen_o:
            raise EditDocumentError(f"duplicate overlay id {ov['id']}")
        seen_o.add(ov["id"])
    for key, check in (("effects", _validate_effect), ("layouts", _validate_layout)):
        items = doc.get(key)
        if not isinstance(items, list):
            raise EditDocumentError(f"{key} must be a list")
        ids: set[str] = set()
        for item in items:
            check(item, word_count)
            if item["id"] in ids:
                raise EditDocumentError(f"duplicate {key[:-1]} id {item['id']}")
            ids.add(item["id"])
    captions = doc.get("captions")
    if not isinstance(captions, dict) or not isinstance(captions.get("enabled"), bool):
        raise EditDocumentError("captions must be an object with a boolean 'enabled'")
    return doc
