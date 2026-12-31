"""Artifacts over 64 MiB: staged within the outbox's disk budget, then uploaded in parts straight
to object storage (plan item (g)); rationale, callers and failure handling in DESIGN.md."""

from __future__ import annotations

import contextvars
import json
import math
import os
import threading
import time
from typing import Any, Callable

from .... import errors
from ...anchors import Anchor
from .....foundation.durable.durable import write_text_atomic
from ....delivery.outbox.drain.report import OpInProgress, UploadReplaced, mark_replaced
from ....delivery.transport.deadlines import deadline_scope, fresh_deadline_scope
from probe.sdk.artifact.storage_handlers.multipart.doors import _Busy, _abort, _create, _fields, _finish, _status
from probe.sdk.artifact.storage_handlers.multipart import parts  # parts._send_parts: one binding for tests to patch
from probe.sdk.artifact.storage_handlers.multipart.parts import _hash_in_background, _hash_staged
from probe.sdk.artifact.storage_handlers.multipart.repoint import (
    HOLDS_EVERY_BYTE,
    HOME_COPY_KEY,
    MUST_MATCH_KEY,
    describe_unsendable,
    get_server_state,
)
from probe.sdk.artifact.storage_handlers.multipart.queue import failed_dir, find_newer_version, pending, still_uploading
from probe.sdk.artifact.storage_handlers.multipart.staging import (
    StagedChanged, _check_staged, _identity, _private, get_staged_identity, get_ttl_start, release_staged)
#: Server feature: multipart uploads.
FEATURE = "artifact_multipart"
#: Server feature: multipart at a project, experiment, workspace or Shared too.
ANCHORED_FEATURE = "artifact_multipart_anchored"
#: Set by the daemon's kernel jail (`jail_policy._build_probe_policy`): this process's outbox is a
#: per-command copy whose `multipart/` ops are dropped on exit (D7 rule 1), so files over 64 MiB
#: upload synchronously in parts instead of queueing into an outbox that will be discarded.
NO_QUEUE_ENV = "PROBE_NO_MULTIPART_QUEUE"
#: Set beside it (`process._attempt`): the wall-clock time (Unix seconds) the daemon kills this command
#: (`PROBE_TIMEOUT_S`, less on a retry). A synchronous upload in parts stops short of it (Decision 33).
KILL_AT_ENV = "PROBE_KILL_AT"
#: Of the time left before that kill, at most this much is kept back to cancel the server upload and say so.
_KILL_RESERVE_SECONDS = 20.0
#: How a synchronous upload's error starts when it stopped short of the daemon's kill (`_say_out_of_time`).
OUT_OF_TIME_LINE = "the upload in parts could not finish within the Probe daemon's time limit for one command"
#: Set on any error from `complete` but a 4xx refusal (a lost answer, a 5xx, a timeout): it may have landed, so the
#: upload may be whole on the server and is never cancelled unasked.
IS_COMPLETE_UNKNOWN = "is_complete_unknown"
#: Of the time left to settle at the stop, the most asking `complete` may take (the rest is for the cancel).
_ASK_SHARE = 0.7
#: An upload not done this long after its first send gives up and its staged copy is deleted (#33).
STAGED_TTL_SECONDS = 7 * 86_400
#: Wait between polls while the server verifies (the lane's backoff grows from here).
VERIFY_POLL_SECONDS = 5.0
#: Wait while another upload of the same bytes is active in the team; it becomes a HAVE once done.
BUSY_RETRY_SECONDS = 30.0
#: Longest wait between tries meanwhile, however far backoff has grown: the server
#: hands the bytes to the next create once the other upload is idle 10 min, and a
#: 300 s backoff would take that up minutes late.
BUSY_MAX_WAIT_SECONDS = 60.0
#: Wait between looks at the background hash.
HASH_POLL_SECONDS = 2.0
#: Server-side endings after which the upload restarts from the staged copy (bytes
#: never judged wrong), at most `_MAX_RESTARTS` times: this machine was away longer
#: than the server keeps an idle upload.
_RESTARTABLE = frozenset(
    {
        "idle",
        "expired",
        "store_upload_missing",
        "verification_timed_out",
        "verification_gave_up",
        # Another create of the same bytes took over this idle upload; restarting waits on it and becomes a HAVE.
        "superseded_idle",
    }
)
_MAX_RESTARTS = 3
#: On an op's state: `_finish_rebase` kept its server upload across a local change, so the server failing its sha256
#: restarts it once instead of ending it (#6949 note 4).
KEPT_ACROSS_CHANGE_KEY = "kept_across_change"
#: How long a SYNCHRONOUS upload waits for another of the same bytes: past the
#: server's 10 min idle takeover, so a dead uploader's hold ends within it.
_SYNC_BUSY_WAIT_SECONDS = 720.0
#: A changed hardlink with nothing newer queued restarts once its file has been unchanged this long (D1).
REBASE_SETTLE_SECONDS = 10.0
#: Restarts from changed bytes before it ends as today: a pointer row and a dead letter.
MAX_REBASES = 24
#: A file that never stops changing gives up this long after its first change (E39).
SETTLE_GIVE_UP_SECONDS = 3600.0
#: The server's verdicts on bytes that changed under the upload: a hardlink op takes the newest-wins path (E3).
_CHANGED_BYTES = frozenset({"sha256_mismatch", "size_mismatch"})


