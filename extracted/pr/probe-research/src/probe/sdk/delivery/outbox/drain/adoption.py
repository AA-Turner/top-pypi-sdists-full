"""hand a dead credential's queued writes to the stored login: refusal kinds, adoption rules, rescue_stranded."""

from __future__ import annotations
import json
import os
import shutil
from dataclasses import dataclass, field
from probe.foundation.compat.compat import StrEnum
from pathlib import Path
from .... import errors
from .....foundation.durable.durable import file_lock, now_iso, write_text_atomic
from probe.sdk.delivery.journal.producers import ANY_PRODUCER


#: How many adopted credentials `adopt_credential` keeps (newest win). Each is a dead
#: credential with stranded writes: thousands is no machine's.
_ADOPTIONS_KEPT = 4096


def rescue_lock_path() -> Path:
    """One rescue at a time per user on this machine, whatever outbox it starts from
    (`outbox_worker.rescue`, `probe doctor`): the outboxes one rescue covers overlap."""
    return _accounts_path().with_name("credential-rescue.lock")


def _adoptions_path() -> Path:
    """Credentials whose queued writes the user handed to their stored login
    (`probe outbox adopt`): `<state>/probe/credential-adoptions.json`, beside the accounts
    record for the same reason (machine-wide, ids only). Never cleared by a sign-in or
    `outbox retry`: a rescue a later login undid would strand the writes again."""
    return _accounts_path().with_name("credential-adoptions.json")


class AdoptedBy(StrEnum):
    """Who adopted a credential's writes (`adopt_credential`)."""

    #: `probe outbox adopt`.
    USER = "user"
    #: `rescue_stranded`, run by itself from the CLI's every-command check.
    RESCUE = "rescue"


def adopt_credential(
    fingerprint: str, account: tuple[str, str], *, by: AdoptedBy = AdoptedBy.USER
) -> None:
    """Record that ``fingerprint``'s queued writes go out with the stored login of their
    context from now on, while that login is ``account`` (`_settings_for_op`). The caller has
    checked that it is (`adoption_account`). Raises what the file system raised: unlike
    `record_account`, this IS the step asked for."""
    entry = {
        "customer_id": str(account[0]),
        "user_id": str(account[1]),
        "by": str(by),
        "at": now_iso(),
    }

    def change(records: dict) -> bool:
        records[fingerprint] = entry
        return True

    _update_records(_adoptions_path(), change, kept=_ADOPTIONS_KEPT)


def adopted_account(fingerprint: str | None) -> tuple[str, str] | None:
    """The account ``fingerprint``'s writes were adopted for, or None."""
    if not fingerprint:
        return None
    entry = _read_records(_adoptions_path()).get(fingerprint) or {}
    if isinstance(entry, dict) and entry.get("customer_id") and entry.get("user_id"):
        return str(entry["customer_id"]), str(entry["user_id"])
    return None


class Refusal(StrEnum):
    """What a queued write's last refusal says about its credential
    (`op_refusal`)."""

    #: Probe refused the credential itself: a 401, or a 403 saying the key was
    #: revoked or expired or its team is gone (`key_refusal.credential_refused`).
    CREDENTIAL = "credential"
    #: A 403 for a missing scope or role: the credential works, but may not do
    #: this. Its writes must never go out with a credential that may.
    SCOPE = "scope"


def op_shows_dead_credential(op: dict) -> bool:
    """Whether ``op``'s last refusal (`last_error`) was of the credential itself (the token is
    dead), whatever else the op records: a write refused for scope before its token was
    revoked is still evidence of the revocation, just never sent by another credential."""
    from ....settings.key_refusal import credential_refused

    text = str(op.get("last_error") or "") if isinstance(op, dict) else ""
    kind, _, message = text.partition(": ")
    return kind == "AuthError" or (kind == "ScopeError" and credential_refused(403, message))


