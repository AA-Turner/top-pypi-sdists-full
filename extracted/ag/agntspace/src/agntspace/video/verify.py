"""The render's verification gate (VID1-02 spec 5.3), as pure checks.

Every render is checked before it counts as done. A check returns
``{"check", "ok", "reason", "detail"}``; a failing one carries the catalog
reason the Renders tab explains (spec 8). The measurements come from one
``ffprobe`` and one ``blackdetect``/``silencedetect`` pass over the output
(``render_service``); the checks themselves read only numbers, so each one is
unit-tested against crafted good and bad inputs.
"""

from __future__ import annotations

import re
from typing import Any

from agntspace.video.captions import Cue
from agntspace.video.edit_times import Span

__all__ = [
    "check_duration", "check_streams", "check_word_split", "check_captions", "check_gaps",
    "parse_black", "parse_stream_durations", "verdict",
]


def _result(check: str, ok: bool, reason: str = "", detail: str = "", **extra: Any) -> dict[str, Any]:
    return {"check": check, "ok": ok, "reason": "" if ok else reason, "detail": detail, **extra}


def check_duration(video_ms: int | None, expected_ms: int, fps: int, frames: int = 1) -> dict[str, Any]:
    tol = 1000 * max(1, frames) / fps
    if video_ms is None:
        return _result("duration", False, "render_duration_mismatch", "The rendered file has no video duration.")
    diff = abs(int(video_ms) - int(expected_ms))
    return _result("duration", diff <= tol, "render_duration_mismatch",
                   f"Rendered {video_ms} ms; the edit describes {expected_ms} ms (difference {diff} ms, allowed {tol:.0f}).",
                   measured_ms=int(video_ms), expected_ms=int(expected_ms))


def check_streams(video_ms: int | None, audio_ms: int | None, fps: int, frames: int = 1) -> dict[str, Any]:
    tol = 1000 * max(1, frames) / fps
    if video_ms is None or audio_ms is None:
        return _result("streams", False, "render_streams_mismatch", "The rendered file lacks a sound or a picture stream.")
    diff = abs(int(video_ms) - int(audio_ms))
    return _result("streams", diff <= tol, "render_streams_mismatch",
                   f"Picture {video_ms} ms, sound {audio_ms} ms (difference {diff} ms, allowed {tol:.0f}).")


