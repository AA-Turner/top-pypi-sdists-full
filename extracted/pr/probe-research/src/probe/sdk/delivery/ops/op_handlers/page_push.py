"""A queued summary PUT and the checkout it was pushed from (outbox T9.14, review of #6873 F1): T7's checked-out
note push (`note_change._pin_on_own_pushes`, `notes_file.record_delivery`) for a `keyed_http` page write. When it
lands, the checkout's base moves to the text sent, so the next push is not a conflict with itself (a merge of a
page against its own text writes that text twice). A later push of that checkout, queued at the same version, that
409s only because the earlier one landed goes out on top of it, under a key of its own."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from probe.foundation.durable.durable import write_text_atomic

from .... import errors
from ..ops import FIRST_SENT_KEY, PAGE_CHECKOUT_KEY

#: The entities a queued summary PUT may name (`summary.Target.kind`).
_KINDS = ("project", "experiment")
#: A draft's stem (`summary.draft_paths`: a session id, maybe with the daemon's suffix): a file name, never a path.
_DRAFT = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,199}")
#: An entity id: a bare UUID-like token, never a path.
_ENTITY_ID = re.compile(r"[A-Za-z0-9-]{1,64}")
#: The page fields a summary PUT sends its text in.
_TEXT_FIELDS = ("markdown", "html")


def make_page_checkout(kind: str, entity_id: str, draft: str, queued_version: int) -> dict:
    """The `PAGE_CHECKOUT_KEY` field of a summary PUT queued from draft ``draft`` of ``kind`` ``entity_id`` at
    ``queued_version``."""
    return {"kind": kind, "id": entity_id, "draft": draft, "queued_version": int(queued_version)}


def record_page_landing(client: Any, op: dict, response: Any) -> None:
    """A queued summary PUT landed: its checkout's base becomes the text sent, at the version Probe answered,
    while the checkout is still at the version it was sent against (`record_delivery`; its lock held, the next
    holder records it, review of #6886 R3-2). Never raises: the write landed."""
    from ....notes_file import record_delivery

    where, record = _find_checkout(client, op)
    body = op.get("body") if isinstance(op.get("body"), dict) else {}
    text = next((body[field] for field in _TEXT_FIELDS if isinstance(body.get(field), str)), None)
    answer = _read_answer(response)
    version = answer.get("version")
    if where is None or text is None or not _is_version(version) or not _is_version(body.get("expected_version")):
        return
    try:
        record_delivery(where, text=text, sent_version=body["expected_version"], version=version,
                        queued_version=record["queued_version"])
    except (OSError, ValueError):
        pass


def move_onto_own_push(client: Any, op: dict, op_path: Path, exc: errors.ConflictError) -> bool:
    """Whether a queued summary PUT that 409'd `version_moved` was moved onto the page's version: the page moved
    since the version it was queued at only by this checkout's own earlier queued pushes (`is_own_delivery`, by
    version: the base was advanced to exactly that version by their landing). Then its `expected_version` is that
    version, under a new key (`<op id>-<n>`: a different request), written into the op file before it goes, so a
    lost reply replays it. Anything else (a teammate's write, a live push since) stays a dead letter with its text."""
    from ....notes_file import is_own_delivery

    where, record = _find_checkout(client, op)
    detail = exc.detail if isinstance(exc.detail, dict) else {}
    body = op.get("body") if isinstance(op.get("body"), dict) else {}
    version, expected = detail.get("version"), body.get("expected_version")
    if (where is None or not _is_version(version) or not _is_version(expected) or version == expected
            or not is_own_delivery(where, queued_version=record["queued_version"], document=None, version=version)):
        return False
    resends = int(record.get("resends") or 0) + 1
    op[PAGE_CHECKOUT_KEY] = {**record, "resends": resends}
    op["body"] = {**body, "expected_version": version}
    op["idempotency_key"] = f"{str(op.get('op_id') or '')[:80]}-{resends + 1}"
    op.pop(FIRST_SENT_KEY, None)  # never sent under the new key: its life starts at its first send
    write_text_atomic(op_path, json.dumps(op, indent=2) + "\n", mode=0o600)
    return True


def _find_checkout(client: Any, op: dict) -> tuple[Any, dict]:
    """(the checkout's paths, or None when the op names none this machine could hold; the op's record)."""
    from ....notes_file import SUMMARIES_ROOT, get_checkout_paths

    record = op.get(PAGE_CHECKOUT_KEY)
    if not is_page_checkout(record):
        return None, {}
    settings = getattr(client, "settings", None)
    if settings is None:
        return None, record
    return get_checkout_paths(settings, record["kind"], record["id"], root=SUMMARIES_ROOT,
                              draft=record["draft"]), record


def is_page_checkout(record: Any) -> bool:
    """Whether ``record`` names a checkout this machine could hold: a known kind, an id and a draft stem that are
    file names, never paths, and a version (the daemon's allowlist keeps a child's by these rules too)."""
    return (isinstance(record, dict) and record.get("kind") in _KINDS
            and isinstance(record.get("id"), str) and _ENTITY_ID.fullmatch(record["id"]) is not None
            and isinstance(record.get("draft"), str) and _DRAFT.fullmatch(record["draft"]) is not None
            and ".." not in record["draft"] and _is_version(record.get("queued_version")))


def _read_answer(response: Any) -> dict:
    """The server's answer as a dict (the transport hands back the response itself); {} when it is not JSON."""
    if not isinstance(response, dict) and hasattr(response, "json"):
        try:
            response = response.json()
        except ValueError:
            return {}
    return response if isinstance(response, dict) else {}


def _is_version(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)

