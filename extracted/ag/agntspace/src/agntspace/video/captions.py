"""Captions for a render (VID1-02 spec 5.2): SRT and WebVTT from the kept
words, in output time.

A pure function over the words, the kept ranges the render used and the
``captions`` block of ``_meta/video-edit`` (Rule 12): at most ``max_lines``
lines of ``max_chars_per_line``, a cue ends at a sentence end, at a pause of
``break_on_pause_ms``, at a join between two kept ranges, when it would pass
``max_cue_ms`` or would not fit; a phrase end (comma and the like) ends a cue
that is already half full. A cue whose reading speed would pass
``max_chars_per_second``, or that is shorter than ``min_cue_ms``, is held
longer, never past the next cue.

Which characters end a sentence or a phrase is YAML, so a language whose
punctuation differs is a config change, not a code change (Rule 11).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from agntspace.video.edit_times import Span

__all__ = ["Cue", "build_cues", "to_srt", "to_vtt", "wrap_lines"]


@dataclass(frozen=True)
class Cue:
    start_ms: int
    end_ms: int
    lines: tuple[str, ...]

    @property
    def text(self) -> str:
        return "\n".join(self.lines)


def _range_of(t_ms: int, kept: list[Span]) -> int | None:
    for i, span in enumerate(kept):
        if span.start_ms <= t_ms < span.end_ms:
            return i
    return None


def _out(t_ms: int, kept: list[Span], idx: int) -> int:
    offset = sum(s.length_ms for s in kept[:idx])
    span = kept[idx]
    return offset + max(0, min(t_ms, span.end_ms) - span.start_ms)


def wrap_lines(text: str, max_chars: int, max_lines: int) -> tuple[str, ...] | None:
    """Split ``text`` into at most ``max_lines`` lines of at most
    ``max_chars``, as evenly as the words allow; ``None`` when it cannot fit.
    A single word longer than a line gets a line of its own."""
    words = text.split()
    if not words:
        return ()
    if len(text) <= max_chars:
        return (text,)
    if max_lines < 2:
        return None
    best: tuple[str, ...] | None = None
    best_score = None
    for cut in range(1, len(words)):
        a, b = " ".join(words[:cut]), " ".join(words[cut:])
        if len(a) > max_chars and cut > 1:
            break
        if len(b) > max_chars and len(words) - cut > 1:
            continue
        score = abs(len(a) - len(b))
        if best_score is None or score < best_score:
            best, best_score = (a, b), score
    return best


def build_cues(words: list[dict[str, Any]], kept: list[Span], cfg: dict[str, Any]) -> list[Cue]:
    max_lines = int(cfg.get("max_lines") or 2)
    max_chars = int(cfg.get("max_chars_per_line") or 42)
    cps = float(cfg.get("max_chars_per_second") or 20)
    max_cue = int(cfg.get("max_cue_ms") or 6000)
    min_cue = int(cfg.get("min_cue_ms") or 900)
    pause = int(cfg.get("break_on_pause_ms") or 450)
    hard = str(cfg.get("break_after") or ".!?")
    soft = str(cfg.get("soft_break_after") or ",;:")
    capacity = max_chars * max_lines

    # The kept words with their output times; a word belongs to the kept
    # range its middle falls in (a cut never enters a kept word).
    kept_words: list[tuple[int, int, str, int]] = []
    for w in words:
        text = str(w.get("text") or "").strip()
        if not text:
            continue
        mid = (int(w["start_ms"]) + int(w["end_ms"])) // 2
        idx = _range_of(mid, kept)
        if idx is None:
            continue
        kept_words.append((_out(int(w["start_ms"]), kept, idx), _out(int(w["end_ms"]), kept, idx), text, idx))

    # In output order: with passages moved (VID1-15) the recording's word
    # order is not the order they are heard in.
    kept_words.sort(key=lambda k: (k[0], k[1]))
    groups: list[list[tuple[int, int, str, int]]] = []
    current: list[tuple[int, int, str, int]] = []
    for item in kept_words:
        if current:
            prev = current[-1]
            text = " ".join(t for _, _, t, _ in current + [item])
            ends = prev[2][-1:]
            cut_join = item[3] != prev[3]
            if (cut_join or item[0] - prev[1] >= pause or ends in hard
                    or item[1] - current[0][0] > max_cue
                    or wrap_lines(text, max_chars, max_lines) is None
                    or (ends in soft and len(" ".join(t for _, _, t, _ in current)) >= capacity // 2)):
                groups.append(current)
                current = []
        current.append(item)
    if current:
        groups.append(current)

    cues: list[Cue] = []
    for i, group in enumerate(groups):
        text = " ".join(t for _, _, t, _ in group)
        lines = wrap_lines(text, max_chars, max_lines) or (text,)
        start, end = group[0][0], group[-1][1]
        want = max(end, start + min_cue, start + int(len(text) / cps * 1000))
        limit = groups[i + 1][0][0] if i + 1 < len(groups) else want
        end = max(end, min(want, limit))
        cues.append(Cue(start, max(end, start + 1), lines))
    return cues


def _stamp(ms: int, sep: str) -> str:
    ms = max(0, int(ms))
    h, rem = divmod(ms, 3_600_000)
    m, rem = divmod(rem, 60_000)
    s, frac = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d}{sep}{frac:03d}"


def to_srt(cues: list[Cue]) -> str:
    blocks = [f"{i}\n{_stamp(c.start_ms, ',')} --> {_stamp(c.end_ms, ',')}\n{c.text}\n" for i, c in enumerate(cues, 1)]
    return "\n".join(blocks)


def to_vtt(cues: list[Cue]) -> str:
    blocks = [f"{_stamp(c.start_ms, '.')} --> {_stamp(c.end_ms, '.')}\n{c.text}\n" for c in cues]
    return "WEBVTT\n\n" + "\n".join(blocks)
