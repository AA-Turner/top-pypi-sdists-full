"""NoteChange (OpHandler): a note append, edit or checked-out push queued while Probe was unreachable,
sent by re-reading the note and re-applying the change, never as a blind overwrite."""

from __future__ import annotations

from dataclasses import dataclass, replace
import json
import time
from pathlib import Path
from typing import Any

from probe.foundation.compat.compat import StrEnum
from probe.foundation.durable.durable import write_text_atomic

from .... import errors

#: Read-and-retries before a queued append or edit gives up on a note that keeps moving for this
#: pass (the drain tries it again later).
_ATTEMPTS = 5


class ChangeKind(StrEnum):
    """What a queued note change does to the note's text."""

    #: Add `text` after the note's last paragraph.
    APPEND = "append"
    #: Replace the one place `old` appears with `new`.
    EDIT = "edit"
    #: Replace the whole note with `text`, only while it is still at `base_version` (a checked-out push).
    REPLACE = "replace"
    #: Make the sub-note titled `sub_note`, its body `text` (outbox T9.14, B17); sent under one key, never twice.
    CREATE = "create"
    #: Retitle the one sub-note `sub_note` names to `new` (B17).
    RENAME = "rename"


class NoteRefusal(StrEnum):
    """The dead-letter reason (`RosError.reason`) of a queued note change that can never apply."""

    #: A push's note moved past the version it was checked out at.
    NOTE_CHANGED = "note_changed"
    #: An edit's `old` text no longer matches exactly once.
    EDIT_UNMATCHED = "note_edit_unmatched"
    #: The sub-note title matches no sub-note, or several.
    SUB_NOTE_UNMATCHED = "sub_note_unmatched"
    #: The credential scrubber every write passes through would change text this change did not touch.
    NOTE_SCRUBBED = "note_scrubbed"


#: Every refusal reason a queued note change dead-letters with.
_REFUSALS = frozenset(reason.value for reason in NoteRefusal)
#: 4xx answers that are about timing, not the change: retried as before.
_NOT_REFUSALS = frozenset({408, 429})

#: The entities a note lives on.
TARGETS = ("project", "experiment", "run")
#: The changes to a sub-note itself rather than to its text (`sub_note_change.py`).
_SUB_NOTE_CHANGES = frozenset({ChangeKind.CREATE, ChangeKind.RENAME})


@dataclass(frozen=True)
class NoteChange:
    """One queued note change: the op's `note` field. `ref` and `sub_note` are as typed (a slug, a
    petname, or `id:<uuid>`), resolved when the op is sent."""

    target: str
    ref: str
    change: ChangeKind
    sub_note: str | None = None
    text: str = ""
    old: str = ""
    new: str = ""
    base_version: int | None = None

    def to_record(self) -> dict[str, Any]:
        """The op file's `note` field."""
        record: dict[str, Any] = {"target": self.target, "ref": self.ref, "change": self.change.value,
                                  "sub_note": self.sub_note}
        if self.change is ChangeKind.EDIT:
            record.update(old=self.old, new=self.new)
        elif self.change is ChangeKind.RENAME:
            record["new"] = self.new
        else:
            record["text"] = self.text
        if self.change is ChangeKind.REPLACE:
            record["base_version"] = self.base_version
        return record

    @classmethod
    def from_record(cls, record: Any) -> NoteChange:
        """The change an op file holds; a malformed one raises ValidationError (dead-lettered, kept)."""
        try:
            change = cls(target=str(record["target"]), ref=str(record["ref"]), change=ChangeKind(record["change"]),
                         sub_note=record.get("sub_note"), text=str(record.get("text") or ""),
                         old=str(record.get("old") or ""), new=str(record.get("new") or ""),
                         base_version=record.get("base_version"))
        except (KeyError, TypeError, ValueError, AttributeError) as exc:
            raise errors.ValidationError(f"malformed queued note change ({exc!r})", status=422) from None
        required = {ChangeKind.EDIT: ("old", "new"), ChangeKind.RENAME: ("sub_note", "new")}.get(change.change, ("text",))
        if change.target not in TARGETS or any(not isinstance(record.get(key), str) for key in required) or (
                change.change is ChangeKind.EDIT and not change.old) or (
                change.change is ChangeKind.REPLACE and not _is_version(change.base_version)) or (
                change.change in _SUB_NOTE_CHANGES and not change.sub_note) or (
                change.change is ChangeKind.RENAME and not change.new):
            raise errors.ValidationError(f"malformed queued note change ({record!r:.200})", status=422)
        return change


