"""A note's reads the CLI and the outbox drain share: an entity's row with its note, and a sub-note named by
title or `id:<uuid>`."""

from __future__ import annotations

from typing import Any


def fetch_entity_notes_row(client: Any, kind: str, entity_id: str) -> dict:
    """The whole entity row, one explicit branch per kind — the parity check
    reads paths statically, so no f-string may compute its segment.

    Returns the ROW, not just its `notes`: the headroom pair the read advisory
    is derived from travels beside the document, and re-fetching to get it would
    double every `notes show`.
    """
    if kind == "project":
        return client.get_project(entity_id)
    if kind == "experiment":
        # The experiment API's detail: it carries the notes, their version and
        # the headroom (`notes_limit_tokens`, `notes_remaining_tokens`) the
        # read advisory and the over-cap refusal below need (server X21).
        return client.get_experiment(entity_id)
    if kind == "run":
        return client.get_run(entity_id)
    raise ValueError(f"{kind!r} carries no notes; expected one of project, experiment, run")


def get_sub_note_id(note: str) -> str | None:
    """The uuid inside an `id:<uuid>` --note value, or None for a plain title.

    The escape hatch for duplicated titles: titles are legal to duplicate
    (tabs key on id), so every command that refuses an ambiguous title must
    also take the id the refusal printed — otherwise the advised repair
    (`probe notes rename`) resolves through the same refusal and the
    duplicates are unreachable from the CLI entirely.
    """
    if note.startswith("id:"):
        # `id:sub_note:<uuid>` too: the MCP notes view names a sub-note by its
        # `sub_note:<uuid>` ref, and an agent copies that as the id.
        return note[3:].strip().removeprefix("sub_note:")
    return None


def match_sub_notes(rows: list[dict], title: str) -> list[dict]:
    """The sub-notes of one entity's list (`list_sub_notes`) that `title` (or `id:<uuid>`) names."""
    id_ref = get_sub_note_id(title)
    return [row for row in rows if (row.get("id") == id_ref if id_ref is not None else row.get("title") == title.strip())]