def op_refusal(op: dict) -> "Refusal | None":
    """The kind of refusal recorded on ``op`` by the drain that last tried it with its own
    credential (`last_error`, ``"<Error>: <message>"``), or None. On the op file itself, so
    a sign-in (`clear_auth_block`) does not erase it."""
    from ....settings.key_refusal import credential_refused

    if isinstance(op, dict) and op.get("refused_for_scope"):
        return Refusal.SCOPE
    text = str(op.get("last_error") or "") if isinstance(op, dict) else ""
    kind, _, message = text.partition(": ")
    if kind == "AuthError":
        return Refusal.CREDENTIAL
    if kind == "ScopeError":
        if credential_refused(403, message):
            return Refusal.CREDENTIAL
        # Refused while going out with an adopting login: not this write's own credential's
        # verdict.
        return None if op.get("refused_via_adoption") else Refusal.SCOPE
    return None


class NotAdoptable(StrEnum):
    """Why a credential's writes cannot go out with the stored login."""

    #: No write of it, and no record on this machine, says whose it was.
    UNKNOWN_ACCOUNT = "unknown_account"
    #: A context its writes name stores no login.
    NO_LOGIN = "no_login"
    #: Its writes are for another server than the login stored for them.
    OTHER_SERVER = "other_server"
    #: `/v1/me` with that login did not answer.
    UNCONFIRMED = "unconfirmed"
    #: That login is another team or user.
    OTHER_ACCOUNT = "other_account"
    #: The credential may not do what its writes ask (a scope refusal, or recorded scopes
    #: without `write`): the login could, and must not do it in its place. (A DELETE never
    #: goes this way: `adopted_route_refuses`.)
    SCOPE = "scope"


#: The refusals that only put a credential off: tried again on the next pass (a sign-in, the
#: server answering). The rest refuse it as things stand.
DEFERRING = frozenset({NotAdoptable.UNCONFIRMED, NotAdoptable.NO_LOGIN})


def adoption_account(
    fingerprint: str, ops: list[dict]
) -> tuple[tuple[str, str] | None, NotAdoptable | None, str | None]:
    """Whether ``fingerprint``'s queued ``ops`` may go out with the stored login of every
    context they name: (account, None, None) when each login is for the server the ops are
    pinned to and is, per `GET /v1/me`, the same team and user the credential was (a write's
    stamp, else `recorded_account`), and nothing says the credential lacked the scopes its
    writes need; else (None, why, the context). The one check behind `probe outbox adopt` and
    `rescue_stranded`."""
    from ....settings.hosted import is_same_service
    from ....settings.key_home import get_saved_pair
    from ....settings.settings import Settings, load_context

    account = None
    contexts: dict = {}
    for op in ops:
        context = op.get("context") or {}
        contexts.setdefault(context.get("name"), set()).add(
            str(context.get("base_url") or "").rstrip("/")
        )
        account = account or stamp_identity(context.get("principal"))
        if op_refusal(op) == Refusal.SCOPE:
            return None, NotAdoptable.SCOPE, context.get("name")
    scopes = recorded_scopes(fingerprint)
    if scopes is not None and "write" not in scopes:
        return None, NotAdoptable.SCOPE, None
    account = account or recorded_account(fingerprint)
    if account is None:
        return None, NotAdoptable.UNKNOWN_ACCOUNT, None
    for name in sorted(contexts, key=lambda c: c or ""):
        try:
            stored = load_context(name)
        except Exception:  # noqa: BLE001 -- an unreadable config stores nothing
            stored = {}
        base, token, _ = get_saved_pair(stored)
        if not token:
            return None, NotAdoptable.NO_LOGIN, name
        if any(pinned and not is_same_service(pinned, base) for pinned in contexts[name]):
            return None, NotAdoptable.OTHER_SERVER, name
        try:
            now_as = _identity_of(Settings(base_url=base, token=token))
        except Exception:  # noqa: BLE001 -- cannot confirm: never guess
            return None, NotAdoptable.UNCONFIRMED, name
        if now_as != account:
            return None, NotAdoptable.OTHER_ACCOUNT, name
    return account, None, None


