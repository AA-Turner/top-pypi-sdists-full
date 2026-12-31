"""Refresh the generated portion of a deck companion without losing user data."""

from __future__ import annotations

import os
import tempfile
from collections.abc import Callable
from pathlib import Path

import yaml

from agntspace.agent.deck_reader import read_deck
from agntspace.infra.timezone import local_today
from agntspace.vault.reader import dump_frontmatter_block

START = "<!-- agntspace:presentation-summary:start -->"
END = "<!-- agntspace:presentation-summary:end -->"


class SummaryConflict(ValueError):
    """The existing companion cannot be safely refreshed automatically."""


def render_summary(deck: dict) -> str:
    """Render saved text and notes, including additional title-slide content."""
    lines = [f"# {deck['title']}", ""]
    if deck["subtitle"]:
        lines.append(f"*{deck['subtitle']}*\n")
    title_slide = deck.get("title_slide") or {}
    for bullet in title_slide.get("bullets", [])[1:]:
        lines.append(f"- {bullet}")
    if title_slide.get("notes"):
        lines.append(f"\n> *Speaker notes:* {title_slide['notes']}\n")
    for slide in deck["slides"]:
        lines.append(f"## {slide['title']}")
        lines.extend(f"- {bullet}" for bullet in slide["bullets"])
        if slide["notes"]:
            lines.append(f"\n> *Speaker notes:* {slide['notes']}")
        lines.append("")
    return "\n".join(lines).strip()


def _split_document(content: str) -> tuple[str, str]:
    """Validate strictly; preserve the header verbatim, including custom keys."""
    lines = content.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        raise SummaryConflict("The existing summary has no metadata header.")
    end = next((i for i in range(1, len(lines)) if lines[i].strip() in {"---", "..."}), None)
    if end is None:
        raise SummaryConflict("The existing summary has an unclosed metadata header.")
    try:
        metadata = yaml.safe_load("".join(lines[1:end]))
    except yaml.YAMLError as exc:
        raise SummaryConflict("The existing summary has invalid metadata.") from exc
    if not isinstance(metadata, dict):
        raise SummaryConflict("The existing summary metadata is not a mapping.")
    return "".join(lines[:end + 1]), "".join(lines[end + 1:])


def refresh_summary(
    pptx_path: Path, *, metadata: dict | None = None, previous_deck: dict | None = None,
    create_companion: Callable[[str], Path] | None = None,
) -> Path:
    """Read the saved PPTX, preserve metadata/annotations, and atomically replace.

    Unmarked legacy companions migrate only if their body exactly matches the
    previous saved deck. Divergent bodies may contain user edits; leave them intact.
    Metadata, including user-maintained title and ingestion state, is user-owned.
    """
    companion = pptx_path.with_suffix(".pptx.md")
    original = companion.read_text(encoding="utf-8") if create_companion is None and companion.exists() else None
    deck = read_deck(pptx_path, limited=False)
    body = render_summary(deck)
    if START in body or END in body:
        raise SummaryConflict("Slide text contains reserved summary markers.")
    generated = f"{START}\n{body}\n{END}"
    if original is None:
        if metadata is None:
            metadata = {
                "title": deck["title"], "output_type": "presentation",
                "source_file": pptx_path.name, "date": local_today(), "ingested": False,
            }
        header = dump_frontmatter_block(metadata)
        updated = header + "\n\n" + generated + "\n"
        if create_companion is not None:
            # A new deck cannot own an existing summary, even one that looks generated.
            return create_companion(updated)
    else:
        header, old_body = _split_document(original)
        if old_body.count(START) == old_body.count(END) == 1 and old_body.index(START) < old_body.index(END):
            start, end = old_body.index(START), old_body.index(END) + len(END)
            updated = header + old_body[:start] + generated + old_body[end:]
        elif START not in old_body and END not in old_body and previous_deck is not None and old_body.strip() == render_summary(previous_deck):
            updated = header + "\n" + generated + "\n"
        else:
            raise SummaryConflict("The summary contains unrecognized edits or damaged generated-content markers.")

    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n", dir=companion.parent, suffix=".tmp", delete=False) as stream:
            temp_path = Path(stream.name)
            stream.write(updated)
        # A concurrent manual edit must not be silently overwritten.
        current = companion.read_text(encoding="utf-8") if companion.exists() else None
        if current != original:
            raise SummaryConflict("The summary changed during refresh; retry the operation.")
        os.replace(temp_path, companion)
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)
    return companion
