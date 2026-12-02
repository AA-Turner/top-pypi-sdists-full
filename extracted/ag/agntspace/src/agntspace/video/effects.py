"""Footage effects and layouts (VID1-16 spec sections 2 to 4).

An effect acts on a region of the SCREEN picture (zoom, magnify, spotlight,
blur); a layout shows a word range as the camera full frame. Both are anchored
to inclusive word ranges, so their windows come from the same rule as the
overlays (``overlay_times.overlay_windows``) and a re-cut moves them with
their words.

Everything that is a choice lives in ``_meta/video-edit/config/edit.yaml``
``effects:``: each type's params with their limits and defaults, the
smallest region, the window limits and the agent's budget. This module only
checks values against those rules and computes windows.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from agntspace.video.edit_schema import EFFECT_TYPES, EditDocumentError, validate_region
from agntspace.video.edit_times import Span
from agntspace.video.overlay_times import overlay_windows

__all__ = ["EffectParamError", "effect_windows", "layout_windows", "overlaps", "rules_from", "validate_params"]


class EffectParamError(ValueError):
    def __init__(self, reason: str, detail: str) -> None:
        super().__init__(detail)
        self.reason = reason
        self.detail = detail


@dataclass(frozen=True)
class _WindowSpec:
    """What ``overlay_windows`` reads from a template, for an effect type."""

    track: int
    min_ms: int
    max_ms: int


def rules_from(cfg: dict[str, Any] | None) -> dict[str, Any]:
    """The ``effects:`` block of edit.yaml, with every type present."""
    block = dict((cfg or {}).get("effects") or {})
    types = dict(block.get("types") or {})
    for name in EFFECT_TYPES:
        types.setdefault(name, {})
    block["types"] = types
    return block


def _number(name: str, rule: dict[str, Any], value: Any) -> float | int:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise EffectParamError("video_effect_bad_params", f"'{name}' must be a number.")
    lo, hi = rule.get("min"), rule.get("max")
    if lo is not None and value < lo or hi is not None and value > hi:
        raise EffectParamError("video_effect_bad_params", f"'{name}' must be between {lo} and {hi}.")
    return value


def validate_params(kind: str, params: Any, rules: dict[str, Any]) -> dict[str, Any]:
    """``params`` for an effect of ``kind`` with defaults filled in; unknown
    keys and out-of-range values are refused with a reason."""
    if kind not in EFFECT_TYPES:
        raise EffectParamError("video_effect_bad_type", f"There is no effect {kind!r}; use one of {', '.join(EFFECT_TYPES)}.")
    spec = (rules.get("types") or {}).get(kind) or {}
    declared = spec.get("params") or {}
    given = params if isinstance(params, dict) else {}
    unknown = sorted(set(given) - set(declared))
    if unknown:
        raise EffectParamError("video_effect_bad_params", f"A {kind} effect has no setting {', '.join(unknown)}.")
    out: dict[str, Any] = {}
    for name, rule in declared.items():
        value = given.get(name, rule.get("default"))
        if value is None:
            continue
        if rule.get("type") == "choice":
            if value not in (rule.get("options") or []):
                raise EffectParamError("video_effect_bad_params",
                                       f"'{name}' must be one of {', '.join(map(str, rule.get('options') or []))}.")
            out[name] = value
        else:
            out[name] = _number(name, rule, value)
    return out


def check_region(region: Any, rules: dict[str, Any], protected: list[dict[str, float]] | None = None) -> dict[str, float]:
    """A valid region, not overlapping a protected box (the presenter's box in
    a one-file recording)."""
    try:
        r = validate_region(region, min_size=float(rules.get("min_region") or 0.0))
    except EditDocumentError as exc:
        raise EffectParamError("video_effect_bad_region", str(exc)) from None
    for box in protected or []:
        if overlaps(r, box):
            raise EffectParamError("video_effect_bad_region",
                                   "The region covers the presenter's box; effects act on the screen picture only.")
    return r


def overlaps(a: dict[str, float], b: dict[str, float]) -> bool:
    return (a["x"] < b["x"] + b["w"] and b["x"] < a["x"] + a["w"]
            and a["y"] < b["y"] + b["h"] and b["y"] < a["y"] + a["h"])


def _specs(rules: dict[str, Any]) -> dict[str, _WindowSpec]:
    window = rules.get("window") or {}
    out = {}
    for name in EFFECT_TYPES:
        spec = (rules.get("types") or {}).get(name) or {}
        out[f"effect:{name}"] = _WindowSpec(track=int(spec.get("track") or 10), min_ms=int(window.get("min_ms") or 0),
                                            max_ms=int(window.get("max_ms") or 0))
    out["layout:camera_full"] = _WindowSpec(track=100, min_ms=0, max_ms=0)
    return out


def effect_windows(effects: list[dict[str, Any]], words: list[dict[str, Any]], kept: list[Span],
                   rules: dict[str, Any]) -> list[dict[str, Any]]:
    """One window row per effect, in document order (``overlay_windows``
    shape). Each type has its own track, so only same-type effects shorten
    each other; zoom overlap is refused at the op instead."""
    shaped = [{**e, "template": f"effect:{e['type']}"} for e in effects]
    return overlay_windows(shaped, words, kept, _specs(rules))


def layout_windows(layouts: list[dict[str, Any]], words: list[dict[str, Any]], kept: list[Span]) -> list[dict[str, Any]]:
    shaped = [{**lay, "template": f"layout:{lay['mode']}", "lead_ms": 0, "hold_ms": 0} for lay in layouts]
    return overlay_windows(shaped, words, kept, _specs({}))


def hidden_by_layout(effect_row: dict[str, Any], layout_rows: list[dict[str, Any]]) -> bool:
    """An effect window entirely inside a camera-full passage acts on a
    picture nobody sees."""
    if effect_row.get("state") != "on":
        return False
    for lay in layout_rows:
        if lay.get("state") == "on" and lay["start_ms"] <= effect_row["start_ms"] and effect_row["end_ms"] <= lay["end_ms"]:
            return True
    return False