@dataclass
class RescueReport:
    """What `rescue_stranded` did: credentials adopted now (fingerprint ->
    writes), and writes of credentials adopted earlier still queued."""

    rescued: dict = field(default_factory=dict)
    adopted_waiting: int = 0
    #: Fingerprint -> `NotAdoptable`: dead, but not this login's to send.
    refused: dict = field(default_factory=dict)
    #: The queue folders holding rescued or adopted writes: the ones to drain.
    queues: set = field(default_factory=set)
    #: Dead credentials left for later: a holder may still run, or the login's account could
    #: not be confirmed. A rescue with these is not idle.
    deferred: int = 0
    #: The one endpoint every rescued write names, or None (two, or none).
    base_url: str | None = None


def rescue_stranded(root: "Journal", *, here: "set[str] | frozenset[str]") -> RescueReport:
    """Hand to the stored login the writes of every dead env or in-code credential that was the logged-in
    account's own (`adopt_credential`), so they go out with no command run; also of one left behind (every holder
    gone, its oldest write an hour old, no kept key: D6.1). Never a daemon key's. Dead, left behind and own are
    checked strictly (DESIGN.md); never sends anything itself, never raises for one credential."""
    report = RescueReport()
    by_fp: dict[str, list[dict]] = {}
    where: dict[str, set] = {}
    for queue in root.namespaces():
        for _path, op in queued_ops(queue):
            stamp = (op.get("context") or {}).get("principal")
            if not isinstance(stamp, dict) or not stamp.get("fingerprint"):
                continue
            if stamp.get("source") not in (CredentialSource.ENV, CredentialSource.CODE):
                continue
            if op_credential(op)[1]:
                continue  # an /ingest write: only its own ingest token sends it
            fp = str(stamp["fingerprint"])
            by_fp.setdefault(fp, []).append(op)
            where.setdefault(fp, set()).add(queue.dir)
    endpoints: set = set()
    companions = _get_companion_fingerprints()
    for fp, ops in sorted(by_fp.items()):
        if fp in here:
            continue
        # What the adopted route would send: never a DELETE or a write refused for scope
        # (`adopted_route_refuses`). The adoption check still sees every write: one refused
        # for scope keeps the whole credential's.
        sendable = [op for op in ops if adopted_route_refuses(op) is None]
        if adopted_account(fp) is not None:
            report.adopted_waiting += len(sendable)
            if sendable:
                report.queues |= where[fp]
            continue
        if not sendable or fp in companions:
            continue  # the daemon sends its own key's queue (T9.2): adopted, its writes would be the person's
        # A write put back by the one-time restore is proof too: it was set aside because
        # its key died, and only the lane heads ever recorded the refusal.
        is_dead = any(op_shows_dead_credential(op) or (fp == RESTORE_FINGERPRINT and was_restored(op)) for op in ops)
        may_live = any(_holder_may_live(h) for h in credential_holders(fp))
        if not is_dead:
            # Alive or not, nobody is left to send it (D6.1): every holder gone, its oldest write an hour old, and no
            # kept key (D6.2) that still sends it as written.
            if may_live or not _is_left_behind(ops, where[fp]):
                continue
        elif may_live:
            report.deferred += 1
            continue  # restart it with a valid token; its writes are its own
        try:
            account, why, _context = adoption_account(fp, ops)
            if account is None:
                if why in DEFERRING:
                    report.deferred += 1
                report.refused[fp] = why
                continue
            adopt_credential(fp, account, by=AdoptedBy.RESCUE)
            _clear_adopted_keys(where[fp])
        except Exception as exc:  # noqa: BLE001 -- one credential never stops the rest
            log.warning("outbox: could not rescue credential %s: %s", fp, type(exc).__name__)
            continue
        report.rescued[fp] = len(sendable)
        report.queues |= where[fp]
        endpoints.update(str((op.get("context") or {}).get("base_url") or "") for op in ops)
    if len(endpoints) == 1 and "" not in endpoints:
        report.base_url = endpoints.pop()
    return report


