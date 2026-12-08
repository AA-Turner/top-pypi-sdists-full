"""OpHandler and the registry of what the drain calls above it by name; delivers one op under its writer's
attribution scope."""

from __future__ import annotations
import importlib
import json
import os
from contextlib import ExitStack, contextmanager, nullcontext
from pathlib import Path
from typing import TYPE_CHECKING, Any, Callable, Protocol
from ... import errors
from ....foundation.durable.durable import (
    fsync_directory,
    write_text_atomic)
from ...artifact.hashing import fingerprint
# The drain reaches the upload handler's refusal fallback through this interface (a leaf).
from .op_handlers.upload import _record_upload_fallback, _upload_fallback_request  # noqa: F401
# At module load, not in the drain: a module first imported while a script exits clears
# its pending KeyboardInterrupt (tests/test_ctrlc_exit_code.py).
from ...values import unstorable
from ...own_credentials import to_redacted_json
from ....foundation.idempotency import idempotency as idempotency_routes
from .ignored_points import record_ignored
from .ops import CHILD_CREATE_KIND

if TYPE_CHECKING:
    from probe.sdk.delivery.journal.journal import Journal


class OpHandler(Protocol):
    """Delivers one queued op of its kind (create_run, multipart_upload); raises the transport or
    client error when it fails."""

    def __call__(self, journal: Journal, client: Any, *args: Any) -> dict | None: ...


#: What the drain calls whose code lives above it, "module:function": four op kinds'
#: handlers (an offline run's create, a multipart upload's slice, a queued note change, a debug log), the offline
#: create's two hooks (bind local ids -> None; hold lineage until the run exists -> bool)
#: the samples batch's send-time gate (client, body -> body; `gate_samples_body`) and the stall report's
#: (client, method, path, body -> body; `gate_write_body`).
#: Looked up per call so the drain never imports them.
OP_HANDLERS = {
    "create_run": "probe.sdk.delivery.ops.op_handlers.create_run:deliver_create",
    "diagnostic_bundle": "probe.sdk.delivery.ops.op_handlers.diagnostic_bundle:deliver_bundle",
    "local_run_refs": "probe.sdk.delivery.ops.op_handlers.create_run:bind_local_refs",
    "lineage_gate": "probe.sdk.delivery.offline.lineage:lineage_gate",
    "multipart_upload": "probe.sdk.delivery.ops.op_handlers.multipart_upload:execute_op",
    "note_change": "probe.sdk.delivery.ops.op_handlers.note_change:deliver_note_change",
    "samples_gate": "probe.sdk.run.samples.wire:gate_samples",
    "stall_gate": "probe.sdk.delivery.outbox.stall.stall:gate_stall_report",
}
#: The storage handler multipart_upload ops stage through: the drain gcs its staging,
#: lists its queue and aborts a dead-lettered upload with it.
MULTIPART_STORAGE = "probe.sdk.artifact.storage_handlers.multipart"


def op_handler(name: str) -> Callable[..., Any]:
    """What `OP_HANDLERS` names (an `OpHandler` for an op kind), looked up on every call (a patch on it is seen)."""
    module, _, attribute = OP_HANDLERS[name].partition(":")
    return getattr(importlib.import_module(module), attribute)


def gate_samples_body(client: Any, method: str, path: str, body: Any) -> Any:
    """``body`` as ``client``'s server stores it when it is a `/samples/batch` POST: the fields an older server would
    drop with a 2xx come off, with a warning (RL sample capture D7). Every other write is returned as is."""
    if not isinstance(body, dict) or str(method).upper() != "POST":
        return body
    if routes.classify(method, path).op is not routes.WriteOp.SAMPLES:
        return body
    return op_handler("samples_gate")(client, body)


def gate_write_body(client: Any, method: str, path: str, body: Any) -> Any:
    """``body`` as ``client``'s server reads it, at send time: a samples batch through `gate_samples_body`, a stall
    report without the fields an older server would not keep apart (PR21). Every other write is returned as is."""
    return op_handler("stall_gate")(client, method, path, gate_samples_body(client, method, path, body))


def build_samples_kwargs(client: Any, method: str, path: str, attempts: int, ack: dict[str, Any]) -> dict[str, Any]:
    """`transport.request` keyword arguments for a write: ``ack`` (`build_async_ack_kwargs`), plus on a
    `/samples/batch` POST the resend ask (`wire.get_resend_headers`) for its send number ``attempts``."""
    if str(method).upper() != "POST" or routes.classify(method, path).op is not routes.WriteOp.SAMPLES:
        return ack
    resend = importlib.import_module("probe.sdk.run.samples.wire").get_resend_headers(client, attempts)
    if not resend:
        return ack
    return {**ack, "extra_headers": {**ack.get("extra_headers", {}), **resend}}


