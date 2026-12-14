"""TagChange (OpHandler): a `run|project|paper tag` queued while Probe did not answer, sent by reading the tags
then and applying its adds and removes (outbox T9.14, B4), never a whole list read before the outage."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from probe.foundation.compat.compat import StrEnum

from .... import errors

#: The server's caps on one entity's tags (`app/core/http/limits.py` `MAX_TAG_LENGTH`, `MAX_TAGS_PER_ENTITY`).
MAX_TAG_LENGTH, MAX_TAGS_PER_ENTITY = 64, 32


class TagTarget(StrEnum):
    """What a queued tag change tags."""

    RUN = "run"
    PROJECT = "project"
    PAPER = "paper"


@dataclass(frozen=True)
class TagChange:
    """One queued tag change: the op's `tag_change` field. `ref` is as typed (a slug, a petname or `id:<uuid>`),
    resolved when the op is sent. `replace` (`--set`) is the whole list the person asked for; else `add` and
    `remove` apply to the list Probe holds then. Sending it twice changes nothing more."""

    target: TagTarget
    ref: str
    add: tuple[str, ...] = ()
    remove: tuple[str, ...] = ()
    replace: tuple[str, ...] | None = field(default=None)

    def __post_init__(self) -> None:
        object.__setattr__(self, "target", TagTarget(self.target))  # raises ValueError on an unknown target

    def apply(self, current: list[str]) -> list[str]:
        """The list to write over ``current``: `replace` outright, else ``current`` without `remove`, then `add`
        appended (canonical, deduped). `probe <noun> tag` computes its write with it too."""
        from ....values.tags import canonical_tags

        if self.replace is not None:
            return canonical_tags(list(self.replace))
        removed = set(canonical_tags(list(self.remove)))
        out = [tag for tag in canonical_tags(list(current)) if tag not in removed]
        out.extend(tag for tag in canonical_tags(list(self.add)) if tag not in out)
        return out

    def can_never_land(self) -> bool:
        """Whether every send is refused whatever the entity holds then (B3): a tag it writes over the length cap, or
        more tags than one entity holds in `--set`'s list or among the adds. An add refused only because the entity's
        list is full may land once a tag is freed, so it is not."""
        from ....values.tags import canonical_tags

        written = canonical_tags(list(self.add if self.replace is None else self.replace))
        return len(written) > MAX_TAGS_PER_ENTITY or any(len(tag) > MAX_TAG_LENGTH for tag in written)

    def to_record(self) -> dict[str, Any]:
        """The op file's `tag_change` field."""
        return {"target": self.target.value, "ref": self.ref, "add": list(self.add), "remove": list(self.remove),
                "replace": None if self.replace is None else list(self.replace)}

    @classmethod
    def from_record(cls, record: Any) -> TagChange:
        """The change an op file holds; a malformed one raises ValidationError (dead-lettered, kept)."""
        try:
            replace = record.get("replace")
            lists = [record.get("add") or [], record.get("remove") or [], [] if replace is None else replace]
            if not all(isinstance(tags, list) and all(isinstance(tag, str) for tag in tags) for tags in lists):
                raise ValueError("tags are lists of strings")
            change = cls(target=TagTarget(record["target"]), ref=str(record["ref"]), add=tuple(lists[0]),
                         remove=tuple(lists[1]), replace=None if replace is None else tuple(replace))
        except (KeyError, TypeError, ValueError, AttributeError) as exc:
            raise errors.ValidationError(f"malformed queued tag change ({exc!r})", status=422) from None
        if not change.ref:
            raise errors.ValidationError(f"malformed queued tag change ({record!r:.200})", status=422)
        return change


#: The op field a `tag_change` op keeps its change in (`TagChange.to_record`).
TAG_CHANGE_FIELD = "tag_change"


def get_tag_route(target: str, entity_id: str) -> str:
    """The PATCH a tag change is written with (each entity's whole-list replace)."""
    return f"/v1/{target}s/{entity_id}"


def deliver_tag_change(journal: Any, client: Any, op: dict, op_path: Path) -> dict:
    """Send one queued tag change (`OP_HANDLERS["tag_change"]`): resolve the entity, read its tags now, apply the
    change, write the list. Already so (a send whose reply was lost, or a person who made it meanwhile): nothing is
    written. A refusal raises as any write's does (a 404, a cap's 422: dead-lettered with the change). A 403 about
    this change (no edit access) is a dead letter that waits for the person (`NOTE_REFUSAL_KEY`), as a note
    change's is, never a parked login; one about the login itself parks it (review of #6873 F2)."""
    from ..classify import get_access_refusal
    from ..ops import NOTE_REFUSAL_KEY

    from ....settings.key_refusal import credential_refused

    op.pop(NOTE_REFUSAL_KEY, None)
    try:
        return _deliver(client, op)
    except errors.ScopeError as exc:
        if credential_refused(403, str(exc)):
            raise  # the login itself (revoked, expired, not a member): parked until the next login
        refusal = get_access_refusal(exc, "queued tag change")
        op[NOTE_REFUSAL_KEY] = refusal.reason
        raise refusal from None


def _deliver(client: Any, op: dict) -> dict:
    change = TagChange.from_record(op.get(TAG_CHANGE_FIELD))
    entity_id = _resolve_entity(client, change)
    current = _fetch_tags(client, change.target, entity_id)
    wanted = change.apply(current)
    if wanted == current:
        return {"id": entity_id, "tags": current, "already_landed": True}
    return _write_tags(client, change.target, entity_id, wanted)


def _resolve_entity(client: Any, change: TagChange) -> str:
    """The id of the entity `change.ref` names now."""
    from ....reads import ref_syntax

    if change.target is TagTarget.PAPER:
        # A paper is named by its bare id (`GET /v1/papers/{paper_id}` takes a UUID); an `id:` one queued by a
        # release before the fix is read the same (review of #6873 F3).
        return change.ref.removeprefix("id:")
    try:
        if change.target is TagTarget.RUN:
            return str(ref_syntax.resolve_run(client, change.ref).id)
        return str(ref_syntax.resolve(client, "project", change.ref).id)
    except (ref_syntax.AmbiguousName, ref_syntax.NameFilterUnsupported) as exc:
        raise errors.ValidationError(f"queued tag change: {exc}", status=422) from None


def _fetch_tags(client: Any, target: TagTarget, entity_id: str) -> list[str]:
    """The tags the entity holds now, as stored."""
    if target is TagTarget.RUN:
        row = client.get_run(entity_id)
    elif target is TagTarget.PROJECT:
        row = client.get_project(entity_id)
    else:
        row = client.get_paper(entity_id)
    return list((row or {}).get("tags") or [])


def _write_tags(client: Any, target: TagTarget, entity_id: str, wanted: list[str]) -> dict:
    """Replace the entity's list with ``wanted``; the server's row (checked to hold the tags)."""
    if target is TagTarget.PROJECT:
        return client.update_project(entity_id, tags=wanted)
    if target is TagTarget.PAPER:
        return client.update_paper(entity_id, tags=wanted)
    from probe.sdk.routes import WriteOp, path_for

    row = client.transport.patch(path_for(WriteOp.RUN_PATCH, entity_id), {"tags": wanted})  # the route table's; parity reads it
    client._verify_tags_written(wanted, row, "PATCH /v1/runs/{id}")
    return row
