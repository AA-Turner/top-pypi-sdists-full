"""A queued sub-note create or rename (`note_change` CREATE / RENAME, outbox T9.14, B17): a create is sent under
one key for good, so a lost reply never makes a second tab; a rename sets a title, so sending it twice is one."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from probe.foundation.durable.durable import write_text_atomic

from .... import errors
from .note_change import ChangeKind, NoteChange, _resolve_sub_note


def deliver_sub_note_change(client: Any, op: dict, op_path: Path, change: NoteChange, entity_id: str) -> dict:
    """Send `change` (a CREATE or RENAME) on the entity ``entity_id``: the server's row, or `already_landed`."""
    if change.change is ChangeKind.CREATE:
        return _create(client, op, op_path, change, entity_id)
    return _rename(client, change, entity_id)


def get_create_route(target: str, entity_id: str) -> str:
    """The create's route, as the keyed-route list matches it (an experiment's project segment: any)."""
    if target == "experiment":
        return f"/v1/projects/-/experiments/{entity_id}/sub-notes"
    return f"/v1/{target}s/{entity_id}/sub-notes"


def _create(client: Any, op: dict, op_path: Path, change: NoteChange, entity_id: str) -> dict:
    """POST the sub-note under the op's one key (`note_sent.key`, written into the op file before the first send).
    A send that may have landed, past the key's life or on a server that does not keep the route's key, is taken
    as landed when the entity has a sub-note of that title; else it goes again."""
    from ...transport import use_idempotency_key
    from ..ops import FIRST_SENT_KEY, is_key_past_life
    from ...sender.resend_rule import is_key_kept

    sent = op.get("note_sent")
    title = str(change.sub_note)
    if isinstance(sent, dict) and isinstance(sent.get("key"), str):
        route = get_create_route(change.target, entity_id)
        if (is_key_past_life(op) or not is_key_kept(client, "POST", route)) and _has_title(client, change,
                                                                                         entity_id, title):
            return {"already_landed": True}
    else:
        sent = {"n": 1, "key": f"{str(op.get('op_id') or '')[:80]}-1", "text": change.text}
        op["note_sent"], op[FIRST_SENT_KEY] = sent, time.time()  # before it goes: its key's life runs from now
        write_text_atomic(op_path, json.dumps(op, indent=2) + "\n", mode=0o600)
    try:
        with use_idempotency_key(sent["key"]):
            row = client._create_sub_note(change.target, entity_id, title, change.text)
    except errors.ValidationError as exc:
        if errors.get_idempotency_code(exc) != errors.IDEMPOTENCY_KEY_REUSED:
            raise
        return {"already_landed": True}  # only this create's sends go under its key (E16)
    return row if isinstance(row, dict) else {}


def _rename(client: Any, change: NoteChange, entity_id: str) -> dict:
    """Retitle the one sub-note `change.sub_note` names. Already titled `change.new` (a send whose reply was lost,
    or a person who did it): nothing is sent. None or several matching: a refusal (`SUB_NOTE_UNMATCHED`)."""
    from ....reads import note_rows

    rows = client.list_sub_notes(change.target, entity_id).get("sub_notes", [])
    matches = note_rows.match_sub_notes(rows, change.sub_note)
    if len(matches) == 1:
        if matches[0].get("title") == change.new:
            return {"already_landed": True}
        row = client._rename_sub_note(str(matches[0]["id"]), change.new)
        return row if isinstance(row, dict) else {}
    if not matches and len(note_rows.match_sub_notes(rows, change.new)) == 1:
        return {"already_landed": True}
    # Read again: the refusal naming the count, or (renamed back meanwhile) the one sub-note to retitle.
    row = client._rename_sub_note(_resolve_sub_note(client, change, entity_id), change.new)
    return row if isinstance(row, dict) else {}


def _has_title(client: Any, change: NoteChange, entity_id: str, title: str) -> bool:
    """Whether the entity has a sub-note titled ``title`` now."""
    from ....reads import note_rows

    return bool(note_rows.match_sub_notes(client.list_sub_notes(change.target, entity_id).get("sub_notes", []),
                                          title))
