"""``## `` sections of a markdown document — found by parsing, edited literally.

The one implementation behind every service that keeps structured sections in
a vault file (PROJECT.md's Description / Milestones / Log, a goal's What).
Each of those services used to carry its own regexes, and they failed the
same two ways (2026-09-25, measured on temp vaults):

* **They assumed a final newline.** The YAML emitter
  (``vault.reader.dump_frontmatter``) strips the file's last newline, so after
  any frontmatter write a regex like ``(## Log\\n(?:.*\\n)*?)`` could not reach
  the section's last line: the next log entry appended a SECOND ``## Log``,
  which the panel never read.
* **They were replacement templates.** ``re.sub(..., rf"\\g<1>{text}...")``
  reads the user's text as a template, so ``C:\\data`` raised ``bad escape
  \\d`` and the Save returned 500.

So here a section is located by its heading line and ends at the next ``## ``
heading or the end of the text, whatever the text ends with; and new text is
spliced in by index, never through ``re.sub``. Pure functions over strings —
no I/O — so every caller keeps its own writer and contract action.
"""

from __future__ import annotations

import re

_HEADING_RE = re.compile(r"^## (.+?)[ \t]*$", re.MULTILINE)


def section_spans(content: str, heading: str) -> list[tuple[int, int]]:
    """``(body_start, body_end)`` of every ``## <heading>`` section, in order.

    ``body_start`` is the character after the heading's line break (or the
    heading's end when it is the last line); ``body_end`` is the start of the
    next ``## `` heading, or ``len(content)``.
    """
    heads = list(_HEADING_RE.finditer(content))
    spans: list[tuple[int, int]] = []
    for i, m in enumerate(heads):
        if m.group(1).strip() != heading:
            continue
        start = m.end() + 1 if content[m.end():m.end() + 1] == "\n" else m.end()
        end = heads[i + 1].start() if i + 1 < len(heads) else len(content)
        spans.append((start, end))
    return spans


def extract_section(content: str, heading: str) -> str:
    """The text of every ``## <heading>`` section, stripped and joined in order.

    Joined rather than first-only: an older append could leave a file with two
    sections of one name, and reading only the first hid every entry after it.
    """
    parts = [content[start:end].strip() for start, end in section_spans(content, heading)]
    return "\n".join(p for p in parts if p)


def append_to_section(content: str, heading: str, line: str) -> str:
    """Append ``line`` (may span lines) at the end of the LAST ``## <heading>``
    section, creating the section at the end of the text when there is none."""
    spans = section_spans(content, heading)
    if not spans:
        base = content if content.endswith("\n") else content + "\n"
        return f"{base}\n## {heading}\n{line}\n"
    start, end = spans[-1]
    kept = content[start:end].rstrip()
    followed = end < len(content)
    new_body = (f"{kept}\n{line}" if kept else f"\n{line}") + ("\n\n" if followed else "\n")
    return content[:start] + new_body + content[end:]


def replace_section(content: str, heading: str, text: str) -> str:
    """Replace the body of the first ``## <heading>`` section with ``text``,
    literally.

    Keeps the file's own spacing: a body that began with a blank line (the
    project template, ``## Description\\n\\n...``) keeps it, one that did not
    (the goal template, ``## What\\n...``) does not gain one. The section is
    created at the end of the text when missing.
    """
    spans = section_spans(content, heading)
    if not spans:
        base = content if content.endswith("\n") else content + "\n"
        return f"{base}\n## {heading}\n\n{text.strip()}\n"
    start, end = spans[0]
    # A final heading can have no line break at all; the body must not join
    # onto its text (``## Notesnew notes``).
    lead = "\n" if start == len(content) or content[start:end].startswith("\n") else ""
    followed = end < len(content)
    body = f"{lead}{text.strip()}\n" + ("\n" if followed else "")
    return content[:start] + body + content[end:]


def insert_section_before(content: str, heading: str, text: str, before: str) -> str:
    """Insert a missing section before the first exact ``before`` heading.

    Existing sections are never overwritten. If the anchor is absent, append
    the new section. Match heading lines rather than mentions in prose, and
    keep all existing text literally (including the anchor's body).
    """
    if section_spans(content, heading):
        return content
    for match in _HEADING_RE.finditer(content):
        if match.group(1).strip() == before:
            return (
                content[:match.start()]
                + f"## {heading}\n\n{text.strip()}\n\n"
                + content[match.start():]
            )
    return replace_section(content, heading, text)
