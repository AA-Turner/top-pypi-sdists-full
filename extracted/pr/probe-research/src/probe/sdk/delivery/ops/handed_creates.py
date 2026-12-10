"""The pending creates a daemon hands its jailed `probe` child, read-only (review of #6849 R3-2, the daemon half): the
child queues in an outbox of its own, so its held-slug checks read this list too and never look such a slug up live."""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass
from typing import TYPE_CHECKING

from ... import errors
from .awaited import REF_PREFIX, SCOPE, CreateStanding, find_pending_create, get_held_refusal, say_standing

if TYPE_CHECKING:
    from ..journal.journal import Journal

#: The list's path, set by the daemon for its child (`jail_policy._build_probe_policy`); unset, nothing is handed.
HANDED_CREATES_PATH_ENV = "PROBE_HANDED_CREATES_PATH"


@dataclass(frozen=True)
class HandedCreate:
    """One create pending in the daemon's queue: the slug and kind it makes, its op id there and where it stands."""

    slug: str
    kind: str
    op_id: str
    standing: CreateStanding

    def to_record(self) -> dict:
        """As the list on disk holds it. A capped create is written as waiting, marked `capped`: a child of an older
        version, which knows no `CreateStanding.CAPPED`, still reads it as holding its slug."""
        record = asdict(self)
        if self.standing is CreateStanding.CAPPED:
            record.update(standing=CreateStanding.WAITING.value, capped=True)
        return record


def list_pending_creates(journal: Journal) -> list[HandedCreate]:
    """Every create of ``journal`` holding its slug now: only a PENDING one does (`awaited.PENDING`; the rule,
    review of #6849 R5). A landed, refused or set-aside create holds nothing and is left out."""
    from ..offline.queue import read_mapping

    slugs = {(entry["slug"], entry["kind"]) for key, entry in read_mapping(journal.dir).items()
             if key.startswith(REF_PREFIX) and isinstance(entry, dict) and isinstance(entry.get("slug"), str)
             and entry.get("kind") in SCOPE}
    held = []
    for slug, kind in sorted(slugs):
        found = find_pending_create(journal, slug, (kind,))
        if found is not None:
            held.append(HandedCreate(slug, kind, *found))
    return held


def find_handed_create(slug: str, kinds: tuple[str, ...] = SCOPE) -> HandedCreate | None:
    """The create of ``slug`` (one of ``kinds``) the daemon handed this process, or None. An unreadable list holds
    nothing: the daemon wrote it before this process started, so only a missing one fails to read."""
    path = os.environ.get(HANDED_CREATES_PATH_ENV)
    if not path:
        return None
    try:
        with open(path, encoding="utf-8") as file:
            rows = json.load(file)
    except (OSError, ValueError):
        return None
    for row in rows if isinstance(rows, list) else []:
        if isinstance(row, dict) and row.get("slug") == slug and row.get("kind") in kinds:
            try:
                standing = CreateStanding(row.get("standing"))
                if standing is CreateStanding.WAITING and row.get("capped") is True:
                    standing = CreateStanding.CAPPED
            except ValueError:
                continue  # a standing this version does not know: that row holds nothing
            return HandedCreate(str(row["slug"]), str(row["kind"]), str(row.get("op_id")), standing)
    return None


def get_handed_create_line(slug: str, kinds: tuple[str, ...] = SCOPE) -> tuple[str, str] | None:
    """``(op id, how it stands)`` for the create of ``slug`` the daemon handed this process, said for a person as
    `awaited.get_held_create_line` says one queued here; None when none was handed."""
    handed = find_handed_create(slug, kinds)
    return None if handed is None else (handed.op_id, say_standing(handed.op_id, handed.standing))


def refuse_handed_create(slug: str, kinds: tuple[str, ...]) -> None:
    """Raise `errors.HeldInDaemonOutbox`, with the CLI's held-slug line, when the daemon's queue holds a pending create
    of ``slug``: for a lookup, which nothing can queue, and looked up live, it would find whoever holds the slug now.
    A write that names the slug with no lookup queues instead (`refs._refuse_queued_create`)."""
    handed = find_handed_create(slug, kinds)
    if handed is not None:
        raise errors.HeldInDaemonOutbox(get_held_refusal(handed.kind, slug, handed.op_id, handed.standing))