def multipart_storage(piece: str = "") -> Any:
    """The multipart storage handler's front door, or one of its pieces."""
    return importlib.import_module(f"{MULTIPART_STORAGE}.{piece}" if piece else MULTIPART_STORAGE)


@contextmanager
def _delivery_scope(op: dict):
    """Deliver ``op`` as its writer queued it: under its persisted attribution, as the
    agent session that queued it, dated when its work happened
    (`agent_session.EVENT_AT_HEADER`, swarm friction R2), so a write the backlog held an
    hour counts that session's effort when it happened, whichever process drains it. An
    op from an older SDK names no session: sent as before (drainer's session, at
    arrival). A run process's op goes as the run's (`X-Probe-Write-Origin`, R41); every
    other op, an older SDK's included, with no origin."""
    from ..transport.headers import attribution_scope, event_at_scope, queued_origin_scope, queued_session_scope

    with ExitStack() as scope:
        scope.enter_context(attribution_scope(op.get("attribution", "ambient")))
        scope.enter_context(queued_origin_scope(op.get("write_origin")))
        if "agent_session" in op:
            scope.enter_context(queued_session_scope(op["agent_session"]))
            scope.enter_context(event_at_scope(_queued_at(op) or None))
        yield


def _execute(
    journal: Journal,
    client,
    op_path: Path,
    op: dict,
    run_ids: dict[str, str] | None = None,
    *,
    direct: bool = False,
) -> dict | None:
    """Deliver one op; raises the transport/client error on failure. Field guards raise
    ValidationError (permanent -> dead letter): a KeyError would classify transient and
    wedge the FIFO on a malformed op forever."""
    _refuse_unsafe_body(op)
    _refuse_expired_key(op)
    run_ids = {} if run_ids is None else run_ids
    if op.get("kind") in ("create_run", CHILD_CREATE_KIND):
        # A `local:` run's create: an offline run's (plan 2.12, `probe sync`), or a run opened while Probe was
        # unreachable (T9.8, the outbox itself). An older worker (0.192.0+) delivers a plain one too, with its own
        # `deliver_create`: the creation key keeps it single (E20). A deferred child's names its parent in fields
        # an older `deliver_create` does not read, so it has its own kind, which an older worker holds.
        return op_handler("create_run")(journal, client, op, op_path)
    if str(op.get("run_ref") or "").startswith("local:"):
        # ...and every later op of that run: `local:<key>` becomes the create's id (asked of the server once
        # when another node's queue made it, E8). Raises OfflineRunNotCreated while it has none.
        op_handler("local_run_refs")(journal, op, client)
        if op_handler("lineage_gate")(journal, client, op):
            # A read/write list this server does not take (`run_inputs`/`run_outputs`):
            # dropped as delivered, never sent to 404.
            return {"dropped": "lineage feature not declared"}
    if is_http_op(op):
        response = _send_http(client, op, run_ids)
        # What a metrics answer ignored, for the training process to warn about (`ignored_points.py`).
        record_ignored(journal.dir, op["method"], op["path"], response)
        return response
    if op.get("kind") == NOTE_CHANGE:
        # A note write queued while Probe was unreachable: re-read, re-apply, never overwrite.
        return op_handler(NOTE_CHANGE)(journal, client, op, op_path)
    if op.get("kind") == "multipart_upload":
        # Plan (g): an artifact over 64 MiB, one slice per visit (see
        # `sdk/artifact/storage_handlers/multipart/multipart.py`); raises OpInProgress until done.
        return op_handler("multipart_upload")(journal, client, op_path, op)
    if op.get("kind") == DIAGNOSTIC_BUNDLE:
        # A debug log `probe doctor --bundle --send` could not send (T9.23): slot, zip, complete.
        return op_handler(DIAGNOSTIC_BUNDLE)(journal, client, op_path, op)
    if op.get("kind") == CATALOG_MANIFEST:
        # A folder dataset's manifest, ahead of its registration (Q9).
        return _send_catalog_manifest(journal, client, op)
    if op.get("kind") != "upload":
        raise errors.ValidationError(
            f"unknown journal op kind {op.get('kind')!r}", status=422
        )
    return _send_upload(journal, client, op_path, op, run_ids, direct=direct)