#: How long the oldest write of a credential every holder of which is gone waits before the same account's login
#: adopts it (D6.1): a holder recorded gone a moment ago may be a job restarting with the same key.
LEFT_BEHIND_SECONDS = 3600.0


def _is_left_behind(ops: list[dict], folders: set) -> bool:
    """Whether a credential's queued ``ops`` (in ``folders``) wait for nobody: the oldest was queued
    `LEFT_BEHIND_SECONDS` ago or more, and no folder keeps a key that sends them as written (`KeptKey`)."""
    from datetime import datetime, timezone

    from probe.sdk.delivery.outbox.kept_key import KeptKey

    times = []
    for op in ops:
        try:
            at = datetime.fromisoformat(str(op.get("enqueued_at") or ""))
        except ValueError:
            continue
        times.append(at if at.tzinfo else at.replace(tzinfo=timezone.utc))
    if not times or (datetime.now(timezone.utc) - min(times)).total_seconds() < LEFT_BEHIND_SECONDS:
        return False
    return not any((kept := KeptKey.find(folder)) is not None and kept.load_usable() is not None for folder in folders)


def _clear_adopted_keys(folders: set) -> None:
    """An adopted credential's writes go with the login from now on: the key its queues kept (D6.2) leaves the disk."""
    from probe.sdk.delivery.outbox.kept_key import KeptKey

    for folder in folders:
        kept = KeptKey.find(folder)
        if kept is not None:
            kept.clear()


def _get_companion_fingerprints() -> set:
    """The fingerprints of every context's daemon key (`companion_token`): their queues are the daemon's own."""
    from ....settings.settings import CONTEXTS_KEY, load_file

    try:
        contexts = load_file().get(CONTEXTS_KEY)
    except Exception:  # noqa: BLE001 -- an unreadable config names none
        return set()
    tokens = [c.get("companion_token") for c in (contexts.values() if isinstance(contexts, dict) else [])
              if isinstance(c, dict)]
    return {fp for token in tokens if isinstance(token, str) and (fp := credential_fingerprint(token, None))}


def held_credentials(ops, *, here: "set[str] | frozenset[str]") -> list[dict]:
    """Which env or in-code credentials the queued ``ops`` wait for that nothing in ``here``
    (this shell's credentials, the stored login) holds: one entry per credential, most writes
    first, with its writes' count and source, the variables of the keys they wait for
    (`get_waiting_key_variables`) and their servers, the account behind it when known (a stamp, else
    `recorded_account`), the kind of its last refusal (`op_refusal`) and whether it was
    adopted (its writes then go out with the login; one still here says why it cannot).
    Unstamped ops and stored-login ops are left out: a re-login sends those."""
    found: dict[str, dict] = {}
    for op in ops:
        stamp = (op.get("context") or {}).get("principal") if isinstance(op, dict) else None
        if not isinstance(stamp, dict) or not stamp.get("fingerprint"):
            continue
        if stamp.get("source") not in (CredentialSource.ENV, CredentialSource.CODE):
            continue
        fp = str(stamp["fingerprint"])
        if fp in here:
            continue
        entry = found.setdefault(
            fp, {"fingerprint": fp, "source": stamp.get("source"), "writes": 0, "refusal": None, "variables": set(), "servers": set()}
        )
        entry["writes"] += 1
        entry["variables"].update(get_waiting_key_variables(op["context"], is_ingest=op_credential(op)[1]))
        entry["servers"].add(get_other_server(op["context"]))
        entry["has_ended_token"] = bool(entry.get("has_ended_token") or op.get(RUN_TOKEN_ENDED_KEY))
        if "account" not in entry and stamp_identity(stamp) is not None:
            entry["account"] = stamp_identity(stamp)
        refusal = op_refusal(op)
        if refusal == Refusal.SCOPE or (refusal and entry["refusal"] is None):
            entry["refusal"] = refusal
    out = []
    for fp, entry in found.items():
        entry["adopted"] = adopted_account(fp) is not None
        entry.setdefault("account", recorded_account(fp))
        out.append(entry)
    return sorted(out, key=lambda e: (-e["writes"], e["fingerprint"]))


