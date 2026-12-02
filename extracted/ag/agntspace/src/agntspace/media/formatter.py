"""Transcript segments + probe metadata → the filed markdown document.

Pure functions, no I/O. Frontmatter is EMITTED via ``dump_frontmatter``
(never interpolated — see the FRONTMATTER IS EMITTED rule) and the body is
defanged so hostile caption content cannot smuggle a ``---`` line that closes
the frontmatter block (same threat as the web-clipper, clip.py).

All thresholds (paragraph gap, max paragraph length, timestamp rendering,
chapter headings) come from the media-transcribe skill's YAML — this module
just executes what the config says (Rule 12).
"""

from __future__ import annotations

import re

from agntspace.llm.transcribe import TranscriptSegment
from agntspace.vault.reader import dump_frontmatter

from .fetcher import MediaProbe

_FRONTMATTER_BREAK_RE = re.compile(r"^[\s]*---[\s]*$", re.MULTILINE)
# Sentence-final punctuation is LANGUAGE strategy (Rule 11 — scripts differ:
# Devanagari uses ।, Armenian ։, Ethiopic ።, Thai none at all); the live
# vocabulary lives in media.yaml `formatting.sentence_end_marks`. This is
# only the degraded-mode floor when the YAML is unreadable.
_SENTENCE_END = (".", "!", "?", "…", "。", "！", "？")  # arch:deterministic — degraded-mode floor; live list in media.yaml


def strip_frontmatter_breaks(text: str) -> str:
    """Defang standalone ``---`` lines (→ em-dashes) in untrusted body text."""
    return _FRONTMATTER_BREAK_RE.sub("— —", text)


def transcript_filename(platform: str, video_id: str) -> str:
    """The dedup-bearing filename: stable per (platform, video id).

    ASCII-safe by construction — platform is an extractor key and video ids
    are URL-safe tokens; anything exotic is folded to ``-``.
    """
    safe = re.sub(r"[^A-Za-z0-9_-]+", "-", f"{platform}-{video_id}").strip("-")
    return f"transcript-{safe}.md"


def format_timestamp(seconds: float) -> str:
    """Seconds → ``m:ss`` / ``h:mm:ss`` display form."""
    total = max(0, int(seconds))
    h, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def _paragraphs(
    segments: list[TranscriptSegment],
    *,
    gap_seconds: float,
    max_chars: int,
    chapter_starts: tuple[float, ...] = (),
    sentence_end: tuple[str, ...] = _SENTENCE_END,
) -> list[tuple[float, str]]:
    """Group timed segments into (start_seconds, text) paragraphs.

    Break rules, in order: a chapter boundary always breaks (chapters are
    author-declared structure — without this a heading can land between two
    paragraphs it splits nothing of, rendering an empty section; seen live
    2026-08-12 on the very first transcription); a silence gap over 2× the
    threshold always breaks; a gap over the threshold breaks when the
    previous text ended a sentence; an over-length paragraph breaks at the
    next sentence end. Deterministic — no content judgment beyond
    sentence-final punctuation.
    """
    out: list[tuple[float, str]] = []
    cur_start = 0.0
    cur: list[str] = []
    prev_end = None
    chapters = sorted(c for c in chapter_starts if c > 0.0)
    for seg in segments:
        if not seg.text:
            continue
        if cur:
            next_chapter = next((c for c in chapters if c > cur_start), None)
            crosses_chapter = next_chapter is not None and seg.start >= next_chapter
            gap = (seg.start - prev_end) if prev_end is not None else 0.0
            ends_sentence = cur[-1].endswith(sentence_end)
            over_length = sum(len(t) + 1 for t in cur) >= max_chars
            if (
                crosses_chapter
                or gap > 2 * gap_seconds
                or (gap > gap_seconds and ends_sentence)
                or (over_length and ends_sentence)
            ):
                out.append((cur_start, " ".join(cur)))
                cur = []
        if not cur:
            cur_start = seg.start
        cur.append(seg.text)
        prev_end = seg.end
    if cur:
        out.append((cur_start, " ".join(cur)))
    return out


def _untimed_paragraphs(
    text: str, *, max_chars: int, sentence_end: tuple[str, ...] = _SENTENCE_END
) -> list[tuple[float, str]]:
    """Fallback grouping for untimed transcripts: sentence-packed blocks."""
    marks = "".join(re.escape(c) for c in sentence_end if len(c) == 1) or re.escape(".")
    sentences = re.split(rf"(?<=[{marks}])\s+", text.strip())
    out: list[tuple[float, str]] = []
    cur: list[str] = []
    for sentence in sentences:
        if not sentence:
            continue
        cur.append(sentence)
        if sum(len(s) + 1 for s in cur) >= max_chars:
            out.append((0.0, " ".join(cur)))
            cur = []
    if cur:
        out.append((0.0, " ".join(cur)))
    return out