def can_queue_multipart() -> bool:
    """Whether this process's outbox can retain a queued `multipart_upload` op after exit."""
    return os.environ.get(NO_QUEUE_ENV) != "1"


def get_kill_deadline() -> float | None:
    """When (`time.monotonic()`) whoever runs this process kills it (`KILL_AT_ENV`), or None when nothing will."""
    raw = os.environ.get(KILL_AT_ENV)
    if not raw:
        return None
    try:
        left = float(raw) - time.time()
    except ValueError:
        return None
    if not math.isfinite(left):  # nan never compares true, so it would never stop
        return None
    return time.monotonic() + left


def threshold_bytes() -> int:
    """Above this, ``log_artifact`` uploads in parts: the credential gate's 64 MiB whole-file limit, shared by the server relay."""
    from ....secret_gate import ScanPolicy

    return ScanPolicy().max_bytes


def over_threshold(path: str) -> bool:
    try:
        return os.path.getsize(path) > threshold_bytes()
    except OSError:
        return False


def on_dead_letter(journal: Any, client_for: Callable[..., Any], op: dict) -> None:
    """A multipart op that will never finish: abort the server's upload (parts go now,
    not at its 24 h sweep) and delete the staged copy. Best-effort; never raises. A home copy's upload is aborted only
    when the server says it lacks bytes: one verifying or verified holds the file, whatever the copy's own state says
    (review of #7334); an unanswered read leaves it to the server's sweep."""
    state = op.get("multipart") or {}
    upload = op.get("upload") or {}
    if state.get("upload_id") and state.get("state") not in ("verified", "have"):
        try:
            client = client_for(op.get("context"), op=op)
            is_whole = isinstance(state.get(HOME_COPY_KEY), dict) and get_server_state(client, op) in HOLDS_EVERY_BYTE
            if not is_whole:
                _abort(client, upload, state["upload_id"])
        except Exception:  # noqa: BLE001 -- the server sweeps an idle upload anyway
            pass
    release_staged(state)


def advance(
    client: Any,
    op: dict,
    save: Callable[[], None],
    *,
    deadline: float,
    wait_for_verify: bool = True,
    should_hash_inline: bool = True,
    journal: Any = None,
    can_abort: bool = True,
) -> dict | None:
    """Move one upload as far as ``deadline`` allows. Returns the server's answer when
    done (verified, a HAVE, or with ``wait_for_verify=False`` verifying: the server has
    every byte); raises `OpInProgress` when more remains (``retry_after`` None: parts
    went, next pass; a number: waiting on the hash, the verifier, or another upload of
    the same bytes), a permanent error when it can never finish.
    ``should_hash_inline=False`` hashes on a background thread. With the queue's ``journal``, a
    changed hardlink is newest wins (`_handle_change`); ``can_abort=False`` never DELETEs."""
    _, state = _fields(op)
    try:
        if state.get("changed_seen"):
            raise StagedChanged("the staged copy is settling after a change", status=422)
        if state.get("rebase_from") is not None and (op.get("upload") or {}).get("blob"):
            _finish_rebase(client, op, save, can_abort=can_abort)
        return _run_steps(client, op, save, deadline=deadline, wait_for_verify=wait_for_verify,
                          should_hash_inline=should_hash_inline, can_abort=can_abort)
    except StagedChanged as changed:
        if journal is None:
            raise
        _handle_change(journal, op, save, changed)
        raise  # unreachable: `_handle_change` always raises


