"""The quality gate's checks (VID1-08 spec section 2), as pure functions.

Each check reads measurements the run took (``quality_service``) and returns
findings: ``{rule, severity, item_id, at_ms, region, detail, params}``.
``region`` is a box in canvas fractions (``x, y, w, h``) or ``None``;
``params`` carries the numbers a translated message needs. Every threshold
comes from the rulebook (``video-quality/config/rulebook.yaml``), never from
Python (Rule 12).

A keyframe measurement, as the probe script returns it::

    {"item_id", "template", "at_ms", "moment", "canvas": {"w", "h"},
     "elements": [{"text", "role", "box": {"x","y","w","h"} (px),
                   "font_px", "color": [r,g,b,a], "opacity",
                   "overflow": bool, "clipped": bool}],
     "contrast": [{"index", "ratio", "large"}]}   # filled after compositing
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from agntspace.video import facts

__all__ = [
    "RulebookError", "check_camera_box", "check_captions", "check_contrast", "check_dead_stretch",
    "check_effects_budget", "check_facts", "check_motion", "check_on_screen_words", "check_overflow",
    "check_overlap", "check_safe_area", "check_text_size", "contrast_ratio", "load_rulebook", "measure_contrast",
    "relative_luminance",
    "statement",
]

CHECK_KINDS = ("code", "vision", "none")
SEVERITIES = ("fail", "warn")


class RulebookError(ValueError):
    pass


def load_rulebook(raw: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """The rules, each validated: a known check kind and severity, a title
    and a source. A rule without a source is refused, not defaulted."""
    rules = (raw or {}).get("rules")
    if not isinstance(rules, dict) or not rules:
        raise RulebookError("the rulebook has no rules")
    out: dict[str, dict[str, Any]] = {}
    for rid, rule in rules.items():
        if not isinstance(rule, dict):
            raise RulebookError(f"rule {rid}: must be a mapping")
        for key in ("title", "source"):
            if not str(rule.get(key) or "").strip():
                raise RulebookError(f"rule {rid}: needs a {key}")
        if rule.get("check") not in CHECK_KINDS:
            raise RulebookError(f"rule {rid}: check must be one of {', '.join(CHECK_KINDS)}")
        if rule.get("severity") not in SEVERITIES:
            raise RulebookError(f"rule {rid}: severity must be one of {', '.join(SEVERITIES)}")
        out[str(rid)] = dict(rule)
    return out


def _finding(rule: dict[str, Any], rid: str, *, item_id: str | None, at_ms: int | None,
             region: dict[str, float] | None, detail: str, **params: Any) -> dict[str, Any]:
    return {"rule": rid, "severity": rule["severity"], "item_id": item_id, "at_ms": at_ms,
            "region": region, "detail": detail, "params": params}


def _frac(box: dict[str, float], canvas: dict[str, Any]) -> dict[str, float]:
    w, h = float(canvas.get("w") or 1920), float(canvas.get("h") or 1080)
    return {"x": round(box["x"] / w, 4), "y": round(box["y"] / h, 4),
            "w": round(box["w"] / w, 4), "h": round(box["h"] / h, 4)}


def _visible(el: dict[str, Any]) -> bool:
    return float(el.get("opacity", 1.0)) >= 0.5 and el["box"]["w"] > 0 and el["box"]["h"] > 0


# ── brand kit motion ─────────────────────────────────────────────────────

def check_motion(kit: dict[str, Any], rules: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = []
    motion = kit.get("motion") or {}
    easing = rules.get("move_easing")
    if easing:
        forbidden = {str(f).replace(" ", "").lower() for f in easing.get("forbidden") or []}
        for key in ("ease_out", "ease_in"):
            if str(motion.get(key) or "").replace(" ", "").lower() in forbidden:
                found.append(_finding(easing, "move_easing", item_id=None, at_ms=None, region=None,
                                      detail=f"The brand kit's {key} is linear; moves should ease.", key=key))
    length = rules.get("move_length")
    if length:
        for key in ("enter_ms", "exit_ms", "stagger_ms"):
            span = length.get(key)
            value = motion.get(key)
            if isinstance(span, list) and len(span) == 2 and isinstance(value, (int, float)):
                lo, hi = span
                if not lo <= value <= hi:
                    found.append(_finding(length, "move_length", item_id=None, at_ms=None, region=None,
                                          detail=f"The brand kit's {key} is {value} ms; the rulebook says {lo}-{hi} ms.",
                                          key=key, value=value, low=lo, high=hi))
    return found


# ── keyframe geometry ────────────────────────────────────────────────────

def check_safe_area(kf: dict[str, Any], kit: dict[str, Any], rule: dict[str, Any]) -> list[dict[str, Any]]:
    canvas = kf["canvas"]
    kit_canvas = kit.get("canvas") or {}
    safe = kit.get("safe_area") or {}
    sx = float(safe.get("x_px") or 0) * float(canvas["w"]) / float(kit_canvas.get("width") or canvas["w"])
    sy = float(safe.get("y_px") or 0) * float(canvas["h"]) / float(kit_canvas.get("height") or canvas["h"])
    found = []
    for el in kf["elements"]:
        if not _visible(el):
            continue
        b = el["box"]
        if b["x"] < sx - 1 or b["y"] < sy - 1 or b["x"] + b["w"] > canvas["w"] - sx + 1 or b["y"] + b["h"] > canvas["h"] - sy + 1:
            found.append(_finding(rule, "safe_area", item_id=kf["item_id"], at_ms=kf["at_ms"], region=_frac(b, canvas),
                                  detail=f"“{el['text'][:40]}” reaches outside the title-safe area.", text=el["text"][:40]))
    return found


def check_text_size(kf: dict[str, Any], rule: dict[str, Any]) -> list[dict[str, Any]]:
    canvas = kf["canvas"]
    scale = min(float(canvas["w"]), float(canvas["h"])) / float(rule.get("reference_px") or 1080)
    found = []
    for el in kf["elements"]:
        if not _visible(el):
            continue
        headline = el.get("role") == "headline"
        need = float(rule["headline_min_px" if headline else "supporting_min_px"]) * scale
        if float(el.get("font_px") or 0) + 0.5 < need:
            found.append(_finding(rule, "text_size", item_id=kf["item_id"], at_ms=kf["at_ms"],
                                  region=_frac(el["box"], canvas),
                                  detail=f"“{el['text'][:40]}” is {el.get('font_px')} px; "
                                         f"{'a headline' if headline else 'supporting text'} needs at least {need:.0f} px.",
                                  text=el["text"][:40], size=el.get("font_px"), needed=round(need)))
    return found


def check_overflow(kf: dict[str, Any], rule: dict[str, Any]) -> list[dict[str, Any]]:
    canvas = kf["canvas"]
    found = []
    for el in kf["elements"]:
        if not _visible(el):
            continue
        if el.get("overflow") or el.get("clipped"):
            found.append(_finding(rule, "overflow", item_id=kf["item_id"], at_ms=kf["at_ms"],
                                  region=_frac(el["box"], canvas),
                                  detail=f"“{el['text'][:40]}” is cut off or does not fit its box.", text=el["text"][:40]))
    return found


def _intersects(a: dict[str, float], b: dict[str, float], tol: float) -> bool:
    return (a["x"] + tol < b["x"] + b["w"] and b["x"] + tol < a["x"] + a["w"]
            and a["y"] + tol < b["y"] + b["h"] and b["y"] + tol < a["y"] + a["h"])


def check_overlap(frames: list[dict[str, Any]], rule: dict[str, Any]) -> list[dict[str, Any]]:
    """``frames``: the keyframes of DIFFERENT items taken at the same moment
    (the run pairs them). Two text boxes from two items that intersect fail."""
    tol = float(rule.get("tolerance_px") or 0)
    found: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()
    for i, a in enumerate(frames):
        for b in frames[i + 1:]:
            if a["item_id"] == b["item_id"]:
                continue
            pair = tuple(sorted((a["item_id"], b["item_id"])))
            if pair in seen:
                continue
            for ea in a["elements"]:
                if not _visible(ea):
                    continue
                hit = next((eb for eb in b["elements"] if _visible(eb) and _intersects(ea["box"], eb["box"], tol)), None)
                if hit is not None:
                    seen.add(pair)  # type: ignore[arg-type]
                    found.append(_finding(rule, "overlap", item_id=a["item_id"], at_ms=a["at_ms"],
                                          region=_frac(ea["box"], a["canvas"]),
                                          detail=f"“{ea['text'][:30]}” overlaps “{hit['text'][:30]}” on screen.",
                                          other_item=b["item_id"], text=ea["text"][:30], other_text=hit["text"][:30]))
                    break
    return found


def check_camera_box(kf: dict[str, Any], protected: list[dict[str, float]], rule: dict[str, Any]) -> list[dict[str, Any]]:
    """``protected``: the areas (canvas fractions) where the presenter is at
    this moment: the camera box, or the centre of a full-frame passage."""
    canvas = kf["canvas"]
    covering = []
    for el in kf["elements"]:
        if not _visible(el):
            continue
        box = _frac(el["box"], canvas)
        if any(_intersects(box, area, 0.002) for area in protected):
            covering.append((el, box))
    if not covering:
        return []
    # One finding per visual: its text lines covering the presenter are one problem.
    x0 = min(b["x"] for _e, b in covering)
    y0 = min(b["y"] for _e, b in covering)
    x1 = max(b["x"] + b["w"] for _e, b in covering)
    y1 = max(b["y"] + b["h"] for _e, b in covering)
    region = {"x": round(x0, 4), "y": round(y0, 4), "w": round(x1 - x0, 4), "h": round(y1 - y0, 4)}
    first = covering[0][0]["text"][:40]
    return [_finding(rule, "camera_box", item_id=kf["item_id"], at_ms=kf["at_ms"], region=region,
                     detail=f"“{first}” covers the presenter.", text=first, lines=len(covering))]


# ── contrast ─────────────────────────────────────────────────────────────

def relative_luminance(rgb: Iterable[float]) -> float:
    def ch(c: float) -> float:
        c = c / 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = list(rgb)[:3]
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast_ratio(a: Iterable[float], b: Iterable[float]) -> float:
    la, lb = relative_luminance(a), relative_luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def measure_contrast(elements: list[dict[str, Any]], bare_png: bytes, background_png: bytes | None, *,
                     width: int, height: int, rule: dict[str, Any], stride: int = 2,
                     min_pixels: int = 12, percentile: float = 10.0) -> list[dict[str, Any]]:
    """For each visible text element: the contrast between its colour and
    what is behind it, read from the composited frame (the overlay with its
    text hidden, over the footage at that moment, or over black when no
    footage frame could be read). The ``percentile`` of the per-pixel ratios
    is reported, so a busy background is judged by its worst part, not its
    average."""
    from io import BytesIO

    from PIL import Image

    overlay = Image.open(BytesIO(bare_png)).convert("RGBA").resize((width, height))
    if background_png:
        base = Image.open(BytesIO(background_png)).convert("RGBA").resize((width, height))
    else:
        base = Image.new("RGBA", (width, height), (0, 0, 0, 255))
    comp = Image.alpha_composite(base, overlay).convert("RGB")
    px = comp.load()
    large_px = float(rule.get("large_px") or 24)
    large_bold_px = float(rule.get("large_bold_px") or 19)
    out: list[dict[str, Any]] = []
    for i, el in enumerate(elements):
        if not _visible(el):
            continue
        b = el["box"]
        x0, y0 = max(0, int(b["x"])), max(0, int(b["y"]))
        x1, y1 = min(width, int(b["x"] + b["w"])), min(height, int(b["y"] + b["h"]))
        r, g, bl, a = (list(el.get("color") or [0, 0, 0, 1]) + [1])[:4]
        alpha = max(0.0, min(1.0, float(a) * float(el.get("opacity", 1.0))))
        ratios = []
        for y in range(y0, y1, max(1, stride)):
            for x in range(x0, x1, max(1, stride)):
                bg = px[x, y]
                text = [alpha * c + (1 - alpha) * k for c, k in zip((r, g, bl), bg, strict=True)]
                ratios.append(contrast_ratio(text, bg))
        if len(ratios) < min_pixels:
            continue
        ratios.sort()
        k = min(len(ratios) - 1, max(0, int(len(ratios) * percentile / 100.0)))
        font = float(el.get("font_px") or 0)
        large = font >= large_px or (int(el.get("font_weight") or 400) >= 700 and font >= large_bold_px)
        out.append({"index": i, "ratio": round(ratios[k], 2), "large": large})
    return out


def check_contrast(kf: dict[str, Any], rule: dict[str, Any]) -> list[dict[str, Any]]:
    canvas = kf["canvas"]
    found = []
    for c in kf.get("contrast") or []:
        el = kf["elements"][c["index"]]
        need = float(rule["large_min_ratio"] if c.get("large") else rule["min_ratio"])
        if c.get("ratio") is not None and float(c["ratio"]) + 1e-6 < need:
            found.append(_finding(rule, "contrast", item_id=kf["item_id"], at_ms=kf["at_ms"],
                                  region=_frac(el["box"], canvas),
                                  detail=f"“{el['text'][:40]}” has contrast {c['ratio']:.1f}:1 against what is behind it; "
                                         f"it needs {need:g}:1.",
                                  text=el["text"][:40], ratio=round(float(c["ratio"]), 2), needed=need))
    return found


# ── the edit ─────────────────────────────────────────────────────────────

def check_captions(cues: list[Any], rule: dict[str, Any]) -> list[dict[str, Any]]:
    found = []
    for i, cue in enumerate(cues):
        lines = list(getattr(cue, "lines", None) or [])
        text = " ".join(lines)
        secs = max(0.001, (cue.end_ms - cue.start_ms) / 1000)
        cps = len(text) / secs
        problem = None
        if len(lines) > int(rule["max_lines"]):
            problem = f"has {len(lines)} lines; at most {rule['max_lines']}"
        elif any(len(line) > int(rule["max_chars_per_line"]) for line in lines):
            problem = f"has a line longer than {rule['max_chars_per_line']} characters"
        elif cps > float(rule["max_chars_per_second"]):
            problem = f"asks for {cps:.0f} characters a second; at most {rule['max_chars_per_second']}"
        if problem:
            found.append(_finding(rule, "captions", item_id=None, at_ms=cue.start_ms, region=None,
                                  detail=f"Caption {i + 1} {problem}.", caption=i + 1))
    return found


def check_on_screen_words(items: list[dict[str, Any]], words: list[dict[str, Any]], rule: dict[str, Any]) -> list[dict[str, Any]]:
    """``items``: ``{item_id, at_ms, text, start_word, end_word}`` for each
    overlay's free text. Long lines read as sentences; a long run of the
    narration repeated on screen splits attention (Mayer, redundancy)."""
    found = []
    max_words, run = int(rule["max_words"]), int(rule["max_shared_run"])
    for it in items:
        toks = facts.tokens(it["text"])
        if len(toks) > max_words:
            found.append(_finding(rule, "on_screen_words", item_id=it["item_id"], at_ms=it["at_ms"], region=None,
                                  detail=f"“{it['text'][:50]}” is {len(toks)} words on screen; key words read better.",
                                  words=len(toks), most=max_words))
            continue
        lo = max(0, int(it["start_word"]) - 10)
        hi = min(len(words), int(it["end_word"]) + 11)
        spoken = facts.tokens(" ".join(str(w.get("text") or "") for w in words[lo:hi]))
        if len(toks) >= run and any(spoken[i:i + run] == toks[j:j + run]
                                    for j in range(len(toks) - run + 1) for i in range(len(spoken) - run + 1)):
            found.append(_finding(rule, "on_screen_words", item_id=it["item_id"], at_ms=it["at_ms"], region=None,
                                  detail=f"“{it['text'][:50]}” repeats the narration word for word.", repeats=True))
    return found


def _length(ms: int) -> str:
    s = max(0, round(ms / 1000))
    return f"{s // 60} min {s % 60:02d} s" if s >= 60 else f"{s} s"


def check_effects_budget(*, overlays: int, effects: int, edited_ms: int, max_overlays: int, max_effects: int,
                         rule: dict[str, Any]) -> list[dict[str, Any]]:
    """``max_*`` are the budgets the draft itself is held to for this length
    (``VisualsDraftService._budget`` / ``_effect_budget``), so the gate and
    the draft cannot disagree about how many is too many."""
    found = []
    for kind, count, most in (("overlays", overlays, max_overlays), ("effects", effects, max_effects)):
        if most and count > most:
            found.append(_finding(rule, "effects_budget", item_id=None, at_ms=None, region=None,
                                  detail=f"{count} {kind} in {_length(edited_ms)}; the budget for this length is {most}.",
                                  kind=kind, count=count, budget=most, edited_ms=edited_ms))
    return found


def check_dead_stretch(events: list[int], edited_ms: int, rule: dict[str, Any]) -> list[dict[str, Any]]:
    """``events``: output times (ms) where something visual changes: an
    overlay or effect starts or ends, a layout changes, a cut joins."""
    limit = int(rule["max_ms"])
    points = sorted({0, edited_ms, *[max(0, min(edited_ms, int(t))) for t in events]})
    found = []
    for a, b in zip(points, points[1:], strict=False):
        if b - a > limit:
            found.append(_finding(rule, "dead_stretch", item_id=None, at_ms=a, region=None,
                                  detail=f"Nothing changes on screen from {a / 1000:.0f} s to {b / 1000:.0f} s "
                                         f"(footage motion not measured).", start_ms=a, end_ms=b))
    return found


def check_facts(overlays: list[dict[str, Any]], templates: dict[str, Any], words: list[dict[str, Any]],
                at_ms: dict[str, int | None], rule: dict[str, Any]) -> list[dict[str, Any]]:
    found = []
    any_text = bool(rule.get("numbers_in_any_text", True))
    for ov in overlays:
        if ov.get("status") != "applied":
            continue
        spec = templates.get(ov.get("template"))
        if spec is None:
            continue
        for p in facts.origin_problems(ov, spec, words, numbers_in_any_text=any_text):
            found.append(_finding(rule, "fact_origin", item_id=ov["id"], at_ms=at_ms.get(ov["id"]), region=None,
                                  detail=p["detail"], param=p["param"], reason=p["reason"], kind=p.get("kind")))
    return found


# ── what the draft says about itself ─────────────────────────────────────

def statement(rules: dict[str, dict[str, Any]], *, measured: set[str], looked_at: set[str],
              notes: dict[str, str] | None = None) -> dict[str, list[dict[str, str]]]:
    """Three honest lists. A ``code`` rule the run could not measure, or a
    ``vision`` rule the vision pass did not look at, lands in
    ``not_checked`` with the reason, never in ``measured``."""
    notes = notes or {}
    out: dict[str, list[dict[str, str]]] = {"measured": [], "looked_at": [], "not_checked": []}
    for rid, rule in rules.items():
        row = {"rule": rid, "title": str(rule["title"]), "source": str(rule["source"])}
        if rid in measured:
            out["measured"].append(row)
        elif rid in looked_at:
            out["looked_at"].append(row)
        else:
            out["not_checked"].append({**row, "why": notes.get(rid) or (
                "Checked at render, not before the draft." if rule["check"] == "none" else "Not run.")})
    return out