def check_word_split(cuts: list[Span], words: list[dict[str, Any]]) -> dict[str, Any]:
    """No cut boundary lies strictly inside a kept word's time span. A word is
    kept when its middle is outside every cut."""
    def inside(t: int) -> bool:
        return any(c.start_ms <= t < c.end_ms for c in cuts)

    for w in words:
        a, b = int(w["start_ms"]), int(w["end_ms"])
        if inside((a + b) // 2):
            continue
        for c in cuts:
            for edge in (c.start_ms, c.end_ms):
                if a < edge < b:
                    return _result("word_integrity", False, "render_word_split",
                                   f"A cut at {edge} ms falls inside the kept word {w.get('text', '')!r} ({a}-{b} ms).",
                                   at_ms=edge)
    return _result("word_integrity", True, detail="No cut falls inside a kept word.")


def check_captions(cues: list[Cue], output_ms: int, fps: int) -> dict[str, Any]:
    tol = 1000 / fps
    last_end = -1
    for i, c in enumerate(cues):
        if c.end_ms <= c.start_ms or c.start_ms < last_end or c.end_ms > output_ms + tol:
            return _result("caption_sync", False, "render_caption_sync",
                           f"Caption {i + 1} ({c.start_ms}-{c.end_ms} ms) is out of order or past the end ({output_ms} ms).")
        last_end = c.end_ms
    return _result("caption_sync", True, detail=f"{len(cues)} captions, in order, inside the video.")


def _overlap(a: tuple[int, int], spans: list[tuple[int, int]]) -> int:
    return sum(max(0, min(a[1], b) - max(a[0], s)) for s, b in spans)


def check_gaps(black: list[tuple[int, int]], silent: list[tuple[int, int]], *, explained_black: list[tuple[int, int]],
               explained_silent: list[tuple[int, int]], max_black_ms: int, max_silence_ms: int) -> dict[str, Any]:
    """A black or silent stretch in the output longer than the limit fails
    unless the source has it too at that place (mapped through the edit):
    at least half of it must be covered by the explained spans."""
    for kind, spans, explained, limit in (("black", black, explained_black, max_black_ms),
                                          ("silent", silent, explained_silent, max_silence_ms)):
        for a, b in spans:
            if b - a <= limit:
                continue
            if _overlap((a, b), explained) * 2 >= (b - a):
                continue
            return _result("unexpected_gaps", False, "render_unexpected_gap",
                           f"A {kind} stretch from {a / 1000:.1f} s to {b / 1000:.1f} s that the edit does not explain.",
                           at_ms=a)
    return _result("unexpected_gaps", True, detail="No black or silent stretch the edit does not explain.")


def frame_match(output_rgb: bytes, overlay_rgba: bytes, *, alpha_min: int = 200) -> tuple[int, float]:
    """``(opaque pixels, mean difference)`` between an output frame (RGB) and
    the overlay frame (RGBA) at the same moment and size, over the pixels the
    overlay covers. A placed overlay matches where it is opaque."""
    n = min(len(output_rgb) // 3, len(overlay_rgba) // 4)
    count, total = 0, 0
    for i in range(n):
        if overlay_rgba[i * 4 + 3] < alpha_min:
            continue
        count += 1
        o, v = i * 3, i * 4
        total += (abs(output_rgb[o] - overlay_rgba[v]) + abs(output_rgb[o + 1] - overlay_rgba[v + 1])
                  + abs(output_rgb[o + 2] - overlay_rgba[v + 2]))
    return count, (total / (count * 3)) if count else 255.0


def check_overlays(results: list[dict[str, Any]], *, max_mean_diff: float) -> dict[str, Any]:
    """Every overlay drawn into the render is visible at its window's
    midpoint: it covers some pixels there and the output matches it."""
    for r in results:
        if r.get("opaque", 0) <= 0 or r.get("mean_diff", 255.0) > max_mean_diff:
            return _result("overlays_placed", False, "render_overlay_missing",
                           f"The {r.get('template')} overlay on “{r.get('words', '')}” is not visible at "
                           f"{r.get('at_ms', 0) / 1000:.1f} s in the rendered video.", at_ms=r.get("at_ms"))
    return _result("overlays_placed", True, detail=f"{len(results)} overlay(s) visible where their words are.")


def detail_level(gray: bytes, width: int) -> float:
    """Mean absolute difference between horizontally and vertically
    neighbouring pixels of a greyscale image (0-255): high for text and
    edges, near zero for a blurred or flat region."""
    if width <= 1 or not gray:
        return 0.0
    height = len(gray) // width
    total, count = 0, 0
    for y in range(height):
        row = y * width
        for x in range(width - 1):
            total += abs(gray[row + x] - gray[row + x + 1])
            count += 1
        if y + 1 < height:
            below = row + width
            for x in range(width):
                total += abs(gray[row + x] - gray[below + x])
                count += 1
    return total / count if count else 0.0


def check_blurs(results: list[dict[str, Any]], *, max_detail: float) -> dict[str, Any]:
    """Every blurred region is blurred in the rendered video at its window's
    midpoint: its detail is at most ``max_detail`` (VID1-16 spec 5). This is
    the privacy guarantee, so it fails the render."""
    measured = [r for r in results if not r.get("skipped")]
    unmeasured = len(results) - len(measured)
    for r in measured:
        if r.get("detail", 255.0) > max_detail:
            return _result("effects_placed", False, "render_blur_missing",
                           f"The region blurred on “{r.get('words', '')}” is not blurred at "
                           f"{r.get('at_ms', 0) / 1000:.1f} s in the rendered video "
                           f"(detail {r.get('detail')}, at most {max_detail} expected).", at_ms=r.get("at_ms"))
    note = f"; {unmeasured} not measured because a zoom moves them" if unmeasured else ""
    return _result("effects_placed", True,
                   detail=f"{len(measured)} blurred region(s) measured blurred where their words are{note}.")


def verdict(checks: list[dict[str, Any]]) -> dict[str, Any]:
    failed = [c for c in checks if not c["ok"]]
    return {"ok": not failed, "checks": checks, "reason": failed[0]["reason"] if failed else None}


# ── parsing FFmpeg's reports ───────────────────────────────────────────────

_BLACK = re.compile(r"black_start:\s*([\d.]+)\s+black_end:\s*([\d.]+)")  # arch:deterministic — FFmpeg blackdetect log format


def parse_black(stderr: str) -> list[tuple[int, int]]:
    return [(int(float(a) * 1000), int(float(b) * 1000)) for a, b in _BLACK.findall(stderr or "")]


def parse_stream_durations(probe: dict[str, Any]) -> tuple[int | None, int | None]:
    """``(video_ms, audio_ms)`` from ``ffprobe -show_streams -of json``."""
    video = audio = None
    for s in probe.get("streams") or []:
        try:
            d = int(float(s.get("duration")) * 1000)
        except (TypeError, ValueError):
            continue
        if s.get("codec_type") == "video" and video is None:
            video = d
        elif s.get("codec_type") == "audio" and audio is None:
            audio = d
    return video, audio