class AdoptedRouteRefused(errors.ValidationError):
    """A write of an adopted credential that its adopting login may not send
    (`adopted_route_refuses`). Dead-lettered with this reason -- visible in
    `probe outbox status`, retryable -- rather than held: a held write stalls
    every later write of its run, the close included, for good."""


def adopted_route_refuses(op: dict) -> str | None:
    """Why ``op`` may not go out with the login its credential was adopted by, or None.
    Checked per write when SENT, not once at adoption: an adoption covers what that
    credential queues later too. Never a DELETE (a login may delete what the credential may
    not: a companion key's permanent deletes, a token without `delete`); never a write the
    credential was refused for scope; never one its recorded scopes do not allow."""
    method = str(op.get("method") or "").upper() if isinstance(op, dict) else ""
    if method == "DELETE":
        return "a DELETE goes out only with the credential that queued it"
    if op_refusal(op) == Refusal.SCOPE:
        return "Probe refused it for scope: no other credential may send it"
    fp = op_credential(op)[0]
    scopes = recorded_scopes(fp)
    writes = method not in ("GET", "HEAD") if method else not is_http_op(op)
    if scopes is not None and writes and "write" not in scopes:
        return "the credential that queued it may not write"
    return None


def move_lane(root: "Journal", run_ref: str, queue: "Journal", *, producer_id: object = ANY_PRODUCER) -> int | None:
    """Move ``run_ref``'s unstamped writes from ``root`` into ``queue``, a credential queue, in order, each stamped
    with that queue's credential and its staged bytes linked beside it: a Ray worker that started with no credential
    now holds its run's token (T9.9, E9). Under ``root``'s drain lock, so no drain sends one as it moves (it would be
    sent twice): the lane is read once under it, then moved under root's append lock a batch at a time (`MOVE_BATCH`
    ops), so other writers on the host wait one batch at most, and a write appended after the read waits for the
    caller's next move. Each op is written into ``queue`` first, then removed from ``root``: a crash between leaves
    it in both, and the next move only removes the root copy (its op id is in ``queue``). ``producer_id``: only the
    writes that producer queued (a worker moves its own, never another worker's on the same outbox). How many moved;
    None when a drain kept the lock or some of them (sending an upload): the caller moves the rest later."""
    from .....foundation.os_backend import os_backend as oscompat

    try:
        handle = root.drain_lock.open("a+")
    except OSError:
        return None
    try:
        if not _take_drain_lock(handle, wait_for_lock=True, timeout=MOVE_LOCK_WAIT_SECONDS):
            return None
        try:
            try:
                # Its uploads still waiting for their scan become ops first, so they move too (#6859 R3-M2), for
                # `MOVE_PROMOTE_SECONDS` at most under root's drain lock: the rest are promoted on the next move.
                root.promote_waiting(run_ref=run_ref, producer_id=producer_id, timeout=MOVE_PROMOTE_SECONDS)
            except Exception:  # noqa: BLE001 -- what still waits stays in root, and the caller counts it as left
                pass
            moved, is_whole = 0, True
            landed = {op.get("op_id") for _, op in queue.pending()}
            lane = [(path, op) for path, op in root.pending()
                    if op.get("run_ref") == run_ref and not (op.get("context") or {}).get("principal")
                    and (producer_id is ANY_PRODUCER or op.get("producer_id") == producer_id)]
            for start in range(0, len(lane), MOVE_BATCH):
                with file_lock(root.append_lock):
                    batch, is_whole = _move_batch(root, lane[start:start + MOVE_BATCH], queue, landed)
                moved += batch
                if not is_whole:
                    break
        finally:
            oscompat.flock(handle.fileno(), oscompat.LOCK_UN)
        return moved if is_whole else None
    finally:
        handle.close()