def _refuse_expired_key(op: dict) -> None:
    """A keyed op whose first send may have landed longer ago than the server keeps its key (T9.1, D2):
    resent, it could be written twice, so it is set aside with its body (`KeyExpired`), never sent."""
    if isinstance(op.get("idempotency_key"), str) and is_key_past_life(op):
        op[KEY_EXPIRED_KEY] = True
        raise errors.KeyExpired(
            f"{get_set_aside_text(op.get('op_id'), 'its first send is past the key life Probe keeps')}. "
            f"{op.get('method')} {op.get('path')}", status=422)


def _refuse_unkept_key(client, op: dict, body: Any) -> None:
    """A keyed op that may have landed is resent only when the server keeps its key: it declares it keys
    the route (E13), and the body is within the server's keyed cap (E12; a bigger one it runs unkeyed).
    Otherwise a resend could write it twice, so it is set aside for a person (`KeyNotKept`). Asking may
    raise (the server is away): transient, as any send's failure."""
    if not isinstance(op.get("idempotency_key"), str) or FIRST_SENT_KEY not in op:
        return
    method, path = str(op.get("method") or ""), str(op.get("path") or "")
    if idempotency_routes.is_replay_safe(method, path):
        return
    from ..sender.resend_rule import is_key_kept

    # Measured as the transport sends it (`Transport.request`).
    size = 0 if body is None else len(to_redacted_json(body).encode())
    if size > idempotency_routes.MAX_KEYED_BODY_BYTES:
        why = f"its {size}-byte body is over the 1 MiB Probe keys"
    elif not is_key_kept(client, method, path):
        why = "this Probe server does not keep its key"
    else:
        return
    op[KEY_EXPIRED_KEY] = True
    raise errors.KeyNotKept(f"{get_set_aside_text(op.get('op_id'), why)}. {method} {path}", status=422)


def _refuse_unsafe_body(op: dict) -> None:
    """Raise ValidationError (and mark the op `rejected_http`) for a body that cannot be sent."""
    try:
        # Body depth uses the same origin as enqueue/transport validation.
        for value in op.values():
            unstorable.has_nul(value)
    except errors.ValidationError:
        # A malformed legacy body cannot safely pass recursive scrubbing: retain the
        # delivery identity and the refusal, never persist raw secrets because validation
        # failed. Mark the omitted payload explicitly.
        retained = {}
        for key in ("schema", "op_id", "run_ref", "blocking", "correlation", "attempts"):
            value = op.get(key)
            if value is None or isinstance(value, (str, bool, int, float)):
                # scanning disabled: retained[key] = default_scrub(value, key=key)
                retained[key] = value
        retained.update(
            kind="rejected_http",
            validation_error="Queued payload exceeded structural validation limits",
            body={"probe.rejected_payload": "omitted: unsafe JSON structure"},
        )
        op.clear()
        op.update(retained)
        raise errors.ValidationError("Queued payload exceeded structural validation limits", status=422)
    if is_http_op(op):
        # Preserve refusal through scrub and retries, including older drainers.
        try:
            unstorable.validate_nuls(
                op.get("body"), path=op.get("path", ""), method=op.get("method", "")
            )
        except errors.ValidationError:
            op["kind"] = "rejected_http"
            op["validation_error"] = "Queued HTTP payload failed local NUL validation"
    # scanning disabled: op.update(scrub_op(op))
    if op.get("kind") == "rejected_http":
        raise errors.ValidationError("Queued HTTP payload failed local NUL validation", status=422)


def _send_http(client, op: dict, run_ids: dict[str, str]) -> dict | None:
    """An http op: placed under its experiment when it is one's child write, else sent as queued
    (once more with its run's uuid when the server refused a queued petname)."""
    if not op.get("method") or not op.get("path"):
        raise errors.ValidationError(
            f"op {op.get('op_id')} is missing method/path", status=422
        )
    # A queued metrics or samples POST may be acked once durable in the server's queue (I15d).
    queued_kind = routes.classify(op["method"], op["path"]).op
    is_queued = queued_kind in (routes.WriteOp.METRICS, routes.WriteOp.SAMPLES, routes.WriteOp.SAMPLE_POINTS)
    ack = build_async_ack_kwargs(client) if is_queued and op["method"].upper() == "POST" else {}
    ack = build_samples_kwargs(client, op["method"], op["path"], _attempts(op), ack)
    body = gate_write_body(client, op["method"], op["path"], op.get("body"))
    _refuse_unkept_key(client, op, body)
    # Lazily: the transport package loads httpx and rich, and the machine service imports this module
    # through the journal (`test_rss_after_a_hundred_requests_is_under_budget`).
    from ..transport.transport import use_idempotency_key

    key = op.get("idempotency_key")
    # Every attempt of one keyed write carries its one key, the live send's (T9.1): a retry replays.
    with use_idempotency_key(key) if isinstance(key, str) else nullcontext():
        return _send_http_request(client, op, body, ack, run_ids)


