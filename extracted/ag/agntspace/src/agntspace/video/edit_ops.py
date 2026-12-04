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

Edits by hand (VID1-15) add ``adjust_cut`` (move a cut's boundaries),
``move_passage`` / ``reset_order`` (play words in another order) and
``set_camera_box`` (two-file recordings), and ``update_overlay`` takes a
``transform`` (move and scale). Their limits come from the ``hand_edits``
block of the video-edit YAML, passed in by the caller.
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
    validate_region,
    validate_transform,
)

__all__ = ["EFFECT_OPS", "HAND_OPS", "LAYOUT_OPS", "OP_KINDS", "OVERLAY_OPS", "EditOpError", "apply_ops",
           "applied_cuts", "applied_effects", "applied_overlays", "merge_applied", "move_in_sequence"]

# arch:deterministic — the closed set of operation names the routes and tools accept.
OVERLAY_OPS = ("add_overlay", "update_overlay", "remove_overlay", "restore_overlay")
EFFECT_OPS = ("add_effect", "update_effect", "remove_effect", "restore_effect")
LAYOUT_OPS = ("set_layout", "remove_layout", "restore_layout")
HAND_OPS = ("adjust_cut", "move_passage", "reset_order", "set_camera_box", "set_audio", "set_music", "add_sfx",
            "remove_sfx")
OP_KINDS = ("cut", "restore", "recut", "set_captions", *OVERLAY_OPS, *EFFECT_OPS, *LAYOUT_OPS, *HAND_OPS)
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


def _origins(op: dict[str, Any], word_count: int) -> dict[str, dict[str, Any] | None]:
    """The op's ``origins`` (VID1-14): ``{param: origin}``, where ``None``
    clears a param's origin."""
    from agntspace.video.facts import validate_origins

    raw = op.get("origins")
    if raw is None:
        return {}
    if not isinstance(raw, dict):
        raise EditOpError("video_overlay_bad_origin", "origins must be an object of param: origin.")
    cleared = {str(k): None for k, v in raw.items() if v is None}
    try:
        given = validate_origins({k: v for k, v in raw.items() if v is not None}, word_count)
    except ValueError as exc:
        raise EditOpError("video_overlay_bad_origin", str(exc)) from None
    return {**cleared, **given}


def _person_origins(spec: Any, params: dict[str, Any], before: dict[str, Any] | None,
                    origins: dict[str, Any]) -> dict[str, Any]:
    """A fact the person typed or changed is theirs unless they pointed it at
    words: its origin becomes ``person`` (VID1-14 spec 5)."""
    from agntspace.video.facts import fact_params

    out = dict(origins)
    for name in fact_params(spec, params):
        if before is None or before.get(name) != params.get(name):
            out[name] = {"kind": "person"}
    return out


def _transform(value: Any, hand: dict[str, Any]) -> dict[str, float] | None:
    if value is None:
        return None
    try:
        t = validate_transform(value, (hand or {}).get("transform") or {})
    except EditDocumentError as exc:
        raise EditOpError("video_edit_bad_transform", str(exc)) from None
    return None if t == {"x": 0.0, "y": 0.0, "scale": 1.0} else t


