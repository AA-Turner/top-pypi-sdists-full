"""Structural tidy-up for rendered article templates.

Pure functions over markdown text. No I/O, no strategy — what a section *means*
lives in the template (Rule 12); this module only removes a heading that has
nothing beneath it, which is a deterministic document operation of the kind
Rule 12 explicitly leaves to code.

Lives in its own module rather than inside ``kb/service.py`` so it is testable
without constructing a ``KnowledgeBaseService``.
"""

from __future__ import annotations

__all__ = ["drop_empty_sections"]

_H2 = "## "
_FENCE = "---"


def drop_empty_sections(document: str) -> str:
    """Remove any ``## Heading`` whose body is blank, leaving the rest intact.

    **The problem this solves.** ``source_summary.md`` shipped two sections whose
    bodies were the LITERAL strings ``[TODO: note where this source disagrees
    with existing wiki content]`` and ``[TODO: what questions does this source
    raise that aren't answered?]``. Nothing ever filled them. Measured across the
    live vault: **462 of 462** current source pages carried both, and the
    Contradictions body was populated on exactly **zero**. That is dead template
    printing a to-do item onto every page a user reads — and the cost is not the
    two lines, it is that a reader learns to skim past ``[TODO:]`` everywhere,
    including where it means something real.

    Turning them into ``{contradictions}`` / ``{open_questions}`` placeholders
    stops the fabricated text (``_render_template`` defaults unfilled slots to
    ``""``) but leaves a bare heading with nothing under it. This removes those.

    Generic rather than a three-name allowlist, because the identical thing
    happens to ``## Key Takeaways`` whenever concept extraction returns nothing
    — the symptom actually reported, on an ingested Outlook email — and would
    happen again to the next optional section anyone adds.

    Deliberately conservative:

    - **Body only.** Frontmatter is produced by the YAML emitter and must never
      be edited by a text pass.
    - **Level 2 only.** A ``#`` title with an empty body is a broken document,
      not untidiness; hiding it would hide the breakage.
    - **A section holding only sub-headings survives** — its body is not blank.
    - Returns the input unchanged when there is nothing to drop, so a caller
      never pays for a rewrite that changes nothing.
    """
    if not document or _H2 not in document:
        return document

    head, body = _split_frontmatter(document)

    lines = body.split("\n")
    starts = [i for i, line in enumerate(lines) if line.startswith(_H2)]
    if not starts:
        return document

    drop: set[int] = set()
    for index, start in enumerate(starts):
        stop = starts[index + 1] if index + 1 < len(starts) else len(lines)
        if not any(line.strip() for line in lines[start + 1 : stop]):
            drop.update(range(start, stop))

    if not drop:
        return document

    kept = [line for i, line in enumerate(lines) if i not in drop]
    return head + "\n".join(_collapse_blank_runs(kept))


def _split_frontmatter(document: str) -> tuple[str, str]:
    """Return ``(frontmatter_including_trailing_newline, body)``.

    A document without frontmatter yields ``("", document)`` — templates that
    render body-only fragments are handled by the same code path.
    """
    if not document.startswith(_FENCE):
        return ("", document)

    closing = document.find("\n" + _FENCE, len(_FENCE))
    if closing == -1:
        # Unterminated frontmatter: treat the whole document as body rather than
        # guessing where it ends. Nothing is dropped that shouldn't be, because
        # a malformed block has no `## ` headings to match anyway.
        return ("", document)

    cut = closing + len("\n" + _FENCE)
    newline = document.find("\n", cut)
    cut = len(document) if newline == -1 else newline + 1
    return (document[:cut], document[cut:])


def _collapse_blank_runs(lines: list[str]) -> list[str]:
    """Squash consecutive blank lines left behind by a removal.

    Without this the page keeps a visible gap exactly where the section used to
    be, which looks like something failed to render — the opposite of the point.
    """
    out: list[str] = []
    for line in lines:
        if not line.strip() and out and not out[-1].strip():
            continue
        out.append(line)
    return out
