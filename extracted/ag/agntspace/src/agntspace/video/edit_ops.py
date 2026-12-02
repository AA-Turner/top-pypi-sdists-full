"""Typed operations on the edit document (VID1-02 spec section 2.3).

``apply_ops(document, ops, author=..., word_count=...)`` returns a NEW document
and never mutates its input, so a refused batch leaves the head untouched and
one write is one revision (all ops or none).

The author of every cut comes from the CALLER (the route says ``user``, the
draft job says ``engine`` or ``agent``), never from the op itself: a request
body cannot claim the agent made a cut.

Overlapping applied cuts are merged into one cut whose reasons and authors are
kept as lists (spec 2.1). Two cuts that share only a kept word between them
(``a.before_word == b.after_word``) are separate: that word is still heard.
"""

from __future__ import annotations

import copy
from typing import Any

from agntspace.video.edit_schema import (
    AUTHORS,
    CUT_REASONS,
    EditDocumentError,
    new_cut_id,
    new_effect_id,
    new_layout_id,
    new_overlay_id,
    upgrade_document,
    validate_document,
)

__all__ = ["EFFECT_OPS", "LAYOUT_OPS", "OP_KINDS", "OVERLAY_OPS", "EditOpError", "apply_ops", "applied_cuts",
           "applied_effects", "applied_overlays", "merge_applied"]

# arch:deterministic — the closed set of operation names the routes and tools accept.
OVERLAY_OPS = ("add_overlay", "update_overlay", "remove_overlay", "restore_overlay")
EFFECT_OPS = ("add_effect", "update_effect", "remove_effect", "restore_effect")
LAYOUT_OPS = ("set_layout", "remove_layout", "restore_layout")
OP_KINDS = ("cut", "restore", "recut", "set_captions", *OVERLAY_OPS, *EFFECT_OPS, *LAYOUT_OPS)
_TEXT_MAX = 300  # arch:deterministic — storage bound on a free-text reason, not a content rule


class EditOpError(ValueError):
    """An operation that cannot be applied, with a reason the caller can show."""

    def __init__(self, reason: str, detail: str) -> None:
        super().__init__(detail)
        self.reason = reason
        self.detail = detail


def applied_cuts(doc: dict[str, Any]) -> list[dict[str, Any]]:
    return [c for c in doc.get("cuts", []) if c.get("status") == "applied"]


def applied_overlays(doc: dict[str, Any]) -> list[dict[str, Any]]:
    return [o for o in doc.get("overlays", []) if o.get("status") == "applied"]


def applied_effects(doc: dict[str, Any]) -> list[dict[str, Any]]:
    return [e for e in doc.get("effects", []) if e.get("status") == "applied"]


def _reasons(cut: dict[str, Any]) -> list[str]:
    return list(cut.get("reasons") or [cut["reason"]])


def _authors(cut: dict[str, Any]) -> list[str]:
    return list(cut.get("authors") or [cut["author"]])