def _apply_overlay(doc: dict[str, Any], op: dict[str, Any], *, author: str, word_count: int, templates: Any,
                   hand: dict[str, Any] | None = None) -> None:
    kind = op["op"]
    if kind == "add_overlay":
        spec = _template(templates, op.get("template"))
        a, b = _words(op, word_count)
        params = _params(spec, op.get("params"))
        given = _origins(op, word_count)
        origins = {k: v for k, v in given.items() if v is not None}
        if author == "user":
            origins = {**_person_origins(spec, params, None, {}), **origins}
        row = {
            "id": new_overlay_id(), "template": spec.id, "params": params,
            "start_word": a, "end_word": b, "lead_ms": _ms(op, "lead_ms", 0), "hold_ms": _ms(op, "hold_ms", 0),
            "author": author, "status": "applied", "why": str(op.get("why") or "")[:_TEXT_MAX],
            "wild_card": bool(op.get("wild_card")),
        }
        if origins:
            row["origins"] = origins
        doc["overlays"].append(row)
        return
    ov = _find_overlay(doc, op.get("overlay_id"))
    if kind == "update_overlay":
        name = op.get("template", ov["template"])
        spec = _template(templates, name)
        before = dict(ov.get("params") or {})
        if "params" in op or name != ov["template"]:
            ov["params"] = _params(spec, op.get("params", ov["params"]))
        given = _origins(op, word_count)
        origins = {**(ov.get("origins") or {}), **given}
        if author == "user" and ov["params"] != before:
            changed = {k: v for k, v in _person_origins(spec, ov["params"], before, {}).items() if k not in given}
            origins.update(changed)
        origins = {k: v for k, v in origins.items() if v is not None and k in ov["params"]}
        if origins:
            ov["origins"] = origins
        else:
            ov.pop("origins", None)
        ov["template"] = spec.id
        ov["start_word"], ov["end_word"] = _words(op, word_count, ov["start_word"], ov["end_word"])
        ov["lead_ms"], ov["hold_ms"] = _ms(op, "lead_ms", ov.get("lead_ms", 0)), _ms(op, "hold_ms", ov.get("hold_ms", 0))
        if "why" in op:
            ov["why"] = str(op.get("why") or "")[:_TEXT_MAX]
        if "transform" in op:
            t = _transform(op["transform"], hand or {})
            if t is None:
                ov.pop("transform", None)
            else:
                ov["transform"] = t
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


def _ranged_items(doc: dict[str, Any]) -> list[tuple[str, dict[str, Any]]]:
    return [(label, item) for key, label in (("overlays", "overlay"), ("effects", "effect"), ("layouts", "layout"))
            for item in doc.get(key) or [] if item.get("status") == "applied"]


def _pieces(sequence: list[list[int]] | None, word_count: int) -> list[list[int]]:
    return [list(p) for p in sequence] if sequence else [[0, word_count - 1]]


def _split_at(pieces: list[list[int]], word: int) -> list[list[int]]:
    """``pieces`` with the one holding ``word`` split so ``word`` starts a piece."""
    out: list[list[int]] = []
    for a, b in pieces:
        if a < word <= b:
            out += [[a, word - 1], [word, b]]
        else:
            out.append([a, b])
    return out


def _normalise(pieces: list[list[int]]) -> list[list[int]]:
    """Neighbouring pieces that are also neighbours in the recording joined."""
    out: list[list[int]] = []
    for a, b in pieces:
        if out and out[-1][1] + 1 == a:
            out[-1][1] = b
        else:
            out.append([a, b])
    return out


def move_in_sequence(sequence: list[list[int]] | None, word_count: int, start: int, end: int,
                     before: int) -> list[list[int]] | None:
    """The sequence after moving the words ``start..end`` (contiguous in the
    recording) to play just before word ``before`` (``word_count`` = at the
    end). ``None`` when the result is the recording's own order. Raises
    :class:`EditOpError` for a bad range or a move that changes nothing."""
    if not (0 <= start <= end < word_count) or not (0 <= before <= word_count):
        raise EditOpError("video_edit_bad_range",
                          f"A passage needs 0 <= start_word <= end_word < {word_count} and a place 0..{word_count}.")
    if start < before <= end:
        raise EditOpError("video_edit_bad_range", "A passage cannot be moved inside itself.")
    pieces = _pieces(sequence, word_count)
    for cut in (start, end + 1, before):
        if 0 < cut < word_count:
            pieces = _split_at(pieces, cut)
    moving = [p for p in pieces if start <= p[0] and p[1] <= end]
    rest = [p for p in pieces if not (start <= p[0] and p[1] <= end)]
    at = next((i for i, p in enumerate(rest) if p[0] == before), len(rest)) if before < word_count else len(rest)
    result = _normalise([*rest[:at], *moving, *rest[at:]])
    if result == _normalise(pieces):
        raise EditOpError("video_edit_passage_in_place", "Those words already play at that place.")
    return None if result == [[0, word_count - 1]] else result