def _get_files(root: "Journal", queue: "Journal", op: dict) -> list[tuple[Path, Path]]:
    """The files beside ``op`` in ``root`` a move takes into ``queue``, `(source, target)`: its staged blob, a
    hosted dataset's copies (`.host-<sha256>`) and a queued manifest's gzip body (outbox T9.22: a `local:` run's
    ride its lane)."""
    from probe.sdk.delivery.journal.uploads import get_hosted_blobs

    blob = root.blob_path(op)
    names = ([blob.name] if blob is not None else []) + sorted(get_hosted_blobs(op))
    files = [(root.blobs_dir / name, queue.blobs_dir / name) for name in names]
    body = _get_manifest_body(root, op)
    if body is not None:
        files.append((body, queue.catalog_manifest_path(op["op_id"])))
    return files


def _get_manifest_body(journal: "Journal", op: dict) -> Path | None:
    """A queued manifest op's gzip body in ``journal`` (`catalog/<op id>.json.gz`), else None. Nothing collects
    `catalog/`, so a move removes root's once the op is written into the queue (review of #6884 R1-4)."""
    from probe.sdk.delivery.ops.ops import CATALOG_MANIFEST

    if op.get("kind") != CATALOG_MANIFEST or not isinstance(op.get("op_id"), str):
        return None
    return journal.catalog_manifest_path(op["op_id"])


def _move_batch(root: "Journal", batch: list, queue: "Journal", landed: set) -> tuple[int, bool]:
    """One batch of `move_lane`'s ops, under root's locks: how many moved, and False when a drain holds a lane."""
    moved = 0
    for path, op in batch:
        if not path.exists():  # gone since the lane was read
            continue
        body = _get_manifest_body(root, op)
        if op.get("op_id") in landed:  # a move that died after writing it into `queue`
            path.unlink(missing_ok=True)
            if body is not None:
                body.unlink(missing_ok=True)
            continue
        files = _get_files(root, queue, op)

        def link_blob(files=files) -> None:
            for source, target in files:
                if not source.exists() or target.exists():
                    continue
                target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
                try:
                    os.link(source, target)
                except OSError:
                    shutil.copy2(source, target)

        def move(target: Path, stamped: dict, path=path, body=body) -> None:
            write_text_atomic(target, json.dumps(stamped, indent=2) + "\n", mode=0o600)
            path.unlink(missing_ok=True)
            if body is not None:
                body.unlink(missing_ok=True)  # linked into `queue` first (`link_blob`)

        with holding_run_lock(root, _lane_of(op)) as locked:
            if not locked:  # a drain sends this lane's upload, its drain lock let go (#3618)
                return moved, False
            op.pop("queue_filename", None)
            op["context"] = dict(queue.context or {})
            op.pop(RUN_TOKEN_ENDED_KEY, None)  # of the token it leaves, not this queue's (`kept_key._has_dead_key`)
            queue._append(op, admitted=True, before_write=link_blob, write_op=move)
            landed.add(op.get("op_id"))
            moved += 1
    return moved, True


#: How many ops `move_lane` moves per hold of the root queue's append lock.
MOVE_BATCH = 50


#: How long `move_lane` waits for a drain of the root queue to let its lock go (it does between two ops).
MOVE_LOCK_WAIT_SECONDS = 10.0

#: How long `move_lane` promotes waiting uploads (a read, a hash and a copy of each) while it holds root's drain lock.
MOVE_PROMOTE_SECONDS = 10.0


from probe.sdk.delivery.journal.journal import Journal, log  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.ops.ops import RUN_TOKEN_ENDED_KEY, _lane_of, is_http_op, queued_ops  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.outbox.drain.accounts import (  # noqa: E402 -- pieces need each other; the front door loads this one first
    _accounts_path,
    _read_records,
    _update_records,
    recorded_account,
    recorded_scopes,
)
from probe.sdk.delivery.outbox.drain.credentials import CredentialSource, _identity_of, credential_fingerprint, get_other_server, get_waiting_key_variables, op_credential, stamp_identity  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.outbox.drain.holders import _holder_may_live, credential_holders  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.failures.restores import RESTORE_FINGERPRINT, was_restored  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.outbox.drain.lock import _take_drain_lock, holding_run_lock  # noqa: E402 -- pieces need each other; the front door loads this one first