def _handle_change(journal: Any, op: dict, save: Callable[[], None], changed: StagedChanged) -> None:
    """A hardlinked staged copy changed (D1). A newer version queued: `UploadReplaced`, settled by the drain. Else,
    once the file is unchanged `REBASE_SETTLE_SECONDS`, rehash from the staged link (`OpInProgress` meanwhile); output
    capture's op (its head was scanned, E9), a file never settling, or one past `MAX_REBASES` ends as today."""
    _, state = _fields(op)
    newer = find_newer_version(journal, op)
    if newer is not None:
        raise UploadReplaced(newer) from changed
    current = get_staged_identity(state)
    if state.get("team_feature") or current is None:
        raise changed
    server_reason = getattr(changed, "server_reason", None)
    if int(state.get("rebases") or 0) >= MAX_REBASES:
        raise changed
    if server_reason and current == state.get("identity"):
        # Only the server saw it: nothing to wait for. Rehashing the same bytes ends it as before (`_finish_rebase`).
        start_rebase(op, server_reason=server_reason)
        save()
        raise OpInProgress("the server found other bytes than were hashed; hashing the file again") from None
    now = time.time()
    since = float(state.get("changed_since") or now)
    if now - since > SETTLE_GIVE_UP_SECONDS:
        raise changed
    if _is_fenced():
        # The spill import: the pod is gone and its process ends with the pass, so a settle never finishes (N2).
        start_rebase(op)
        save()
        raise OpInProgress("the spilled file differs from what was hashed; storing its bytes") from None
    seen = state.get("changed_seen") or {}
    if seen.get("identity") != current:
        state.update(changed_seen={"identity": current, "at": now}, changed_since=since, state="settling")
        save()
        raise OpInProgress("the file changed after it was logged; waiting for it to settle",
                           retry_after=REBASE_SETTLE_SECONDS) from None
    waited = now - float(seen.get("at") or now)
    if waited < REBASE_SETTLE_SECONDS:
        raise OpInProgress("the file changed after it was logged; waiting for it to settle",
                           retry_after=REBASE_SETTLE_SECONDS - waited) from None
    start_rebase(op)
    save()
    raise OpInProgress("the file changed after it was logged; storing its newest bytes") from None


def _is_fenced() -> bool:
    from ....delivery.journal.uploads import is_drain_fenced

    return is_drain_fenced()


def start_rebase(op: dict, *, server_reason: str | None = None) -> None:
    """Point ``op`` at its staged link's bytes as they are now: rehashed next visit, then `_finish_rebase` keeps or
    replaces the server upload (E4, E11). The pod spill's pass calls it too (E10). ``server_reason``: only the
    server's verifier saw a change (E3). Counted toward `MAX_REBASES` now, and `changed_since` kept, so a file changed
    during every rehash still meets the cap and the give-up; `rehashing` yields the one-upload turn (E39)."""
    upload, state = _fields(op)
    state["rebase_from"] = {"blob": upload.get("blob"), "upload_id": state.get("upload_id"),
                            **({"server_reason": server_reason} if server_reason else {})}
    state["identity"] = get_staged_identity(state) or state.get("identity")
    state["state"] = "rehashing"
    state["rebases"] = int(state.get("rebases") or 0) + 1
    state.pop("changed_seen", None)
    upload["blob"] = None


def _finish_rebase(client: Any, op: dict, save: Callable[[], None], *, can_abort: bool) -> None:
    """The newest bytes are hashed. The same sha256 while the server still says ``uploading`` or ``verifying`` (a
    spill whose pod sent every part, #6930 M1): keep that upload (no part sent twice). Else start a new one: save the
    reset op first, then abort the old one, so a crash between leaves an orphan the server sweeps, never an op naming
    an aborted upload (E6). The server refusing the same sha256 ends it, unless that upload was kept across a change:
    its parts may have been read mid-change (A→B→A), so it restarts once (`KEPT_ACROSS_CHANGE_KEY`)."""
    upload, state = _fields(op)
    old = state["rebase_from"]
    old_id = old.get("upload_id")
    if old.get(MUST_MATCH_KEY) and old.get("blob") != upload["blob"]:
        # A home copy's file on the machine that took it (`resume_from_source`): other bytes than were logged.
        why = f"its bytes there are not the ones logged (sha256 {upload['blob']}, logged {old.get('blob')})"
        # Its reference row names the bytes the run logged, as a node's changed file's does: never these, which it
        # never logged (cluster repro rewrite1 on #7334).
        upload["blob"] = old.get("blob")
        save()
        raise errors.ValidationError(describe_unsendable(op, why), status=422)
    is_refused_again = bool(old.get("server_reason")) and old.get("blob") == upload["blob"]
    if is_refused_again and not state.get(KEPT_ACROSS_CHANGE_KEY):
        # The bytes are the ones the server refused: not a local change, so it ends as it did before E3.
        raise errors.ValidationError(f"the server failed this upload ({old['server_reason']})", status=422)
    state.pop("changed_since", None)  # the newest bytes are hashed: a later change starts a fresh give-up clock
    if old_id and old.get("blob") == upload["blob"] and not is_refused_again:
        found = _status(client, upload, old_id) or {}
        kept = found.get("state")
        if old.get(MUST_MATCH_KEY) and kept in ("failed", "aborted"):
            # A home copy's upload the server ended: started again only as its node would (`_RESTARTABLE`, its cap),
            # never past `artifact_deleted` (Devin on #7334).
            reason, restarts = found.get("failure_reason"), int(state.get("restarts") or 0)
            if reason not in _RESTARTABLE or restarts >= _MAX_RESTARTS:
                raise errors.ValidationError(f"the server {kept} this upload ({reason or 'no reason'})", status=422)
            state["restarts"] = restarts + 1
        # A home copy's upload its node saw through before it died is done: these bytes, already stored.
        if kept in ("uploading", "verifying") or (kept == "verified" and old.get(MUST_MATCH_KEY)):
            # Not a restart after all (E4): `start_rebase`'s count is taken back (a home copy's took none).
            rebases = int(state.get("rebases") or 0) - (0 if old.get(MUST_MATCH_KEY) else 1)
            state.update(state=kept, rebases=max(0, rebases))
            state[KEPT_ACROSS_CHANGE_KEY] = True
            state.pop("rebase_from")
            save()
            return
    state.update(upload_id=None, artifact_id=None, part_size=None, part_count=None, state="staged")
    state.pop(KEPT_ACROSS_CHANGE_KEY, None)
    state.pop("rebase_from")
    save()
    if old_id and can_abort:
        try:
            _abort(client, upload, old_id)
        except Exception:  # noqa: BLE001 -- the server sweeps an idle upload anyway
            pass