def _apply_hand(doc: dict[str, Any], op: dict[str, Any], *, word_count: int, hand: dict[str, Any],
                layout: str | None) -> None:
    kind = op["op"]
    if kind == "adjust_cut":
        cut = _find(doc, op.get("cut_id"))
        if cut["status"] != "applied":
            raise EditOpError("video_edit_bad_state", f"Cut {cut['id']} is restored; cut it again before moving its edges.")
        a = _int(op, "after_word") if "after_word" in op else cut["after_word"]
        b = _int(op, "before_word") if "before_word" in op else cut["before_word"]
        if not (-1 <= a < b <= word_count):
            raise EditOpError("video_edit_bad_range",
                              f"A cut needs -1 <= after_word < before_word <= {word_count}; got {a} and {b}.")
        if (a, b) == (cut["after_word"], cut["before_word"]):
            raise EditOpError("video_edit_bad_range", f"Cut {cut['id']} already has those edges.")
        cut["after_word"], cut["before_word"] = a, b
        return
    if kind == "move_passage":
        a, b, before = _int(op, "start_word"), _int(op, "end_word"), _int(op, "before_word")
        for label, item in _ranged_items(doc):
            lo, hi = int(item["start_word"]), int(item["end_word"])
            if lo < a <= hi or lo <= b < hi or lo < before <= hi:
                raise EditOpError("video_edit_passage_splits_item",
                                  f"Moving words {a}-{b} would split {label} {item['id']} (words {lo}-{hi}); "
                                  "move the whole of it, or change its words first.")
        doc["sequence"] = move_in_sequence(doc.get("sequence"), word_count, a, b, before)
        return
    if kind == "set_audio":
        # VID1-18: the voice cleanup level, one of the YAML levels (``off`` included).
        level = op.get("cleanup")
        allowed = (hand or {}).get("voice_levels") or ["off"]
        if level not in allowed:
            raise EditOpError("video_voice_bad_level", f"cleanup must be one of {', '.join(allowed)}.")
        audio = dict(doc.get("audio") or {})
        if audio.get("cleanup", "off") == level:
            raise EditOpError("video_edit_bad_op", f"The voice cleanup is already {level}.")
        audio["cleanup"] = level
        doc["audio"] = audio
        return
    if kind == "set_music":
        # VID1-11: a music asset under the voice (or none), at a gain in the YAML range.
        audio = dict(doc.get("audio") or {})
        asset = op.get("asset")
        if asset in (None, ""):
            if not audio.get("music"):
                raise EditOpError("video_edit_bad_op", "There is no music to remove.")
            audio["music"] = None
        else:
            if not isinstance(asset, str) or not asset.startswith("va_") or not asset[3:].isalnum():
                raise EditOpError("video_sound_bad_music", "music needs an asset id like va_1a2b3c4d5e (a music asset).")
            lo, hi = (hand or {}).get("music_gain") or (-40.0, 0.0)
            gain = op.get("gain_db", -18)
            if not isinstance(gain, (int, float)) or isinstance(gain, bool) or not lo <= float(gain) <= hi:
                raise EditOpError("video_sound_bad_gain", f"gain_db must be between {lo} and {hi}.")
            audio["music"] = {"asset": asset, "gain_db": float(gain)}
        doc["audio"] = audio
        return
    if kind == "add_sfx":
        names = (hand or {}).get("sound_effects") or []
        sound = op.get("sound")
        if sound not in names:
            raise EditOpError("video_sound_unknown_effect", f"sound must be one of {', '.join(names) or 'none'}.")
        word = op.get("word")
        if not isinstance(word, int) or isinstance(word, bool) or not 0 <= word < word_count:
            raise EditOpError("video_edit_bad_range", f"word must be a word index from 0 to {word_count - 1}.")
        gain = op.get("gain_db", -6)
        if not isinstance(gain, (int, float)) or isinstance(gain, bool) or not -40 <= float(gain) <= 6:
            raise EditOpError("video_sound_bad_gain", "gain_db must be between -40 and 6.")
        audio = dict(doc.get("audio") or {})
        sfx = list(audio.get("sfx") or [])
        import secrets as _secrets

        sfx.append({"id": f"sx_{_secrets.token_hex(4)}", "sound": sound, "word": word, "gain_db": float(gain)})
        audio["sfx"] = sfx
        doc["audio"] = audio
        return
    if kind == "remove_sfx":
        audio = dict(doc.get("audio") or {})
        sfx = list(audio.get("sfx") or [])
        kept = [s for s in sfx if s.get("id") != op.get("sfx_id")]
        if len(kept) == len(sfx):
            raise EditOpError("video_edit_unknown_item", f"There is no sound effect {op.get('sfx_id')!r} in the edit.")
        audio["sfx"] = kept
        doc["audio"] = audio
        return
    if kind == "reset_order":
        if not doc.get("sequence"):
            raise EditOpError("video_edit_passage_in_place", "The words already play in the recording's order.")
        doc["sequence"] = None
        return
    # set_camera_box
    if layout == "one_file":
        raise EditOpError("video_edit_camera_fixed",
                          "In a one-file recording the presenter is part of the picture, so the camera box cannot move.")
    box = op.get("box")
    if box is not None:
        try:
            box = validate_region(box, min_size=float((hand or {}).get("camera_box_min", 0.05)))
        except EditDocumentError as exc:
            raise EditOpError("video_edit_bad_region", str(exc)) from None
    doc["camera_box"] = box