def get_replace_route(target: str, entity_id: str, sub_id: str | None) -> str:
    """The route a note's replace is sent to, as the keyed-route list matches it: an experiment's
    project segment is not known here, and the list matches any (`foundation.idempotency`)."""
    if sub_id is not None:
        return f"/v1/sub-notes/{sub_id}"
    if target == "experiment":
        return f"/v1/projects/-/experiments/{entity_id}"
    return f"/v1/{target}s/{entity_id}"


def deliver_note_change(journal: Any, client: Any, op: dict, op_path: Path) -> dict:
    """Send one queued note change (`OP_HANDLERS["note_change"]`): resolve the note, read it, apply the
    change, replace it pinned to the version read. A 409 re-reads. A push whose note moved, an edit
    whose text is gone, a sub-note title that no longer matches, a change the credential scrubber
    would spread, or a 403 raises a refusal naming why, stamped on the op (`NOTE_REFUSAL_KEY`) so
    the dead letter waits for `probe outbox retry` and is never sent again by itself.

    Each replace is written into the op file (`note_sent`) BEFORE it goes, under its own
    `Idempotency-Key`: after a lost reply the identical request goes again and the server replays
    its answer, so a change is never applied twice and never taken as landed from a guess."""
    from ..classify import get_access_refusal
    from ..ops import NOTE_REFUSAL_KEY

    from ....settings.key_refusal import credential_refused

    op.pop(NOTE_REFUSAL_KEY, None)
    try:
        return _deliver(client, op, op_path)
    except errors.ScopeError as exc:
        if credential_refused(403, str(exc)):
            raise  # the login itself (revoked, expired, not a member): parked until the next login
        refusal = get_access_refusal(exc, "queued note change")
        op[NOTE_REFUSAL_KEY] = refusal.reason
        raise refusal from None
    except errors.RosError as exc:
        status = exc.status
        if exc.reason in _REFUSALS or (
                isinstance(status, int) and 400 <= status < 500 and status not in _NOT_REFUSALS
                and not credential_refused(status, str(exc)) and not isinstance(exc, errors.WorkspaceLimitError)):
            # Probe's answer about this change (over the cap, a name that resolves to none or two): it
            # waits for the person, who may well make it by hand meanwhile.
            op[NOTE_REFUSAL_KEY] = exc.reason or f"http_{status}"
        raise