def _run_steps(
    client: Any,
    op: dict,
    save: Callable[[], None],
    *,
    deadline: float,
    wait_for_verify: bool,
    should_hash_inline: bool,
    can_abort: bool,
) -> dict | None:
    upload, state = _fields(op)
    started = get_ttl_start(state)  # None until the server first takes the upload (#33)
    if started is not None and time.time() - started > STAGED_TTL_SECONDS:
        raise errors.ValidationError(
            "this artifact's multipart upload did not finish within 7 days of its first send; "
            "its staged copy is deleted",
            status=422,
        )
    if not upload.get("blob"):
        hashed = (
            _hash_staged(state) if should_hash_inline else _hash_in_background(op.get("op_id") or "", state)
        )
        if hashed is None:
            raise OpInProgress("hashing the staged copy", retry_after=HASH_POLL_SECONDS)
        upload["blob"], upload["size_bytes"] = hashed
        rehashed = state.get("state") == "rehashing"
        save()
        if state.get("rebase_from") is not None:
            _finish_rebase(client, op, save, can_abort=can_abort)
        if rehashed:
            # It hashed without the one-upload turn: its parts go once the turn is its again.
            raise OpInProgress("hashed the file's newest bytes; its parts go on its turn")
    completes = 0
    while True:
        if not state.get("upload_id"):
            try:
                created = _create(client, upload)
            except _Busy:
                if state.get("state") != "busy":
                    state["state"] = "busy"  # the one-at-a-time turn passes on
                    save()
                raise OpInProgress(
                    "another upload of these bytes is in progress",
                    retry_after=BUSY_RETRY_SECONDS,
                    wake_by=BUSY_MAX_WAIT_SECONDS,
                ) from None
            if created.get("have"):
                state["state"] = "have"
                state["artifact_id"] = created.get("artifact_id")
                release_staged(state)
                return created
            state.update(
                upload_id=created["upload_id"],
                artifact_id=created.get("artifact_id"),
                part_size=created["part_size"],
                part_count=created["part_count"],
                state=created.get("state") or "uploading",
                first_send_at=state.get("first_send_at") or time.time(),  # a restart keeps the first (#33)
            )
            save()
        try:
            status = _status(client, upload, state["upload_id"]) or {}
        except BaseException as lost:
            if completes:  # a `complete` went out before this read: the upload may be whole (#7098)
                _mark_complete_unknown(lost)
            raise
        current = status.get("state")
        if current != state.get("state"):
            state["state"] = current
            save()
        if current == "verified":
            release_staged(state)
            return status
        if current in ("failed", "aborted"):
            reason = status.get("failure_reason")
            if reason in _CHANGED_BYTES and state.get("stage_mode") == "hardlink":
                # Bytes changed under the upload that the identity check missed (one mtime tick, E3).
                missed = StagedChanged(f"the server {current} this upload ({reason})", status=422)
                missed.server_reason = reason
                raise missed
            restarts = int(state.get("restarts") or 0)
            if reason in _RESTARTABLE and restarts < _MAX_RESTARTS:
                # The server gave up while this machine was away (e.g. past its 24 h idle
                # abort); the staged bytes are still right: start anew.
                _check_staged(state)
                state.update(
                    upload_id=None,
                    part_size=None,
                    part_count=None,
                    state="staged",
                    restarts=restarts + 1,
                )
                state.pop(KEPT_ACROSS_CHANGE_KEY, None)
                save()
                continue
            raise errors.ValidationError(
                f"the server {current} this upload ({reason or 'no reason'})", status=422
            )
        if current == "verifying":
            if not wait_for_verify:
                release_staged(state)
                return status
            raise OpInProgress("the server is verifying the upload", retry_after=VERIFY_POLL_SECONDS)
        if current != "uploading":
            raise errors.ValidationError(f"unknown multipart state {current!r}", status=422)
        todo = sorted(
            set(status.get("missing_parts") or ()) | set(status.get("wrong_size_parts") or ())
        )
        if not todo:
            _check_staged(state)
            if completes >= 2:
                # Every part listed yet complete keeps refusing: back off, don't spin.
                raise errors.ServerError("multipart complete keeps refusing", status=503)
            completes += 1
            try:
                _finish(client, upload, state["upload_id"])
            except errors.ConflictError as exc:
                detail = exc.detail if isinstance(exc.detail, dict) else {}
                if detail.get("state") != "uploading":
                    raise
                continue
            except BaseException as lost:  # an interrupt too: the request may be out
                _mark_complete_unknown(lost)
                raise
            continue
        if time.monotonic() >= deadline:
            raise OpInProgress(f"{len(todo)} part(s) of this artifact still to send")
        _check_staged(state)
        parts._send_parts(client, upload, state, todo, deadline, save)
        _check_staged(state)