def _send_http_request(client, op: dict, body: Any, ack: dict, run_ids: dict[str, str]) -> dict | None:
    """`_send_http`'s request, its run ref resolved once on a 422 and a command write's 403 named."""
    placed = _placed(client, op)
    if placed is not None:
        return placed["response"]
    try:
        return client.transport.request(op["method"], op["path"], json_body=body, **ack)
    except errors.ScopeError as exc:
        from ...settings.key_refusal import credential_refused

        if op.get("tag") not in (COMMAND_WRITE_TAG, HANDOFF_TAG) or credential_refused(403, str(exc)):
            raise  # not a queued command write, or the login itself refused: parked until the next login
        # A queued command write (`decision add`, a daemon's kept one): a 403 is about this write, never the
        # login, so it is a dead letter naming why, not a parked credential.
        refusal = get_access_refusal(exc, f"queued {op['method']} {op['path']}")
        if refusal.reason in SETTING_REFUSALS:
            op[SETTING_REFUSAL_KEY] = refusal.reason  # waits for an admin: never re-sent by itself
        raise refusal from None
    except errors.ValidationError as exc:
        if errors.get_idempotency_code(exc) is not None:
            from ..sender.resend_rule import is_key_kept
            from ..transport.transport import is_own_key

            # `classify`: a 422 "reused" names this op landing only for its own key, on a server that keys the
            # route (and so says 409 while a request under it still runs, E6).
            exc.is_own_key = (errors.get_idempotency_code(exc) == errors.IDEMPOTENCY_KEY_REUSED and is_own_key(op)
                              and is_key_kept(client, op["method"], op["path"]))
            raise  # the key's answer, never a petname to resolve
        resolved = _resolve_queued_run_ref(client, routes.run_ref_of(op["path"]), run_ids)
        if resolved is None:
            ends = _resolve_queued_edge_ends(client, op["method"], op["path"], body, run_ids)
            if ends is None:
                raise
            # As a petname below: this attempt only, the op file keeps the ends as queued.
            return client.transport.request(op["method"], op["path"], json_body=ends, **ack)
        # Rewritten for THIS attempt only; the op file keeps the queued ref. Persisting
        # it would rewrite history, and `run_ref` is the barrier-drain scoping key: a
        # queued petname must keep matching the barrier armed on the same petname.
        return client.transport.request(
            op["method"],
            op["path"].replace(resolved[0], resolved[1], 1),
            json_body=body,
            **ack,
        )


def _send_catalog_manifest(journal: Journal, client, op: dict) -> None:
    """PUT a queued catalog manifest's gzip bytes, then drop them."""
    digest = op.get("digest")
    body_path = journal.catalog_manifest_path(str(op.get("op_id") or ""))
    try:
        gz = body_path.read_bytes()
    except OSError:
        raise errors.ValidationError(
            f"the queued manifest {digest} is gone from {body_path}", status=422
        ) from None
    client.put_manifest(str(digest), gz)
    body_path.unlink(missing_ok=True)
    return None


def _send_upload(
    journal: Journal, client, op_path: Path, op: dict, run_ids: dict[str, str], *, direct: bool
) -> dict:
    """A byte upload: find its bytes, hash them if enqueue did not, and upload them fingerprinted
    (once more with its run's uuid when the server refused a queued petname)."""
    upload = op.get("upload") or {}
    if not upload.get("anchor") or not upload.get("name") or not upload.get("src_path"):
        raise errors.ValidationError(
            f"upload op {op.get('op_id')} is missing anchor/name/src_path", status=422
        )
    source = _find_upload_source(journal, op, upload)
    digest = upload.get("blob")
    size = upload.get("size_bytes")
    if digest is None:
        digest, size, source = _hash_deferred_upload(journal, op_path, op, upload, source)

    def _upload(anchor_id: str | None) -> dict:
        return client.upload_fingerprinted(
            upload["anchor"],
            anchor_id,
            upload["name"],
            str(source),
            digest=digest,
            size=size,
            content_type=upload.get("content_type"),
            kind=upload.get("kind"),
            meta=upload.get("meta"),
            # An older client's op may carry `notes`: dropped, not sent (files carry no
            # notes now); the op replays as usual.
            span_id=upload.get("span_id"),
            step_index=upload.get("step_index"),
            **({"direct": True} if direct and upload["anchor"] == "run" else {}),
        )

    try:
        return _upload(upload["anchor_id"])
    except errors.ValidationError:
        # `artifact add --from-manifest` rows anchored on a petname reported
        # `anchors_resolved: 0` and `failed: 0`, then dead-lettered here. Same
        # 422-then-resolve retry as the http ops, for the RUN anchor only: project and
        # experiment slugs resolve at enqueue; workspace/shared anchors have ids only.
        resolved = (
            _resolve_queued_run_ref(client, upload["anchor_id"], run_ids)
            if upload["anchor"] == "run"
            else None
        )
        if resolved is None:
            raise
        return _upload(resolved[1])


