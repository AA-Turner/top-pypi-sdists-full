"""Where each overlay sits on the edited timeline (VID1-03 spec 2.2).

One pure function, :func:`overlay_windows`, used by the Visuals tab, the
agent tool, the live preview and the render, so all four agree.

An overlay is anchored to an inclusive word range. Its window starts at the
first KEPT word of that range (minus ``lead_ms``) and ends at the last kept
word (plus ``hold_ms``), mapped through the kept ranges. Cut words inside the
range are simply skipped — the overlay runs across the join. An overlay
whose words were all cut is ``off_edit``: reported, never silently dropped.

A window shorter than its template's ``min_ms`` grows forward, but never into
the next window on the same track nor past the end; one longer than
``max_ms`` is held to ``max_ms``.
"""

from __future__ import annotations

from typing import Any

from agntspace.video.edit_times import Span

__all__ = ["overlay_windows", "to_output", "to_source"]


def _range_of(t_ms: int, kept: list[Span]) -> int | None:
    for i, span in enumerate(kept):
        if span.start_ms <= t_ms < span.end_ms:
            return i
    return None


def to_output(t_ms: int, kept: list[Span]) -> int | None:
    """An original (source) time in output time, or ``None`` inside a cut."""
    offset = 0
    for span in kept:
        if span.start_ms <= t_ms <= span.end_ms:
            return offset + (t_ms - span.start_ms)
        offset += span.length_ms
    return None


def to_source(out_ms: int, kept: list[Span]) -> int:
    """An output time back in source time (the end of the last range for a
    time past the end)."""
    offset = 0
    for span in kept:
        if out_ms <= offset + span.length_ms:
            return span.start_ms + max(0, out_ms - offset)
        offset += span.length_ms
    return kept[-1].end_ms if kept else 0


def _out_at(t_ms: int, kept: list[Span], idx: int) -> int:
    offset = sum(s.length_ms for s in kept[:idx])
    span = kept[idx]
    return offset + max(0, min(t_ms, span.end_ms) - span.start_ms)


def overlay_windows(overlays: list[dict[str, Any]], words: list[dict[str, Any]], kept: list[Span],
                    templates: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    """One entry per overlay (applied or not) in document order:
    ``{id, state, start_ms, end_ms, src_start_ms, src_end_ms, words}``.

    ``state`` is ``on`` (applied, with a window), ``off_edit`` (applied, every
    word cut), or ``removed``. Times are output milliseconds; ``src_*`` are
    the same window in source time, for the preview player."""
    total = sum(s.length_ms for s in kept)
    rows: list[dict[str, Any]] = []
    for ov in overlays:
        a, b = int(ov["start_word"]), int(ov["end_word"])
        text = " ".join(str(w.get("text") or "").strip() for w in words[a:b + 1]).strip()
        row: dict[str, Any] = {"id": ov["id"], "state": "removed", "start_ms": None, "end_ms": None,
                               "src_start_ms": None, "src_end_ms": None, "words": text}
        if ov.get("status") != "applied":
            rows.append(row)
            continue
        kept_idx = []
        for w in words[a:b + 1]:
            mid = (int(w["start_ms"]) + int(w["end_ms"])) // 2
            r = _range_of(mid, kept)
            if r is not None:
                kept_idx.append((w, r))
        if not kept_idx:
            row["state"] = "off_edit"
            rows.append(row)
            continue
        (first, fr), (last, lr) = kept_idx[0], kept_idx[-1]
        start = max(0, _out_at(int(first["start_ms"]), kept, fr) - int(ov.get("lead_ms") or 0))
        end = min(total, _out_at(int(last["end_ms"]), kept, lr) + int(ov.get("hold_ms") or 0))
        row.update(state="on", start_ms=start, end_ms=max(end, start + 1))
        rows.append(row)

    # Duration limits, per track, in time order.
    spec_of = templates or {}
    by_track: dict[int, list[tuple[dict[str, Any], dict[str, Any]]]] = {}
    for ov, row in zip(overlays, rows, strict=True):
        if row["state"] != "on":
            continue
        spec = spec_of.get(ov["template"])
        by_track.setdefault(int(getattr(spec, "track", 1) or 1), []).append((row, {
            "min": int(getattr(spec, "min_ms", 0) or 0), "max": int(getattr(spec, "max_ms", 0) or 0)}))
    for items in by_track.values():
        items.sort(key=lambda it: it[0]["start_ms"])
        for i, (row, lim) in enumerate(items):
            ceiling = items[i + 1][0]["start_ms"] if i + 1 < len(items) else total
            if lim["min"] and row["end_ms"] - row["start_ms"] < lim["min"]:
                row["end_ms"] = max(row["end_ms"], min(row["start_ms"] + lim["min"], ceiling, total))
            if lim["max"] and row["end_ms"] - row["start_ms"] > lim["max"]:
                row["end_ms"] = row["start_ms"] + lim["max"]
    for row in rows:
        if row["state"] == "on":
            row["src_start_ms"] = to_source(row["start_ms"], kept)
            row["src_end_ms"] = to_source(row["end_ms"], kept)
    return rows