def _deliver(client: Any, op: dict, op_path: Path) -> dict:
    change = NoteChange.from_record(op.get("note"))
    entity_id = _resolve_entity(client, change)
    if change.change in _SUB_NOTE_CHANGES:
        from .sub_note_change import deliver_sub_note_change

        return deliver_sub_note_change(client, op, op_path, change, entity_id)
    sub_id = _resolve_sub_note(client, change, entity_id) if change.sub_note is not None else None
    where = _find_checkout(client, change, entity_id, sub_id)
    from ..ops import FIRST_SENT_KEY, KEY_EXPIRED_KEY, get_set_aside_text, is_key_past_life

    sent = _get_sent(op)
    route = get_replace_route(change.target, entity_id, sub_id)
    # A send may have landed: the last one this op recorded, or one it was kept from without its text (a daemon's
    # kept note, whose jailed child's send got no answer: `handoff`, sent again under that send's key).
    may_have_landed = sent is not None or FIRST_SENT_KEY in op
    # A refused resend says the last send did not land only while the server still keeps its key (I2):
    # not past the key's life, and on a server that declares it keys the replace's route.
    is_expired = may_have_landed and is_key_past_life(op)
    is_unsure = may_have_landed and (is_expired or not _is_route_keyed(client, route))
    if sent is not None:
        # The last send's reply never came: the same request again, which the server replays if it landed.
        # Pinned to the version it was read at, so it applies only if that send did not.
        answer = _send(client, change.target, entity_id, sub_id, sent, route=route)
        if answer is not None:
            stored = get_stored_form(_get_field(sub_id), sent["text"])
            return _refresh_checkout(client, change, entity_id, sub_id, stored,
                                     _record_landed(where, change, sent["base_version"], answer))
    for _ in range(_ATTEMPTS):
        document, version = _read_note(client, change.target, entity_id, sub_id)
        if change.change is ChangeKind.REPLACE and document == change.text:
            return _record_landed(where, change, sent["base_version"] if sent else change.base_version,
                                  {"notes_version": version, "already_landed": True})
        if sent is not None and document == sent["text"]:
            # Exactly the text last sent, after its key's replay window: that send landed.
            return _refresh_checkout(client, change, entity_id, sub_id, document, _record_landed(
                where, change, sent["base_version"], {"notes_version": version, "already_landed": True}))
        if is_unsure and change.change is not ChangeKind.REPLACE:
            # Past the key's life the note moved on, and that send may be in it: applied again, an
            # append could be written twice. Kept for a person (a push stays pinned to its version).
            op[KEY_EXPIRED_KEY] = True
            cause = ("its first send is past the key life Probe keeps" if is_expired
                     else "this Probe server does not keep its key")
            raise errors.KeyExpired(
                f"{get_set_aside_text(op.get('op_id'), cause + ', and the note changed since')}. "
                f"{change.change.value} of the {change.target} note {change.ref}", status=422)
        is_unsure = False
        parts = split_change(_pin_on_own_pushes(where, change, document, version), document, version)
        stored = "".join(parts)
        if change.change is not ChangeKind.REPLACE:
            # As the command itself refuses it (`rewrite._rewrite_note`); a push replaces all of it.
            stored = refuse_scrubbed(_get_field(sub_id), document, parts, f"{change.target} note {change.ref}")
        sent = _record_send(op_path, op, "".join(parts), version)
        answer = _send(client, change.target, entity_id, sub_id, sent, route=route)
        if answer is not None:
            return _refresh_checkout(client, change, entity_id, sub_id, stored,
                                     _record_landed(where, change, version, answer))
    raise errors.RosError(f"the {change.target} note kept changing while this queued change was sent; "
                          "it is tried again later")


def split_change(change: NoteChange, document: str, version: int) -> tuple[str, str, str]:
    """`change` applied to `document` (read at `version`), as (kept before, new text, kept after).
    Raises a refusal when the change no longer applies. `probe notes append|edit` use it too."""
    from ....reads.notes_cap import append_to_document, edit_match_count

    if change.change is ChangeKind.APPEND:
        joined = append_to_document(document, change.text)
        return joined[: len(joined) - len(change.text)], change.text, ""
    if change.change is ChangeKind.EDIT:
        found = edit_match_count(document, change.old)
        if found != 1:
            where = "matches nothing" if found == 0 else f"matches {found} places"
            refusal = errors.ValidationError(
                f"queued edit not applied: its old text now {where} in the {change.target} note "
                f"{change.ref}. The edit (old and new text) is kept in this dead letter.", status=422)
            refusal.reason = NoteRefusal.EDIT_UNMATCHED.value
            raise refusal
        at = document.index(change.old)
        return document[:at], change.new, document[at + len(change.old):]
    if version != change.base_version:
        refusal = errors.ConflictError(
            f"queued push not sent: the {change.target} note {change.ref} changed since version "
            f"{change.base_version}, which this text was checked out at (now version {version}), and "
            "sending it would overwrite that change. The text is kept in this dead letter and in the "
            "checked-out file: run `probe notes push` again to merge it.")
        refusal.reason = NoteRefusal.NOTE_CHANGED.value
        raise refusal
    return "", change.text, ""


def get_stored_form(field: str, text: str) -> str:
    """`text` as Probe would store it under `field`.

    The client (`Client.write`) and the server (`app/security/content_guard.py`)
    both run the credential scrubber over every write body, so this is what lands.
    Some rules rewrite a span; some rewrite the WHOLE value to `<redacted>`.
    Applied until it stops changing, because it runs more than once on the way.
    """
    from ....redaction import default_scrub

    for _ in range(3):
        scrubbed = default_scrub({field: text})[field]
        if scrubbed == text:
            break
        text = scrubbed
    return text