def _mark_complete_unknown(lost: BaseException) -> None:
    """``lost`` came after a `complete` went out: unless the server refused it (a 4xx), it may have landed, so
    `upload_now` must not cancel the upload unasked (`IS_COMPLETE_UNKNOWN`)."""
    if not 400 <= (getattr(lost, "status", None) or 0) < 500:
        setattr(lost, IS_COMPLETE_UNKNOWN, True)


def resolve_changed_versions(journal: Any) -> None:
    """Newest wins on a closing pod, before its spill is packed (E10): an op whose hardlink changed goes to
    `discarded/` when a newer version is queued, else is reset to restart from the bytes now there (no settle wait:
    the pod is closing). Output capture's op is left as it is (E9). Never raises."""
    for path, op in pending(journal):
        try:
            state = op["multipart"]
            current = get_staged_identity(state)
            if state.get("stage_mode") != "hardlink" or current in (None, state.get("identity")):
                continue
            newer = find_newer_version(journal, op)
            if newer is not None:
                mark_replaced(op, newer)
                journal.mark_settled(op)
                write_text_atomic(path, json.dumps(op, indent=2) + "\n", mode=0o600)
                target = journal._discard_dir()
                target.mkdir(parents=True, exist_ok=True, mode=0o700)
                os.replace(path, target / path.name)
                journal.count_settled_undelivered([op])
                release_staged(state)
            elif not state.get("team_feature"):
                start_rebase(op)
                write_text_atomic(path, json.dumps(op, indent=2) + "\n", mode=0o600)
        except Exception:  # noqa: BLE001 -- the spill packs it as it is
            continue


def settle_reason(client: Any) -> str | None:
    """Why nothing would finish this client's uploads after exit, or None if a detached worker on durable storage will."""
    if not getattr(client, "_auto_drain", False):
        return "this process sends its own writes, and nothing sends them after it exits"
    try:
        from ....run.launch import ephemeral

        where = ephemeral.describe(str(client.journal.dir))
    except Exception:  # noqa: BLE001 -- unknown: trust the worker
        return None
    if not where.get("durable", True):
        return f"the outbox is on {where.get('reason') or 'a disposable disk'} and goes with this machine"
    return None


def settle_for_close(client: Any, op_ids: list[str], deadline: float, *, why: str) -> int:
    """See this run's multipart uploads through before exit (the `settle_reason` case).
    Each is done once the server has every byte. Anything unfinished by ``deadline``
    becomes a reference row, its server upload aborted and staged copy deleted.
    Returns how many were recorded."""
    from ....delivery import journal as journal_module
    from ....delivery.journal.failures.failed_runs import remember_failed_run

    journal = client.journal
    wanted = set(op_ids)
    for path, op in pending(journal):
        if op.get("op_id") in wanted and (op.get("multipart") or {}).get("until") != "verifying":
            op["multipart"]["until"] = "verifying"
            write_text_atomic(path, json.dumps(op, indent=2) + "\n", mode=0o600)
    factory = client._outbox_client_factory()
    # Reserved for recording what fails: runs after the uploads, within the same close budget.
    stop_at = deadline - min(10.0, 0.25 * max(0.0, deadline - time.monotonic()))
    while time.monotonic() < stop_at and still_uploading(journal, list(wanted)):
        report = journal_module.drain(
            journal,
            only_ops=wanted,
            client_factory=factory,
            lock_timeout=max(0.0, stop_at - time.monotonic()),
        )
        if not (report.delivered or report.dead_lettered or report.in_progress):
            waits = [s.retry_after or 1.0 for s in report.stalled_runs.values()] or [1.0]
            time.sleep(max(0.0, min(min(waits), stop_at - time.monotonic())))
    from probe.sdk.delivery.ops.ops import RENAME_PENDING_KEY

    left = [(p, o) for p, o in pending(journal) if o.get("op_id") in wanted]
    for path, op in left:
        op["last_error"] = f"the run closed before this upload finished: {why}"
        op.pop(RENAME_PENDING_KEY, None)  # a failure of its own, as `settle_failure` drops it: never finished as a rename
        recorded = False
        try:
            recorded = journal_module._record_upload_fallback(journal, client, op)
        except Exception:  # noqa: BLE001 -- best-effort, like the dead-letter fallback
            recorded = False
        shaped = None if recorded else journal_module._upload_fallback_request(op)
        if shaped is not None:
            # Queued in the run's lane like any write; the deferred close or next process carries it.
            try:
                journal.append_http("POST", shaped[0], shaped[1], run_ref=op.get("run_ref"))
            except Exception:  # noqa: BLE001 -- nothing more to try
                pass
        on_dead_letter(journal, lambda *_a, **_k: client, op)
        target = _private(failed_dir(journal)) / path.name
        op["blocking"] = False
        write_text_atomic(path, json.dumps(op, indent=2) + "\n", mode=0o600)
        os.replace(path, target)
        remember_failed_run(target, op)
    return len(left)