def merge_applied(cuts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Merge overlapping APPLIED cuts; restored cuts pass through untouched.

    Two applied cuts overlap when their open word-gap intervals
    ``(after_word, before_word)`` intersect. The merged cut keeps the id of the
    earliest, the union of reasons and authors in first-seen order, and the
    details joined. ``keep_ms`` (a pause the cut leaves) survives only when
    every part asked for it, as the smallest value: merging must never leave
    MORE silence than one of its parts would.
    """
    restored = [c for c in cuts if c.get("status") != "applied"]
    applied = sorted((c for c in cuts if c.get("status") == "applied"),
                     key=lambda c: (c["after_word"], c["before_word"]))
    merged: list[dict[str, Any]] = []
    for cut in applied:
        if merged and cut["after_word"] < merged[-1]["before_word"]:
            last = merged[-1]
            last["before_word"] = max(last["before_word"], cut["before_word"])
            for r in _reasons(cut):
                if r not in last["reasons"]:
                    last["reasons"].append(r)
            for a in _authors(cut):
                if a not in last["authors"]:
                    last["authors"].append(a)
            if cut.get("detail") and cut["detail"] not in (last.get("detail") or ""):
                last["detail"] = "; ".join(d for d in (last.get("detail"), cut["detail"]) if d)
            ka, kb = last.get("keep_ms"), cut.get("keep_ms")
            last["keep_ms"] = min(ka, kb) if ka is not None and kb is not None else None
            if last["keep_ms"] is None:
                last.pop("keep_ms", None)
            continue
        fresh = dict(cut)
        fresh["reasons"] = _reasons(cut)
        fresh["authors"] = _authors(cut)
        fresh["reason"] = fresh["reasons"][0]
        fresh["author"] = fresh["authors"][0]
        merged.append(fresh)
    for cut in merged:
        cut["reason"] = cut["reasons"][0]
        cut["author"] = cut["authors"][0]
    return merged + restored


def _find(doc: dict[str, Any], cut_id: Any) -> dict[str, Any]:
    for cut in doc["cuts"]:
        if cut["id"] == cut_id:
            return cut
    raise EditOpError("video_edit_unknown_cut", f"There is no cut {cut_id!r} in this edit.")


def _int(op: dict[str, Any], key: str) -> int:
    value = op.get(key)
    if not isinstance(value, int) or isinstance(value, bool):
        raise EditOpError("video_edit_bad_op", f"'{key}' must be a whole number.")
    return value


def _find_overlay(doc: dict[str, Any], oid: Any) -> dict[str, Any]:
    for ov in doc["overlays"]:
        if ov["id"] == oid:
            return ov
    raise EditOpError("video_overlay_unknown", f"There is no overlay {oid!r} in this edit.")


def _template(templates: Any, name: Any) -> Any:
    if templates is None:
        raise EditOpError("video_overlay_bad_template", "The template library is not available here.")
    spec = templates.get(name) if isinstance(name, str) else None
    if spec is None:
        known = ", ".join(sorted(templates)) or "none"
        raise EditOpError("video_overlay_bad_template", f"There is no template {name!r}; use one of {known}.")
    return spec


def _params(spec: Any, params: Any) -> dict[str, Any]:
    from agntspace.video.templates import TemplateParamError, validate_params

    try:
        return validate_params(spec, params)
    except TemplateParamError as exc:
        raise EditOpError("video_overlay_bad_params", exc.detail) from None


def _words(op: dict[str, Any], word_count: int, start: int | None = None, end: int | None = None) -> tuple[int, int]:
    a = _int(op, "start_word") if "start_word" in op else start
    b = _int(op, "end_word") if "end_word" in op else end
    if a is None or b is None or not (0 <= a <= b < word_count):
        raise EditOpError("video_edit_bad_range",
                          f"Words need 0 <= start_word <= end_word < {word_count}; got {a} and {b}.")
    return a, b


def _ms(op: dict[str, Any], key: str, default: int) -> int:
    if key not in op or op[key] is None:
        return default
    return max(0, _int(op, key))


def _apply_overlay(doc: dict[str, Any], op: dict[str, Any], *, author: str, word_count: int, templates: Any) -> None:
    kind = op["op"]
    if kind == "add_overlay":
        spec = _template(templates, op.get("template"))
        a, b = _words(op, word_count)
        doc["overlays"].append({
            "id": new_overlay_id(), "template": spec.id, "params": _params(spec, op.get("params")),
            "start_word": a, "end_word": b, "lead_ms": _ms(op, "lead_ms", 0), "hold_ms": _ms(op, "hold_ms", 0),
            "author": author, "status": "applied", "why": str(op.get("why") or "")[:_TEXT_MAX],
            "wild_card": bool(op.get("wild_card")),
        })
        return
    ov = _find_overlay(doc, op.get("overlay_id"))
    if kind == "update_overlay":
        name = op.get("template", ov["template"])
        spec = _template(templates, name)
        if "params" in op or name != ov["template"]:
            ov["params"] = _params(spec, op.get("params", ov["params"]))
        ov["template"] = spec.id
        ov["start_word"], ov["end_word"] = _words(op, word_count, ov["start_word"], ov["end_word"])
        ov["lead_ms"], ov["hold_ms"] = _ms(op, "lead_ms", ov.get("lead_ms", 0)), _ms(op, "hold_ms", ov.get("hold_ms", 0))
        if "why" in op:
            ov["why"] = str(op.get("why") or "")[:_TEXT_MAX]
        return
    want, have = ("removed", "applied") if kind == "remove_overlay" else ("applied", "removed")
    if ov["status"] != have:
        verb = "remove" if kind == "remove_overlay" else "restore"
        raise EditOpError("video_edit_bad_state", f"Overlay {ov['id']} is already {ov['status']}; nothing to {verb}.")
    ov["status"] = want


def _find_item(items: list[dict[str, Any]], iid: Any, reason: str, label: str) -> dict[str, Any]:
    for item in items:
        if item["id"] == iid:
            return item
    raise EditOpError(reason, f"There is no {label} {iid!r} in this edit.")


def _toggle(item: dict[str, Any], kind: str, label: str) -> None:
    want, have = ("removed", "applied") if kind.startswith("remove_") else ("applied", "removed")
    if item["status"] != have:
        verb = "remove" if kind.startswith("remove_") else "restore"
        raise EditOpError("video_edit_bad_state", f"{label} {item['id']} is already {item['status']}; nothing to {verb}.")
    item["status"] = want


def _effect_checked(kind: Any, params: Any, region: Any, effects: Any) -> tuple[str, dict[str, Any], dict[str, float]]:
    from agntspace.video.effects import EffectParamError, check_region, validate_params

    rules = (effects or {}).get("rules") or {}
    try:
        p = validate_params(str(kind or ""), params, rules)
        r = check_region(region, rules, (effects or {}).get("protected"))
    except EffectParamError as exc:
        raise EditOpError(exc.reason, exc.detail) from None
    return str(kind), p, r


def _apply_effect(doc: dict[str, Any], op: dict[str, Any], *, author: str, word_count: int, effects: Any) -> None:
    kind = op["op"]
    if kind == "add_effect":
        etype, params, region = _effect_checked(op.get("type"), op.get("params"), op.get("region"), effects)
        a, b = _words(op, word_count)
        doc["effects"].append({
            "id": new_effect_id(), "type": etype, "region": region, "params": params,
            "start_word": a, "end_word": b, "lead_ms": _ms(op, "lead_ms", 0), "hold_ms": _ms(op, "hold_ms", 0),
            "author": author, "status": "applied", "why": str(op.get("why") or "")[:_TEXT_MAX],
            "wild_card": bool(op.get("wild_card")),
        })
        return
    ef = _find_item(doc["effects"], op.get("effect_id"), "video_effect_unknown", "effect")
    if kind == "update_effect":
        etype = op.get("type", ef["type"])
        params = op.get("params", ef["params"] if etype == ef["type"] else {})
        etype, params, region = _effect_checked(etype, params, op.get("region", ef["region"]), effects)
        ef["type"], ef["params"], ef["region"] = etype, params, region
        ef["start_word"], ef["end_word"] = _words(op, word_count, ef["start_word"], ef["end_word"])
        ef["lead_ms"], ef["hold_ms"] = _ms(op, "lead_ms", ef.get("lead_ms", 0)), _ms(op, "hold_ms", ef.get("hold_ms", 0))
        if "why" in op:
            ef["why"] = str(op.get("why") or "")[:_TEXT_MAX]
        return
    _toggle(ef, kind, "Effect")


def _apply_layout(doc: dict[str, Any], op: dict[str, Any], *, author: str, word_count: int) -> None:
    from agntspace.video.edit_schema import LAYOUT_MODES

    kind = op["op"]
    if kind == "set_layout":
        mode = op.get("mode")
        if mode not in LAYOUT_MODES:
            raise EditOpError("video_edit_bad_op", f"mode must be one of {', '.join(LAYOUT_MODES)}.")
        a, b = _words(op, word_count)
        doc["layouts"].append({"id": new_layout_id(), "mode": mode, "start_word": a, "end_word": b,
                               "author": author, "status": "applied"})
        return
    _toggle(_find_item(doc["layouts"], op.get("layout_id"), "video_layout_unknown", "layout"), kind, "Layout")


def _check_zoom_overlap(doc: dict[str, Any]) -> None:
    """At most one zoom on any word: two zooms at once have no single framing."""
    zooms = sorted((e for e in doc["effects"] if e["type"] == "zoom" and e["status"] == "applied"),
                   key=lambda e: e["start_word"])
    for prev, cur in zip(zooms, zooms[1:], strict=False):
        if cur["start_word"] <= prev["end_word"]:
            raise EditOpError("video_effect_overlap",
                              f"Zoom {cur['id']} overlaps zoom {prev['id']} on the same words; only one zoom at a time.")


def _apply_one(doc: dict[str, Any], op: Any, *, author: str, word_count: int, templates: Any = None,
               effects: Any = None) -> None:
    if not isinstance(op, dict):
        raise EditOpError("video_edit_bad_op", "Each operation must be an object.")
    kind = op.get("op")
    if kind in OVERLAY_OPS:
        _apply_overlay(doc, op, author=author, word_count=word_count, templates=templates)
    elif kind in EFFECT_OPS:
        _apply_effect(doc, op, author=author, word_count=word_count, effects=effects)
    elif kind in LAYOUT_OPS:
        _apply_layout(doc, op, author=author, word_count=word_count)
    elif kind == "cut":
        a, b = _int(op, "after_word"), _int(op, "before_word")
        if not (-1 <= a < b <= word_count):
            raise EditOpError("video_edit_bad_range",
                              f"A cut needs -1 <= after_word < before_word <= {word_count}; got {a} and {b}.")
        reason = op.get("reason") or ("user" if author == "user" else None)
        if reason not in CUT_REASONS:
            raise EditOpError("video_edit_bad_op", f"reason must be one of {', '.join(CUT_REASONS)}.")
        cut: dict[str, Any] = {"id": new_cut_id(), "after_word": a, "before_word": b, "reason": reason,
                               "reasons": [reason], "detail": str(op.get("detail") or "")[:300],
                               "author": author, "authors": [author], "status": "applied"}
        if op.get("keep_ms") is not None:
            cut["keep_ms"] = max(0, _int(op, "keep_ms"))
        doc["cuts"].append(cut)
    elif kind in ("restore", "recut"):
        cut = _find(doc, op.get("cut_id"))
        want, have = ("restored", "applied") if kind == "restore" else ("applied", "restored")
        if cut["status"] != have:
            raise EditOpError("video_edit_bad_state",
                              f"Cut {cut['id']} is already {cut['status']}; nothing to {kind}.")
        cut["status"] = want
    elif kind == "set_captions":
        enabled = op.get("enabled")
        if not isinstance(enabled, bool):
            raise EditOpError("video_edit_bad_op", "'enabled' must be true or false.")
        doc["captions"] = {"enabled": enabled, "style": str(op.get("style") or doc["captions"].get("style") or "default")}
    else:
        raise EditOpError("video_edit_bad_op", f"Unknown operation {kind!r}; use one of {', '.join(OP_KINDS)}.")


def apply_ops(doc: dict[str, Any], ops: list[Any], *, author: str, word_count: int,
              templates: Any = None, effects: Any = None) -> dict[str, Any]:
    """All ``ops`` applied to a copy of ``doc``, overlapping cuts merged, the
    result validated. ``templates`` (id → ``TemplateSpec``) is needed only by
    the overlay operations; ``effects`` (``{"rules": edit.yaml effects block,
    "protected": [boxes]}``) only by the effect operations. Raises
    :class:`EditOpError` and leaves ``doc`` as it was."""
    if author not in AUTHORS:
        raise EditOpError("video_edit_bad_op", f"author must be one of {', '.join(AUTHORS)}")
    if not isinstance(ops, list) or not ops:
        raise EditOpError("video_edit_bad_op", "Send at least one operation.")
    out = copy.deepcopy(upgrade_document(doc))
    for op in ops:
        _apply_one(out, op, author=author, word_count=word_count, templates=templates, effects=effects)
    out["cuts"] = merge_applied(out["cuts"])
    _check_zoom_overlap(out)
    try:
        return validate_document(out, word_count)
    except EditDocumentError as exc:
        raise EditOpError("video_edit_bad_op", str(exc)) from None