def _check_zoom_overlap(doc: dict[str, Any]) -> None:
    """At most one zoom on any word: two zooms at once have no single framing."""
    zooms = sorted((e for e in doc["effects"] if e["type"] == "zoom" and e["status"] == "applied"),
                   key=lambda e: e["start_word"])
    for prev, cur in zip(zooms, zooms[1:], strict=False):
        if cur["start_word"] <= prev["end_word"]:
            raise EditOpError("video_effect_overlap",
                              f"Zoom {cur['id']} overlaps zoom {prev['id']} on the same words; only one zoom at a time.")


def _apply_one(doc: dict[str, Any], op: Any, *, author: str, word_count: int, templates: Any = None,
               effects: Any = None, hand: dict[str, Any] | None = None, layout: str | None = None) -> None:
    if not isinstance(op, dict):
        raise EditOpError("video_edit_bad_op", "Each operation must be an object.")
    kind = op.get("op")
    if kind in OVERLAY_OPS:
        _apply_overlay(doc, op, author=author, word_count=word_count, templates=templates, hand=hand)
    elif kind in HAND_OPS:
        _apply_hand(doc, op, word_count=word_count, hand=hand or {}, layout=layout)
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
              templates: Any = None, effects: Any = None, hand: dict[str, Any] | None = None,
              layout: str | None = None) -> dict[str, Any]:
    """All ``ops`` applied to a copy of ``doc``, overlapping cuts merged, the
    result validated. ``templates`` (id → ``TemplateSpec``) is needed only by
    the overlay operations; ``effects`` (``{"rules": edit.yaml effects block,
    "protected": [boxes]}``) only by the effect operations; ``hand`` (the
    ``hand_edits`` YAML block) by transforms and the camera box; ``layout``
    (``one_file`` / ``two_files``) by ``set_camera_box``. Raises
    :class:`EditOpError` and leaves ``doc`` as it was."""
    if author not in AUTHORS:
        raise EditOpError("video_edit_bad_op", f"author must be one of {', '.join(AUTHORS)}")
    if not isinstance(ops, list) or not ops:
        raise EditOpError("video_edit_bad_op", "Send at least one operation.")
    out = copy.deepcopy(upgrade_document(doc))
    for op in ops:
        _apply_one(out, op, author=author, word_count=word_count, templates=templates, effects=effects,
                   hand=hand, layout=layout)
    out["cuts"] = merge_applied(out["cuts"])
    _check_zoom_overlap(out)
    try:
        return validate_document(out, word_count)
    except EditDocumentError as exc:
        raise EditOpError("video_edit_bad_op", str(exc)) from None
