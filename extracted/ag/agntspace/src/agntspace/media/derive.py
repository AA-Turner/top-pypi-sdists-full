"""On-demand transcript derivatives — summary, key quotes (2026-08-12).

Pure engine functions: section replacement is marker-bounded so re-running a
derivative REPLACES its section idempotently regardless of the heading text
(headings are config, markers are structure); quote verification enforces
Rule 16 — a "quote" the transcript does not contain is a fabrication and is
dropped, visibly. Orchestration (resolve → LLM → write) lives in
``MediaTranscribeService.derive_transcript``; strategy (prompts, headings,
limits) lives in the media-transcribe skill's ``media.yaml``.
"""

from __future__ import annotations

import re
import unicodedata

_MARKER_OPEN = "<!-- media:derive:{kind} -->"
_MARKER_CLOSE = "<!-- /media:derive:{kind} -->"

# Structural kind identifiers stay ASCII (Rule 11); user-visible headings
# come from the skill YAML.
KNOWN_KINDS = ("summary", "quotes", "mentions")  # arch:deterministic — schema, not strategy


def section_markers(kind: str) -> tuple[str, str]:
    return _MARKER_OPEN.format(kind=kind), _MARKER_CLOSE.format(kind=kind)


def strip_derived_sections(body: str) -> str:
    """Body with EVERY derive section removed — what the LLM should see.

    Prompting over a body that still contains an old summary would summarize
    the summary; derivatives always derive from the transcript itself.
    """
    out = body
    for kind in KNOWN_KINDS:
        open_m, close_m = section_markers(kind)
        pattern = re.compile(
            re.escape(open_m) + r".*?" + re.escape(close_m) + r"\n?",
            flags=re.DOTALL,
        )
        out = pattern.sub("", out)
    return out.rstrip() + "\n"


def replace_derived_section(body: str, kind: str, heading: str, content: str) -> str:
    """Replace (or append) the marker-bounded section for ``kind``.

    The markers — not the heading — are the identity of the section, so a
    heading renamed in config still replaces cleanly instead of duplicating.
    """
    open_m, close_m = section_markers(kind)
    section = f"{open_m}\n## {heading}\n\n{content.strip()}\n{close_m}\n"
    pattern = re.compile(
        re.escape(open_m) + r".*?" + re.escape(close_m) + r"\n?",
        flags=re.DOTALL,
    )
    if pattern.search(body):
        return pattern.sub(lambda _m: section, body, count=1)
    return body.rstrip() + "\n\n" + section


def _normalize_for_match(text: str) -> str:
    """Whitespace-collapsed, quote-unified, casefolded form for verbatim checks.

    STT output and LLM echo legitimately differ in curly-vs-straight quotes,
    dash forms and spacing — none of which make a quote a fabrication.
    """
    text = unicodedata.normalize("NFKC", text)
    text = (
        text.replace("‘", "'")
        .replace("’", "'")
        .replace("“", '"')
        .replace("”", '"')
        .replace("–", "-")
        .replace("—", "-")
    )
    return re.sub(r"\s+", " ", text).casefold().strip()


_QUOTE_LINE = re.compile(r"^\s*[-*]\s*(.*)$")
_STAMP = re.compile(r"\*{0,2}\[\d+:\d{2}(?::\d{2})?\]\*{0,2}\s*")


def verify_quotes(candidate: str, transcript: str) -> tuple[str, int, int]:
    """Keep only bullet lines whose quoted payload appears in the transcript.

    Returns ``(filtered_markdown, kept, dropped)``. A dropped line is a
    fabrication or a paraphrase — either way not a quote (Rule 16). The
    caller decides what zero survivors means (it raises: an all-fabricated
    answer must fail visibly, never file an empty section).
    """
    haystack = _normalize_for_match(transcript)
    kept_lines: list[str] = []
    dropped = 0
    for line in candidate.splitlines():
        if not line.strip():
            continue
        m = _QUOTE_LINE.match(line)
        payload = m.group(1) if m else line.strip()
        payload = _STAMP.sub("", payload).strip().strip('"“”').strip()
        if not payload:
            continue
        if _normalize_for_match(payload) in haystack:
            kept_lines.append(line.rstrip())
        else:
            dropped += 1
    return "\n".join(kept_lines), len(kept_lines), dropped
