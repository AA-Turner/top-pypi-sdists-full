"""The briefing's "Notes this boot consumed" section.

A `broadcast` is consumed at boot with no followup, so without this
section no wake reads it (design.briefing-shows-notes-consumed-at-boot
~b9ab9e13; `broadcast` is the only note kind since `btw` was retired,
question 884). The section holds each note the boot consumed, with its
body.
"""
from __future__ import annotations

from pathlib import Path

from agent.lib.inbox_protocol import gets_followup, parse_frontmatter_block

BODY_MAX_CHARS = 6000

HEADING = "## Notes this boot consumed"
OPENING = (
    "These notes were consumed at boot and have no followup. Read each "
    "one; if it needs work or an answer, file a followup for it before "
    "you act on anything else."
)


def _consumed_dirs(holder: Path) -> list[Path]:
    """Every folder the sweep moves a holder's mail to."""
    inbox = holder / "inbox"
    return [inbox / ".consumed", inbox / ".routing-n0" / ".consumed",
            inbox / "from-originator" / ".consumed"]


def _note(path: Path) -> tuple[dict, str] | None:
    """(frontmatter, body) when the file is a note, else None."""
    try:
        fm, body = parse_frontmatter_block(path.read_text(errors="replace"))
    except OSError:
        return None
    if not fm or gets_followup(fm.get("kind")):
        return None
    return fm, body.strip()


def _shown_path(path: Path, root: Path) -> str:
    try:
        return str(path.relative_to(root))
    except ValueError:
        return str(path)


def _entries(holder: Path, root: Path, consumed: list[str]) -> list[str]:
    out: list[str] = []
    for stem in consumed:
        for folder in _consumed_dirs(holder):
            path = folder / f"{stem}.md"
            if not path.is_file():
                continue
            note = _note(path)
            if note is not None:
                fm, body = note
                where = _shown_path(path, root)
                if len(body) > BODY_MAX_CHARS:
                    body = (body[:BODY_MAX_CHARS]
                            + f"\n\n(Cut at {BODY_MAX_CHARS} characters. The "
                              f"whole note: {where})")
                out.append(
                    f"### {fm.get('subject') or stem}\n"
                    f"- from: {fm.get('from') or 'unknown'}\n"
                    f"- at: {fm.get('at') or 'unknown'}\n"
                    f"- id: {fm.get('id') or 'none'}\n"
                    f"- file: {where}\n\n{body}"
                )
            break
    return out


def notes_section(holder: Path, root: Path,
                  consumed: list[str] | None) -> str | None:
    """The section's text, or None when the boot consumed no note.

    ``holder`` is the folder of the track or instance. ``consumed`` is the
    list the boot sweep returned.
    """
    entries = _entries(holder, root, consumed or [])
    if not entries:
        return None
    return "\n\n".join([HEADING, OPENING, *entries])