def upload_now(
    client: Any,
    *,
    run_id: str | None = None,
    name: str,
    src: str,
    kind: str | None,
    content_type: str | None,
    meta: dict | None,
    timeline_event_id: str | None,
    step_index: int | None,
    anchor: str = Anchor.RUN.value,
    anchor_id: str | None = None,
    coords: dict | None = None,
    labels: dict | None = None,
    sha256: str | None = None,
) -> dict:
    """The synchronous door (``sync=True``, ``strict``, a fail-closed or queue-less
    client; `probe artifact add --sync`): hash, send every part, complete, return once
    the server is verifying. Blocks for the whole transfer. ``anchor``/``anchor_id`` as in `build_op`.

    Reads the file in place, not a staged copy; the identity check (inode, size, mtime
    around every step) refuses the upload if another thread rewrites it. ``sha256``: the only bytes to send; any
    other raise before the server hears of the upload."""
    anchor = Anchor(anchor).value
    if anchor == Anchor.RUN.value:
        anchor_id = run_id
    st = os.stat(src)
    op = {
        "op_id": "sync",
        "multipart": {
            "staged_path": os.path.abspath(src),
            "stage_mode": "none",
            "identity": _identity(st),
            "staged_at": time.time(),
            "upload_id": None,
            "state": "staged",
        },
        "upload": {
            "anchor": anchor,
            "anchor_id": anchor_id,
            "name": name,
            "src_path": os.path.abspath(src),
            "blob": None,
            "size_bytes": st.st_size,
            "content_type": content_type,
            "kind": kind,
            "meta": meta,
            "timeline_event_id": timeline_event_id,
            "step_index": step_index,
            **({"coords": coords} if coords else {}),
            **({"labels": labels} if labels else {}),
        },
    }
    if sha256 is not None:
        op["upload"]["blob"], op["upload"]["size_bytes"] = _hash_staged(op["multipart"])
        if op["upload"]["blob"] != sha256:
            raise errors.ValidationError(f"{src} changed since it was read: nothing was uploaded", status=422)
    kill_at = get_kill_deadline()
    if kill_at is None:
        try:
            return _upload_whole(client, op)
        except BaseException:
            on_dead_letter(None, lambda *_a, **_k: client, op)
            raise
    # The daemon kills this process at `kill_at` (`KILL_AT_ENV`): stop short of it, keeping time to settle the
    # server's upload (most of the reserve) and to say so and exit (the rest), so its time limit orphans none.
    stop_at = kill_at - min(_KILL_RESERVE_SECONDS, 0.25 * max(0.0, kill_at - time.monotonic()))
    settle_by = stop_at + 0.75 * (kill_at - stop_at)
    cutting = parts.should_cut_mid_part.set(True)
    try:
        with deadline_scope(stop_at):
            return _upload_whole(client, op, stop_at=stop_at)
    except BaseException as failed:
        is_complete_unknown = getattr(failed, IS_COMPLETE_UNKNOWN, False)
        # A connection cut at the stop, or a retry refused for want of time, is the time limit too.
        is_at_stop = time.monotonic() >= stop_at and isinstance(
            failed, (_OutOfTime, errors.TransportError, errors.ServerError, errors.UploadRefused))
        with fresh_deadline_scope(settle_by):
            # A caller's own, earlier deadline, or an interrupt: no time to ask, and nothing that may be whole is cut.
            if (isinstance(failed, errors.DeadlineExceeded) and not is_at_stop) or not isinstance(failed, Exception):
                _release_upload(client, op, by=settle_by, can_cancel=not is_complete_unknown)
                raise
            if not (is_at_stop or is_complete_unknown):
                if _release_upload(client, op, by=settle_by, can_cancel=True):
                    raise errors.ValidationError(_say_left(str(failed)), status=422) from failed
                raise
            ask_by = max(stop_at, time.monotonic() + _ASK_SHARE * max(0.0, settle_by - time.monotonic()))
            try:
                return _settle_upload(client, op, ask_by=ask_by, settle_by=settle_by,
                                      cause=None if is_at_stop else failed)
            except BaseException:
                op["multipart"]["upload_id"] = None  # settled there (or interrupted): never cancelled here
                on_dead_letter(None, lambda *_a, **_k: client, op)  # releases the staged copy
                raise
    finally:
        parts.should_cut_mid_part.reset(cutting)