def refuse_scrubbed(field: str, document: str, parts: tuple[str, str, str], what: str) -> str:
    """Refuse (`NOTE_SCRUBBED`) a change whose save the credential scrubber would turn into more than
    the change: the note already holds text it rewrites, or the new text's rewrite reaches the rest.
    Else the new note as Probe stores it."""
    before, _middle, after = parts
    sent = get_stored_form(field, "".join(parts))
    if get_stored_form(field, document) != document:
        why = (f"the {what} holds text Probe's credential scrubber would rewrite, and saving the note "
               "would rewrite it; nothing was written. Review it with `probe notes checkout`, then "
               "`probe notes push`.")
    elif not (sent.startswith(before) and sent.endswith(after) and len(sent) >= len(before) + len(after)):
        why = (f"the new text holds something Probe's credential scrubber would rewrite, and the rewrite "
               f"would change the rest of the {what} too; nothing was written. Leave the "
               "credential-shaped text out.")
    else:
        return sent
    refusal = errors.ValidationError(why, status=422)
    refusal.reason = NoteRefusal.NOTE_SCRUBBED.value
    raise refusal


def _is_route_keyed(client: Any, route: str) -> bool:
    """Whether the server declares it keys a note replace to ``route`` (`idempotency_routes_v<n>`)."""
    from ...sender.resend_rule import is_key_kept

    return is_key_kept(client, "PATCH", route)


def _get_sent(op: dict) -> dict | None:
    """The replace this op last sent (`_record_send`), when its reply never came."""
    sent = op.get("note_sent")
    if (isinstance(sent, dict) and isinstance(sent.get("key"), str) and isinstance(sent.get("text"), str)
            and _is_version(sent.get("base_version")) and isinstance(sent.get("n"), int)):
        return sent
    return None


def _record_send(op_path: Path, op: dict, text: str, version: int) -> dict:
    """Write the replace about to go into the op file, under a key of its own (`<op id>-<n>`): a
    different text is a different request, and the server refuses a key reused for one."""
    previous = _get_sent(op)
    count = previous["n"] + 1 if previous is not None else 1
    from ..ops import FIRST_SENT_KEY

    sent = {"n": count, "key": f"{str(op.get('op_id') or '')[:80]}-{count}", "base_version": version, "text": text}
    op["note_sent"] = sent
    first_sent = op.get(FIRST_SENT_KEY)
    if not (count == 1 and isinstance(first_sent, (int, float)) and not isinstance(first_sent, bool)):
        # Written before it goes: the new key's life runs from now (I2). Not a first send that already has a
        # time: a daemon's kept note goes under the key its command's live send used (`<command key>-1`), whose
        # life Probe counts from that send (`handoff._make_op` stamped it), never from this one.
        op[FIRST_SENT_KEY] = time.time()
    write_text_atomic(op_path, json.dumps(op, indent=2) + "\n", mode=0o600)
    return sent


def _send(client: Any, target: str, entity_id: str, sub_id: str | None, sent: dict, *, route: str) -> dict | None:
    """Send `sent` under its key to `route`: the server's answer, or None when the note moved past its version."""
    from ...transport import use_idempotency_key

    try:
        with use_idempotency_key(sent["key"]):
            if sub_id is not None:
                answer = client._replace_sub_note(sub_id, sent["text"], base_version=sent["base_version"],
                                                  op_key=sent["key"])
            else:
                answer = client._replace_notes(target, entity_id, sent["text"], base_version=sent["base_version"],
                                               op_key=sent["key"])
    except errors.ConflictError as exc:
        detail = exc.detail if isinstance(exc.detail, dict) else {}
        if "notes_version" in detail:
            return None
        if errors.get_idempotency_code(exc) == errors.IDEMPOTENCY_IN_PROGRESS:
            raise errors.RosError("the last send of this queued note change is still being applied; "
                                  "it is tried again later") from None
        raise
    except errors.ValidationError as exc:
        if errors.get_idempotency_code(exc) != errors.IDEMPOTENCY_KEY_REUSED or not _is_route_keyed(client, route):
            raise
        # E16: the key is this op's (`<op id>-<n>`, `_record_send`), or the daemon command's numbered key its live
        # send used (`<command key>-<n>`, a note queued after a 5xx by a daemon child): either way only this
        # change's own sends, or the same tool call run again live (the same change), go under it. A server that
        # keys the route answers 409 while a request under it still runs (E6), so "stored for another request"
        # means that request landed: never a second copy to apply. A server that does not declare the route may
        # say "reused" for a request still running that then fails: a dead letter for a person.
        return {"already_landed": True}
    return answer if isinstance(answer, dict) else {}


