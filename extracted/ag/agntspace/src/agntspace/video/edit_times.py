"""From word anchors to times (VID1-02 spec section 2.1).

A cut ``(after_word, before_word)`` removes the span from the end of
``after_word`` to the start of ``before_word``. Padding from the ``video-edit``
YAML keeps a little of the speech either side, because transcripts end words
early: ``tail_ms`` after the last kept word ends, ``lead_ms`` before the next
kept word starts. A cut that asks to leave a pause (``keep_ms``, dead air)
keeps at least that much silence in total, split across both sides.

The computed cut NEVER enters a kept word: when padding leaves no room the cut
shrinks to nothing and is dropped, and so is any cut shorter than
``min_cut_ms`` (one frame by default), which a player could not skip anyway.

Everything here is a pure function over (words, duration, cuts, padding), so
the preview, the render, the captions and the verification gate compute the
same numbers from the same inputs.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

__all__ = ["Padding", "Span", "compute_cuts", "edited_ms", "kept_ranges", "map_to_output", "padding_from"]


@dataclass(frozen=True)
class Padding:
    lead_ms: int = 60
    tail_ms: int = 120
    min_cut_ms: int = 40


@dataclass(frozen=True)
class Span:
    start_ms: int
    end_ms: int
    cut_ids: tuple[str, ...] = ()

    @property
    def length_ms(self) -> int:
        return self.end_ms - self.start_ms


def padding_from(cfg: dict[str, Any]) -> Padding:
    """The ``padding`` block of the video-edit YAML. Missing keys keep the
    defaults the spec names, so a partial vault override cannot zero them."""
    pad = (cfg or {}).get("padding") or {}
    base = Padding()
    return Padding(lead_ms=int(pad.get("lead_ms", base.lead_ms)),
                   tail_ms=int(pad.get("tail_ms", base.tail_ms)),
                   min_cut_ms=int(pad.get("min_cut_ms", base.min_cut_ms)))


def _cut_span(cut: dict[str, Any], words: list[dict[str, Any]], duration_ms: int, pad: Padding) -> tuple[int, int]:
    a, b = int(cut["after_word"]), int(cut["before_word"])
    n = len(words)
    tail, lead = pad.tail_ms, pad.lead_ms
    keep = cut.get("keep_ms")
    if keep is not None:
        # Leave at least ``keep`` of silence in total: what the padding does
        # not already keep is added, split evenly when both sides are speech.
        base = (tail if a >= 0 else 0) + (lead if b < n else 0)
        extra = max(0, int(keep) - base)
        if a >= 0 and b < n:
            tail += extra // 2
            lead += extra - extra // 2
        elif a >= 0:
            tail += extra
        elif b < n:
            lead += extra
    start = int(words[a]["end_ms"]) + tail if a >= 0 else 0
    end = int(words[b]["start_ms"]) - lead if b < n else int(duration_ms)
    # Never enter a kept word, whatever the padding says.
    if a >= 0:
        start = max(start, int(words[a]["end_ms"]))
    if b < n:
        end = min(end, int(words[b]["start_ms"]))
    return max(0, start), min(int(duration_ms), end)


def compute_cuts(doc: dict[str, Any], words: list[dict[str, Any]], duration_ms: int, pad: Padding) -> list[Span]:
    """The applied cuts as time spans, overlapping spans unioned, sub-frame
    spans dropped, in order."""
    raw: list[tuple[int, int, str]] = []
    for cut in doc.get("cuts", []):
        if cut.get("status") != "applied":
            continue
        start, end = _cut_span(cut, words, duration_ms, pad)
        if end - start >= max(1, pad.min_cut_ms):
            raw.append((start, end, cut["id"]))
    raw.sort()
    spans: list[Span] = []
    for start, end, cid in raw:
        if spans and start <= spans[-1].end_ms:
            last = spans[-1]
            spans[-1] = Span(last.start_ms, max(last.end_ms, end), (*last.cut_ids, cid))
        else:
            spans.append(Span(start, end, (cid,)))
    return spans


def kept_ranges(cuts: list[Span], duration_ms: int) -> list[Span]:
    """The complement of ``cuts`` inside ``[0, duration_ms)``."""
    out: list[Span] = []
    pos = 0
    for span in cuts:
        if span.start_ms > pos:
            out.append(Span(pos, span.start_ms))
        pos = max(pos, span.end_ms)
    if pos < duration_ms:
        out.append(Span(pos, int(duration_ms)))
    return out


def edited_ms(kept: list[Span]) -> int:
    return sum(s.length_ms for s in kept)


def map_to_output(t_ms: int, kept: list[Span]) -> int | None:
    """Where an original time lands in the edited output, or ``None`` when it
    falls inside a cut."""
    offset = 0
    for span in kept:
        if span.start_ms <= t_ms <= span.end_ms:
            return offset + (t_ms - span.start_ms)
        offset += span.length_ms
    return None