def _release_upload(client: Any, op: dict, *, by: float, can_cancel: bool) -> bool:
    """`on_dead_letter` for `upload_now` before a kill: it cancels (when ``can_cancel``: no `complete` of this
    process may be out) only an upload the server says is missing parts (a resumed one may be another process's,
    verifying or about to), and every request is bounded by ``by``. True when an upload that may be whole was left."""
    state, upload = op["multipart"], op["upload"]
    upload_id = state.get("upload_id")
    is_left = bool(upload_id) and state.get("state") not in ("verified", "have")
    if can_cancel and is_left:
        try:
            seen = _call_within(time.monotonic() + _ASK_SHARE * max(0.0, by - time.monotonic()),
                                lambda: _status(client, upload, upload_id))
        except Exception:  # noqa: BLE001 -- no answer: left for the server's idle sweep
            seen = None
        if isinstance(seen, dict) and seen.get("state") == "uploading" and (
                seen.get("missing_parts") or seen.get("wrong_size_parts")):
            _send_cancel(client, upload, upload_id, by=by)
            is_left = False  # it cannot be whole
        elif isinstance(seen, dict) and seen.get("state") in ("aborted", "failed"):
            is_left = False
    state["upload_id"] = None  # cancelled above, or never: `on_dead_letter` only releases the staged copy
    on_dead_letter(None, lambda *_a, **_k: client, op)
    return is_left


class _OutOfTime(Exception):
    """Parts were still to send at `upload_now`'s stop."""


def _upload_whole(client: Any, op: dict, *, stop_at: float = float("inf")) -> dict:
    """Advance `op` until the server holds every byte, waiting out another upload of the same bytes."""
    waited = 0.0
    while True:
        try:
            return advance(client, op, lambda: None, deadline=stop_at, wait_for_verify=False) or {}
        except OpInProgress as waiting:
            pause = waiting.retry_after or 0
            if not pause and time.monotonic() >= stop_at:
                raise _OutOfTime() from None  # parts left at `stop_at`
            # "Another upload of these bytes is in progress": wait it out, unless the wait would pass a limit.
            if waited + pause > _SYNC_BUSY_WAIT_SECONDS or time.monotonic() + pause >= stop_at:
                raise errors.ConflictError(
                    "another upload of these bytes is still in progress in this team"
                ) from None
            time.sleep(pause)
            waited += pause


def _say_out_of_time(outcome: str, reason: str | None = None) -> str:
    """The out-of-time error: what became of the server's upload (`_settle_upload`'s outcome), and what to do."""
    what = {
        "cancelled": " and its server upload cancelled (nothing partial is kept)",
        "ended": f" and the server ended its upload ({reason or 'it is gone'}; nothing partial is kept)",
        "idle": " (Probe discards what it holds of it once that sits idle)",
        "unknown": (". The server did not answer whether it holds the whole file, so its upload was left as it is: "
                    "it may still finish verifying and show as recorded, or be discarded once it sits idle"),
    }[outcome]
    stopped = f"{OUT_OF_TIME_LINE}, so it was stopped{what}"
    if outcome == "ended" and reason == "artifact_deleted":  # a rerun would bring back what someone deleted
        return f"{stopped}. Its artifact was deleted while it uploaded: do not upload it again unless the researcher asks"
    # Only the daemon sets the kill time, while it records the chat. The main agent's `probe artifact add` is then
    # the daemon's write and refused unless the researcher asked for it (`--manual`, `write_gate`): the daemon
    # never hands that flag on by itself, so the researcher decides.
    unknown = outcome == "unknown"  # the server may still be verifying it whole
    return (f"{stopped}. Do not run it again from here: it would stop the same way. Say in your reply that this file "
            + ("may not be recorded" if unknown else "was not recorded")
            + " (name it by its full path), so the researcher can decide whether to add it; at their ask the main "
            "agent runs that `probe artifact add` with `--manual`, outside this time limit"
            + (", only if it still does not show as recorded a few minutes later" if unknown else ""))