def _find_upload_source(journal: Journal, op: dict, upload: dict) -> Path:
    """The upload's bytes: its staged blob (recovering an interrupted rename) or its source file;
    ValidationError naming which is gone."""
    from ..journal.uploads import is_drain_fenced, need_staged_bytes

    staged = journal.blob_path(op)
    if staged is None and is_drain_fenced():
        raise errors.ValidationError(
            f"op {op['op_id']} names its source file, and a fenced caller's drain sends only staged bytes",
            status=422)
    source = staged or Path(upload["src_path"])
    if not source.exists() and upload.get("staged"):
        # Recover an interrupted incoming-><digest> rename from a previous drain (red team):
        # the file may exist only under the incoming staging name (or vice versa).
        incoming = journal.blobs_dir / f"incoming-{op['op_id']}"
        if incoming.exists():
            if upload.get("blob"):
                os.replace(incoming, source)
                fsync_directory(journal.blobs_dir)
            else:
                source = incoming
    if not source.exists():
        # Two different failures, two fixes: a missing STAGED blob is the outbox losing
        # bytes it owned (gc, wiped state dir); a missing SOURCE is a file the producer
        # deleted, moved or unmounted before delivery, which the outbox never copied.
        # Saying "staged bytes are gone" for both sent people hunting the blob store.
        if upload.get("staged"):
            raise errors.ValidationError(
                f"staged bytes for op {op['op_id']} are gone ({source})", status=422
            )
        reason = upload.get("unstaged_reason")
        raise errors.ValidationError(
            f"source file for op {op['op_id']} is gone ({source}) and it was "
            "never staged into the outbox, so there are no bytes to fall back "
            "on -- "
            + (reason if reason else "the op was enqueued with stage=False"),
            status=422,
        )
    return need_staged_bytes(source)


def _hash_deferred_upload(
    journal: Journal, op_path: Path, op: dict, upload: dict, source: Path
) -> tuple[str, int, Path]:
    """11A: the big-file path hashed nothing at enqueue. Hash now, persist the digest, then move a
    staged blob to its content address; returns (digest, size, where the bytes are)."""
    digest, size = fingerprint(str(source))
    upload["blob"], upload["size_bytes"] = digest, size
    # Persist the digest BEFORE the rename (red team: the reverse left a crash window
    # where the op pointed at a vanished staging name and gc reaped the blob).
    write_text_atomic(op_path, json.dumps(op, indent=2) + "\n", mode=0o600)
    if upload.get("staged"):
        hashed = journal.blobs_dir / digest
        if hashed.exists():
            source.unlink(missing_ok=True)  # dedup: identical bytes already staged
        else:
            os.replace(source, hashed)
            fsync_directory(journal.blobs_dir)
        source = hashed
    return digest, size, source
from probe.sdk.delivery.ops.classify import SETTING_REFUSALS, _resolve_queued_edge_ends, _resolve_queued_run_ref, get_access_refusal  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.ops.op_handlers.http import _placed  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk import routes  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.ops.ingest_queue import build_async_ack_kwargs  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.ops.ops import (  # noqa: E402 -- pieces need each other; the front door loads this one first
    CATALOG_MANIFEST,
    COMMAND_WRITE_TAG,
    DIAGNOSTIC_BUNDLE,
    FIRST_SENT_KEY,
    HANDOFF_TAG,
    KEY_EXPIRED_KEY,
    NOTE_CHANGE,
    SETTING_REFUSAL_KEY,
    _attempts,
    _queued_at,
    is_http_op,
    get_set_aside_text,
    is_key_past_life,
)