def format_body(
    segments: list[TranscriptSegment],
    *,
    probe: MediaProbe,
    timed: bool,
    transcript_source: str,
    gap_seconds: float = 2.5,
    max_paragraph_chars: int = 900,
    include_timestamps: bool = True,
    chapter_headings: bool = True,
    sentence_end_marks: tuple[str, ...] = (),
) -> str:
    """Render the transcript body: intro line, chapter headings, paragraphs."""
    full_text = " ".join(s.text for s in segments).strip()
    source_label = {
        "captions": "human-authored captions",
        "whisper": "speech recognition",
        "whisper_untimed": "speech recognition (no timestamps)",
    }.get(transcript_source, transcript_source)
    intro_bits = [f"{probe.platform} video"]
    if probe.uploader:
        intro_bits.append(f"by {probe.uploader}")
    if probe.published:
        intro_bits.append(f"published {probe.published}")
    if probe.duration_seconds:
        intro_bits.append(f"{format_timestamp(probe.duration_seconds)} long")
    lines: list[str] = [f"# {probe.title or probe.video_id}", ""]
    lines.append(f"> {' — '.join([' '.join(intro_bits[:2]), ', '.join(intro_bits[2:])]).strip(' —')}. "
                 f"Transcribed from {source_label}.")
    lines.append("")

    sentence_end = tuple(sentence_end_marks) or _SENTENCE_END
    chapters = probe.chapters if (chapter_headings and timed) else []
    if timed:
        paras = _paragraphs(
            segments,
            gap_seconds=gap_seconds,
            max_chars=max_paragraph_chars,
            chapter_starts=tuple(
                float(c.get("start_time", 0.0)) for c in chapters
            ),
            sentence_end=sentence_end,
        )
    else:
        paras = _untimed_paragraphs(
            full_text, max_chars=max_paragraph_chars, sentence_end=sentence_end
        )

    chapter_iter = iter(chapters)
    next_chapter = next(chapter_iter, None)
    for start, text in paras:
        # Emit only the LAST chapter passed before this paragraph — the one
        # it actually belongs to. A chapter boundary that falls mid-segment
        # produces no paragraph of its own (segments are the finest timing
        # available), and emitting every passed heading rendered EMPTY
        # sections; a dropped heading is honest, an empty section reads
        # broken (live 2026-08-12).
        owning_chapter = None
        while next_chapter is not None and start >= float(next_chapter.get("start_time", 0.0)):
            owning_chapter = next_chapter
            next_chapter = next(chapter_iter, None)
        if owning_chapter is not None:
            title = str(owning_chapter.get("title") or "").strip()
            stamp = format_timestamp(float(owning_chapter.get("start_time", 0.0)))
            lines.append(f"## [{stamp}] {title}" if title else f"## [{stamp}]")
            lines.append("")
        if timed and include_timestamps:
            lines.append(f"**[{format_timestamp(start)}]** {text}")
        else:
            lines.append(text)
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def build_frontmatter(
    probe: MediaProbe,
    *,
    transcript_source: str,
    transcript_backend: str,
    polish: str,
    language: str,
    transcribed_at: str,
    media_path: str = "",
    transcript_model: str = "",
    media_kept: bool = False,
    dedup_exempt: str = "",
) -> dict:
    """Frontmatter mapping for the filed transcript. Real Python values only —
    ``dump_frontmatter`` does all quoting (never pre-serialize here)."""
    fm: dict = {
        "title": probe.title or probe.video_id,
        "source_url": probe.url,
        "source_trust": "untrusted_web",
        "author": "agent",
        "agent": "librarian",
        "source_type": "media_transcript",
        "platform": probe.platform,
        "media_id": probe.media_key,
        "uploader": probe.uploader,
        "published": probe.published,
        "duration_seconds": int(probe.duration_seconds),
        "language": language,
        "transcript_source": transcript_source,
        "transcript_backend": transcript_backend,
        "transcript_model": transcript_model,
        "polish": polish,
        "media_kept": media_kept,
        "transcribed_at": transcribed_at,
    }
    if media_path:
        fm["media_path"] = media_path
    if dedup_exempt:
        # Read by the KB ingest's duplicate gate: a user-requested duplicate
        # must survive content-identical dedup (owner decision 2026-08-12).
        fm["dedup_exempt"] = dedup_exempt
    return fm


def render_transcript_doc(frontmatter: dict, body: str) -> str:
    """Emit the final document: safe frontmatter + defanged body."""
    return dump_frontmatter(frontmatter, strip_frontmatter_breaks(body))