def _say_left(what: str) -> str:
    """Before the stop, the upload failed (``what``) and its server upload was left: it may still finish."""
    return (f"{what}. Its server upload was left as it is: it may still finish verifying and show as recorded, or be "
            "discarded once it sits idle. Check whether it shows as recorded before uploading it again")


def _settle_upload(client: Any, op: dict, *, ask_by: float, settle_by: float, cause: BaseException | None) -> dict:
    """Settle the server's upload after `upload_now` stopped (``cause`` None: out of time) or after its `complete`
    got no answer (``cause``). Asks `complete` again until ``ask_by``: a whole upload is kept and returned. It is
    cancelled only when the server says parts are missing; with no answer it may be whole and verifying, so it is
    left (the server's idle sweep ends a dead one). Raises the out-of-time error, or ``cause``, saying which."""
    state, upload = op["multipart"], op["upload"]
    upload_id = state.get("upload_id")
    if not upload_id:  # never created, or its create's answer was cut: nothing this process can cancel
        raise errors.ValidationError(_say_out_of_time("idle"), status=422)
    seen = _fetch_completion(client, upload, upload_id, by=ask_by) or {}
    if seen.get("state") in ("verifying", "verified"):
        state["state"] = seen["state"]
        release_staged(state)
        return {"upload_id": upload_id, "artifact_id": state.get("artifact_id"), **seen}
    state["upload_id"] = None  # settled here: `on_dead_letter` must not try again, unbounded
    if seen.get("state") == "uploading":  # the server says parts are missing: it cannot be whole
        outcome = "cancelled" if _send_cancel(client, upload, upload_id, by=settle_by) else "idle"
    elif seen:
        outcome = "ended"
    else:
        outcome = "unknown"
    if cause is None:
        raise errors.ValidationError(_say_out_of_time(outcome, seen.get("failure_reason")), status=422)
    if outcome == "unknown":
        raise errors.ValidationError(_say_left(f"the server did not answer the upload's last step ({cause})"),
                                     status=422) from cause
    raise cause


def _fetch_completion(client: Any, upload: dict, upload_id: str, *, by: float) -> dict | None:
    """What the server says of ``upload_id`` by ``by``: asks `complete` (idempotent: one already verifying answers
    so), then its status, then `complete` again, until one settles it. The answer (``verifying``), a
    refusal's detail (``uploading`` with its missing parts, or ended or gone), or None when nothing settled it."""
    whole = None  # a 409 saying it is verifying (kept: its row comes from the next ask), or a 404
    for ask in (_finish, _status, _finish):
        try:
            seen = _call_within(by, lambda ask=ask: ask(client, upload, upload_id))
        except errors.ConflictError as refused:
            seen = refused.detail if isinstance(refused.detail, dict) else {}
            if seen.get("state") in ("verifying", "verified"):
                whole, seen = {"upload_id": upload_id, "state": seen["state"]}, {}
        except errors.NotFoundError:  # no such upload, or its run hidden (a workspace limit): ask on
            whole, seen = whole or {"state": "gone"}, {}
        except Exception:  # noqa: BLE001 -- no answer: it may have landed, so ask again while there is time
            seen = None
        seen = seen if isinstance(seen, dict) else {}
        if seen.get("state") in ("verifying", "verified", "aborted", "failed") or (
                seen.get("state") == "uploading" and (seen.get("missing_parts") or seen.get("wrong_size_parts"))):
            return seen
        if time.monotonic() >= by:
            break
    return whole


def _send_cancel(client: Any, upload: dict, upload_id: str, *, by: float) -> bool:
    """DELETE the server's upload by ``by``; True when the server confirmed it."""
    try:
        _call_within(by, lambda: _abort(client, upload, upload_id))
        return True
    except Exception:  # noqa: BLE001 -- the server sweeps an idle upload
        return False


def _call_within(by: float, call: Callable[[], Any]) -> Any:
    """``call()`` with ``by`` (`time.monotonic()`) as a hard limit. The transport bounds each socket wait by the
    deadline, not the whole request (`_attempt_timeout`), so a slow answer could pass the kill: the call runs on a
    daemon thread that is given up on at ``by`` (`errors.DeadlineExceeded`; the request may still land)."""
    outcome: dict = {}

    def run() -> None:
        try:
            with fresh_deadline_scope(by):
                outcome["answer"] = call()
        except BaseException as exc:  # noqa: BLE001 -- handed to the caller
            outcome["error"] = exc

    worker = threading.Thread(target=contextvars.copy_context().run, args=(run,), name="probe-multipart-settle",
                              daemon=True)
    worker.start()
    worker.join(max(0.0, by - time.monotonic()))
    if worker.is_alive():
        raise errors.DeadlineExceeded("no answer from the server before the daemon's time limit")
    if "error" in outcome:
        raise outcome["error"]
    return outcome.get("answer")