def _find_checkout(client: Any, change: NoteChange, entity_id: str, sub_id: str | None) -> Any:
    """Where this machine's checkout of the note lives, for a queued push (else None)."""
    if change.change is not ChangeKind.REPLACE:
        return None
    from ....notes_file import get_checkout_paths

    return get_checkout_paths(client.settings, change.target, entity_id, sub_id)


def _pin_on_own_pushes(where: Any, change: NoteChange, document: str, version: int) -> NoteChange:
    """`change`, pinned to `version` when the note moved since it was queued only by this
    checkout's earlier queued pushes (each one queued after the last, so this one builds on them)."""
    from ....notes_file import is_own_delivery

    if (where is None or version == change.base_version or change.base_version is None
            or not is_own_delivery(where, queued_version=change.base_version, document=document, version=version)):
        return change
    return replace(change, base_version=version)


def _record_landed(where: Any, change: NoteChange, sent_version: int | None, answer: dict) -> dict:
    """`answer`, after a delivered push moves its checkout's base (`record_delivery`; its lock held, the lock's next
    holder records it, review of #6886 R3-2)."""
    from ....notes_file import record_delivery

    version = answer.get("notes_version")
    if where is not None and _is_version(version) and _is_version(sent_version) and _is_version(change.base_version):
        record_delivery(where, text=change.text, sent_version=sent_version, version=version,
                        queued_version=change.base_version)
    return answer


def _refresh_checkout(client: Any, change: NoteChange, entity_id: str, sub_id: str | None, text: str,
                      answer: dict) -> dict:
    """`answer`, after a landed append or edit moves this machine's clean checkout of the note to `text` (D16,
    `refresh_if_clean`). A push's own checkout is `record_delivery`'s."""
    from ....notes_file import get_checkout_paths, refresh_if_clean

    version = answer.get("notes_version")
    if change.change is not ChangeKind.REPLACE and _is_version(version):
        refresh_if_clean(get_checkout_paths(client.settings, change.target, entity_id, sub_id), text=text,
                         version=version)
    return answer


def _get_field(sub_id: str | None) -> str:
    """The field a note's text is stored under: a sub-note's `body`, an entity's `notes`."""
    return "body" if sub_id is not None else "notes"


def _resolve_entity(client: Any, change: NoteChange) -> str:
    """The id of the entity `change.ref` names now."""
    from ....reads import ref_syntax

    try:
        if change.target == "run":
            return ref_syntax.resolve_run(client, change.ref).id
        return ref_syntax.resolve(client, change.target, change.ref).id
    except (ref_syntax.AmbiguousName, ref_syntax.NameFilterUnsupported) as exc:
        raise errors.ValidationError(f"queued note change: {exc}", status=422) from None


def _resolve_sub_note(client: Any, change: NoteChange, entity_id: str) -> str:
    """The id of the one sub-note `change.sub_note` (a title, or `id:<uuid>`) names."""
    from ....reads import note_rows

    matches = note_rows.match_sub_notes(client.list_sub_notes(change.target, entity_id).get("sub_notes", []), change.sub_note)
    if len(matches) == 1:
        return str(matches[0]["id"])
    refusal = errors.ValidationError(
        f"queued note change not applied: {len(matches)} sub-notes of the {change.target} {change.ref} "
        f"are titled {change.sub_note!r}. The change is kept in this dead letter.", status=422)
    refusal.reason = NoteRefusal.SUB_NOTE_UNMATCHED.value
    raise refusal


def _read_note(client: Any, target: str, entity_id: str, sub_id: str | None) -> tuple[str, int]:
    """(text, notes_version) of the note now."""
    from ....reads import note_rows

    if sub_id is not None:
        row = client.get_sub_note(sub_id)
        text, version = row.get("body"), row.get("notes_version")
    else:
        row = note_rows.fetch_entity_notes_row(client, target, entity_id)
        text, version = row.get("notes"), row.get("notes_version")
    if not _is_version(version):
        raise errors.ValidationError(f"the {target} note read named no version, so a write could overwrite "
                                     "someone else's", status=422)
    return text or "", version


def _is_version(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)
