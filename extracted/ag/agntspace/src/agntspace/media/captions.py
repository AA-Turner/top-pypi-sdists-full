"""VTT/SRT caption files → timed :class:`TranscriptSegment` lists.

The KB's ``vtt_srt`` extractor (``kb/parsers.py:_parse_transcript``) reads
subtitle files as plain prose and deliberately DISCARDS cue timings — it feeds
a summarization pipeline where timestamps are noise. This parser exists
because the media-transcription module needs the opposite: cue-accurate
timings drive paragraphing and ``[mm:ss]`` stamps. Structural parsing only —
no content judgment, no language assumptions (Rule 11: cue text is any
Unicode script; only the timestamp grammar is ASCII).
"""

from __future__ import annotations

import re

from agntspace.llm.transcribe import TranscriptSegment

# 00:01:02.345 (VTT) or 00:01:02,345 (SRT); hours optional in VTT.
_TIMESTAMP = r"(?:(\d{1,2}):)?(\d{1,2}):(\d{2})[.,](\d{3})"
_CUE_LINE_RE = re.compile(
    rf"^\s*{_TIMESTAMP}\s*-->\s*{_TIMESTAMP}", re.MULTILINE
)
# Inline VTT decorations: <c>, </c>, <c.colorE5E5E5>, <00:00:01.000>, <v Name>…
_INLINE_TAG_RE = re.compile(r"<[^>]*>")


def _ts_to_seconds(h: str | None, m: str, s: str, ms: str) -> float:
    return int(h or 0) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000.0


def _clean_cue_text(lines: list[str]) -> str:
    text = " ".join(_INLINE_TAG_RE.sub("", ln).strip() for ln in lines)
    return re.sub(r"\s+", " ", text).strip()


def parse_captions(raw: str) -> list[TranscriptSegment]:
    """Parse VTT or SRT content into ordered, deduplicated timed segments.

    Handles: WEBVTT headers, NOTE/STYLE blocks, numeric SRT cue ids, cue
    settings after the timestamp line, inline tags, and YouTube-style rolling
    duplicates (consecutive cues repeating the previous cue's text — the
    repeated portion is dropped so the transcript reads once, not twice).
    """
    segments: list[TranscriptSegment] = []
    blocks = re.split(r"\r?\n\r?\n+", raw.replace("﻿", ""))
    for block in blocks:
        lines = [ln for ln in block.splitlines() if ln.strip()]
        if not lines:
            continue
        first = lines[0].strip().upper()
        if first.startswith(("WEBVTT", "NOTE", "STYLE", "REGION", "KIND:", "LANGUAGE:")):
            # Header/metadata block — but a WEBVTT header glued to the first
            # cue (no blank line) still needs the cue scanned below.
            lines = [ln for ln in lines if not ln.strip().upper().startswith(
                ("WEBVTT", "NOTE", "STYLE", "REGION", "KIND:", "LANGUAGE:")
            )]
            if not lines:
                continue
        cue_idx = None
        match = None
        for i, ln in enumerate(lines):
            match = _CUE_LINE_RE.match(ln)
            if match:
                cue_idx = i
                break
        if match is None or cue_idx is None:
            continue
        start = _ts_to_seconds(*match.groups()[0:4])
        end = _ts_to_seconds(*match.groups()[4:8])
        text = _clean_cue_text(lines[cue_idx + 1 :])
        if not text:
            continue
        if segments:
            prev = segments[-1]
            if text == prev.text:
                # Pure rolling duplicate: extend the previous cue instead.
                segments[-1] = TranscriptSegment(prev.start, max(prev.end, end), prev.text)
                continue
            if text.startswith(prev.text) and len(prev.text) >= 12:
                # Rolling window: this cue re-displays the previous line plus
                # new words — keep only the new words.
                text = text[len(prev.text) :].strip()
                if not text:
                    continue
        segments.append(TranscriptSegment(start, end, text))
    return segments
