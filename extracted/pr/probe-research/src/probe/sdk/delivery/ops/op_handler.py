"""OpHandler and the registry of what the drain calls above it by name; delivers one op under its writer's
attribution scope."""

from __future__ import annotations
import functools
import importlib
import json
import os
import re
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
from ...answer_records import to_answer
from ...answer_records.patch_outcomes import record_answer
from ...artifact.kept_coordinates import note_kept_coordinates
from .ignored_points import record_ignored
from .ops import AFTER_KEY, CREATES_KEY, RUN_CREATE_KINDS

if TYPE_CHECKING:
    from probe.sdk.delivery.journal.journal import Journal


class OpHandler(Protocol):
    """Delivers one queued op of its kind (create_run, multipart_upload); raises the transport or
    client error when it fails."""

    def __call__(self, journal: Journal, client: Any, *args: Any) -> dict | None: ...


#: What the drain calls whose code lives above it, "module:function": six op kinds'
#: handlers (an offline run's create, a multipart upload's slice, a queued note or tag change, a debug log, a hosted
#: dataset's bytes), a run
#: record's old way (a server without its route), the offline create's two hooks (bind local ids -> None; hold
#: lineage until the run exists -> bool), a queued summary push's two (its checkout follows its landing; it goes on
#: top of its own earlier push -> bool), the samples batch's send-time gate (client, body -> body;
#: `gate_samples_body`) and the stall report's
#: (client, method, path, body -> body; `gate_write_body`).
#: Looked up per call so the drain never imports them.
OP_HANDLERS = {
    "create_run": "probe.sdk.delivery.ops.op_handlers.create_run:deliver_create",
    "execution_record": "probe.sdk.run.files.record_route:deliver_record_old_way",
    "diagnostic_bundle": "probe.sdk.delivery.ops.op_handlers.diagnostic_bundle:deliver_bundle",
    "catalog_host": "probe.sdk.delivery.ops.op_handlers.catalog_host:deliver_host",
    "local_run_refs": "probe.sdk.delivery.ops.op_handlers.create_run:bind_local_refs",
    "awaited_refs": "probe.sdk.delivery.ops.awaited:bind_awaited",
    "awaited_landed": "probe.sdk.delivery.ops.awaited:record_landing",
    "lineage_gate": "probe.sdk.delivery.offline.lineage:lineage_gate",
    "multipart_upload": "probe.sdk.delivery.ops.op_handlers.multipart_upload:execute_op",
    "note_change": "probe.sdk.delivery.ops.op_handlers.note_change:deliver_note_change",
    "page_landed": "probe.sdk.delivery.ops.op_handlers.page_push:record_page_landing",
    "page_rebase": "probe.sdk.delivery.ops.op_handlers.page_push:move_onto_own_push",
    "tag_change": "probe.sdk.delivery.ops.op_handlers.tag_change:deliver_tag_change",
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
    other op, an older SDK's included, with no origin. Its own keep reason goes with it (`sdk/keep_secrets`), or
    none: never the drainer's. It goes out as the surface it was typed on (`probe` offline stays `cli`)."""
    from ...keep_secrets import use_keep_reason
    from ..transport.headers import (
        attribution_scope,
        event_at_scope,
        queued_origin_scope,
        queued_session_scope,
        use_queued_surface,
    )

    with ExitStack() as scope:
        scope.enter_context(attribution_scope(op.get("attribution", "ambient")))
        scope.enter_context(queued_origin_scope(op.get("write_origin")))
        scope.enter_context(use_queued_surface(op.get("surface")))
        scope.enter_context(use_keep_reason(op.get("keep_secrets")))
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
    if not has_plain_names(op):
        # Its op id or blob would be joined to `blobs/` or `catalog/` and read, moved or deleted outside the queue (a
        # corrupted journal, a pod's spill, review of #6879 N1): set aside, never sent.
        raise errors.ValidationError(f"op {str(op.get('op_id'))[:80]!r} names a file outside its queue", status=422)
    # Upgrade saved addresses before resolving offline references. Conflict handling
    # below the sender must see the same address that was sent.
    if is_http_op(op):
        _upgrade_saved_relation_path(op)
    _refuse_unsafe_body(op)
    _refuse_expired_key(op)
    run_ids = {} if run_ids is None else run_ids
    if op.get("kind") in RUN_CREATE_KINDS:
        # A `local:` run's create: an offline run's (plan 2.12, `probe sync`), or a run opened while Probe was
        # unreachable (T9.8, the outbox itself). An older worker (0.192.0+) delivers a plain one too, with its own
        # `deliver_create`: the creation key keeps it single (E20). A deferred child's names its parent in fields
        # an older `deliver_create` does not read, so it has its own kind, which an older worker holds; so does a run
        # waiting for its chat's project (`create_waiting_run`, daemon-files-runs D18).
        return op_handler("create_run")(journal, client, op, op_path)
    if str(op.get("run_ref") or "").startswith("local:"):
        # ...and every later op of that run: `local:<key>` becomes the create's id (asked of the server once
        # when another node's queue made it, E8). Raises OfflineRunNotCreated while it has none.
        op_handler("local_run_refs")(journal, op, client)
        if op_handler("lineage_gate")(journal, client, op):
            # A read/write list this server does not take (`run_inputs`/`run_outputs`):
            # dropped as delivered, never sent to 404.
            return {"dropped": "lineage feature not declared"}
    if op.get(AFTER_KEY):
        # A write queued behind a queued create or manifest (T9.13): its slugs name what that create made. Raises
        # OfflineRunNotCreated while it waits, RunNeverCreated when that op was refused or discarded.
        op_handler("awaited_refs")(journal, op, client)
    if is_http_op(op):
        try:
            response = _send_http(client, op, run_ids)
        except errors.ConflictError as exc:
            # A queued summary push that 409s only because this checkout's earlier queued push landed: sent on
            # top of it (`page_push.py`, review of #6873 F1). Anything else stays the 409.
            if not (op.get(PAGE_CHECKOUT_KEY) and op_handler("page_rebase")(client, op, op_path, exc)):
                raise
            response = _send_http(client, op, run_ids)
        if op.get(PAGE_CHECKOUT_KEY):
            op_handler("page_landed")(client, op, response)  # its checkout's base moves to the text sent
        # What a metrics answer ignored, a file write's kept, or a run did not take of a PATCH, for the training process to
        # warn about (`ignored_points.py`, `kept_coordinates.py`, `patch_outcomes.py`). The answer is parsed once.
        answer = to_answer(response)
        record_ignored(journal.dir, op["method"], op["path"], answer)
        if routes.is_artifact_write(op["method"], op["path"]):
            note_kept_coordinates(journal.dir, op.get("body"), answer, path=op["path"])
        record_answer(client, journal.dir, op, answer)
        if op.get(CREATES_KEY):
            op_handler("awaited_landed")(journal, client, op, response)  # before the op leaves ops/
        return response
    if op.get("kind") in (NOTE_CHANGE, SUB_NOTE_CHANGE):
        # A note write queued while Probe was unreachable: re-read, re-apply, never overwrite (a sub-note's
        # create or rename too, `sub_note_change.py`).
        return op_handler(NOTE_CHANGE)(journal, client, op, op_path)
    if op.get("kind") == TAG_CHANGE:
        # A tag change queued while Probe did not answer (T9.14): read the tags, apply it, write the list.
        return op_handler(TAG_CHANGE)(journal, client, op, op_path)
    if op.get("kind") == "multipart_upload":
        # Plan (g): an artifact over 64 MiB, one slice per visit (see
        # `sdk/artifact/storage_handlers/multipart/multipart.py`); raises OpInProgress until done.
        return op_handler("multipart_upload")(journal, client, op_path, op)
    if op.get("kind") == DIAGNOSTIC_BUNDLE:
        # A debug log `probe doctor --bundle --send` could not send (T9.23): slot, zip, complete.
        return op_handler(DIAGNOSTIC_BUNDLE)(journal, client, op_path, op)
    if op.get("kind") == CATALOG_HOST:
        # A hosted dataset's bytes from `blobs/`, behind its manifest and ahead of its registration (T9.22).
        op_handler(CATALOG_HOST)(journal, client, op_path, op)
        op_handler("awaited_landed")(journal, client, op, None)
        return None
    if op.get("kind") == CATALOG_MANIFEST:
        # A folder dataset's manifest, ahead of its registration (Q9), which a refusal of it set aside (T9.13).
        _send_catalog_manifest(journal, client, op)
        op_handler("awaited_landed")(journal, client, op, None)
        return None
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


def _upgrade_saved_relation_path(op: dict) -> None:
    from probe.generated.api_paths import RELATION, RELATIONS

    path = op.get("path")
    if path == "/v1/edges" and op.get("method") == "POST":
        op["path"] = RELATIONS
    elif isinstance(path, str) and op.get("method") == "DELETE" and path.startswith("/v1/edges/"):
        relation_id = path.removeprefix("/v1/edges/")
        if relation_id and "/" not in relation_id:
            op["path"] = RELATION.format(relation_id=relation_id)


def _upgrade_queued_event_links(op: dict) -> dict:
    """Translate journal records saved before the update. Only the current wire format leaves this SDK."""
    if op["method"] != "POST" or not isinstance(op.get("body"), dict):
        return op
    route = re.fullmatch(r"(/v1/runs/[^/]+/)(spans|metrics|artifacts|samples/batch|traces)", op["path"])
    if not route:
        return op
    prefix, kind = route.groups()
    body = op["body"]
    if kind in ("spans", "traces") and isinstance(body.get("spans"), list):
        body = dict(body)
        records = body.pop("spans")
        if kind == "spans":
            # Vendor trace imports keep their original payloads. Do not rewrite user attributes.
            records = [_rename_saved_fields(row, {"span_type": "event_type", "parent_span_id": "parent_event_id"})
                       for row in records]
        elif body.get("source") == "generic":
            names = {"span_type": "event_type", "span_id": "timeline_event_id", "parent_span_id": "parent_event_id"}
            records = [_rename_saved_fields(row, names) for row in records]
        body["timeline_events"] = records
        path = prefix + ("timeline/events" if kind == "spans" else "timeline/import")
        return {**op, "body": body, "path": path}
    if kind == "artifacts" and "span_id" in body:
        return {**op, "body": _rename_saved_fields(body, {"span_id": "timeline_event_id"})}
    if kind in ("metrics", "samples/batch"):
        field = "points" if kind == "metrics" else "samples"
        upgraded = upgrade_queued_links(body, field)
        if upgraded is not body:
            return {**op, "body": upgraded}
    return op


def upgrade_queued_links(body: dict, field: str) -> dict:
    """Restore event links from saved metric or sample batches, including merged retries."""
    items = body.get(field)
    if isinstance(items, list) and any(isinstance(row, dict) and (
        "span_id" in row or "trace_span_id" in row or isinstance(row.get("environment"), dict)
        and "span_id" in row["environment"]) for row in items):
        return {**body, field: [_upgrade_queued_row(row) for row in items]}
    return body


def _rename_saved_fields(row: Any, keys: dict[str, str]) -> Any:
    if not isinstance(row, dict):
        return row
    return {keys.get(key, key): value for key, value in row.items()}


def _upgrade_queued_row(row: Any) -> Any:
    if not isinstance(row, dict):
        return row
    fields = _rename_saved_fields(row, {"span_id": "timeline_event_id", "trace_span_id": "timeline_event_id"})
    if isinstance(row.get("environment"), dict):
        fields["environment"] = _rename_saved_fields(row["environment"], {"span_id": "timeline_event_id"})
    return fields


def _send_http(client, op: dict, run_ids: dict[str, str]) -> dict | None:
    """An http op: placed under its experiment when it is one's child write, else sent as queued
    (once more with its run's uuid when the server refused a queued petname)."""
    if not op.get("method") or not op.get("path"):
        raise errors.ValidationError(
            f"op {op.get('op_id')} is missing method/path", status=422
        )
    op = _upgrade_queued_event_links(op)
    # A queued metrics or samples POST may be acked once durable in the server's queue (I15d).
    queued_kind = routes.classify(op["method"], op["path"]).op
    is_queued = queued_kind in (routes.WriteOp.METRICS, routes.WriteOp.SAMPLES, routes.WriteOp.SAMPLE_POINTS)
    ack = build_async_ack_kwargs(client) if is_queued and op["method"].upper() == "POST" else {}
    # The body's gate first: it may learn the server's features, which the resend header reads.
    body = gate_write_body(client, op["method"], op["path"], op.get("body"))
    ack = build_samples_kwargs(client, op["method"], op["path"], _attempts(op), ack)
    _refuse_unkept_key(client, op, body)
    # Lazily: the transport package loads httpx and rich, and the machine service imports this module
    # through the journal (`test_rss_after_a_hundred_requests_is_under_budget`).
    from ..transport.transport import use_idempotency_key

    key = op.get("idempotency_key")
    # Every attempt of one keyed write carries its one key, the live send's (T9.1): a retry replays.
    with use_idempotency_key(key) if isinstance(key, str) else nullcontext():
        try:
            return _send_http_request(client, op, body, ack, run_ids)
        except errors.ConflictError as exc:
            if exc.existing_id and isinstance(key, str):
                _mark_keyed_conflict(client, op, exc)
            raise
        except errors.NotFoundError as exc:
            if queued_kind is not routes.WriteOp.EXECUTION_RECORD or not errors.is_route_absent(exc):
                raise
    # A run's record queued for a server without its route (T9.11, review of #6875 B1): the old two writes.
    return op_handler("execution_record")(client, op["path"], body)


def _mark_keyed_conflict(client, op: dict, exc: errors.ConflictError) -> None:
    """A 409 naming `existing_id` on a keyed op, on a server that keys the route, names ANOTHER row (T9.13, review
    of #6849 finding 2): had this op's earlier send landed, the server would replay its stored answer under the
    key, never run the route again. `classify` then reads it as a refusal, never as this op already there. What
    this client already read of the server's features decides first, with no request; a client that cannot ask
    (no `supports_feature`) keeps the old rule (`existing_id` on a retry is this op's own delivery)."""
    from ..sender.resend_rule import is_list_version_known

    route = idempotency_routes.find_keyed_route(op["method"], op["path"])
    if route is None:
        return
    is_known = is_list_version_known(client, route.since)
    if is_known is None:
        supports = getattr(client, "supports_feature", None)
        is_known = bool(supports(idempotency_routes.get_feature_name(route.since))) if callable(supports) else False
    exc.is_another_row = is_known


def _send_http_request(client, op: dict, body: Any, ack: dict, run_ids: dict[str, str]) -> dict | None:
    """`_send_http`'s request, placed (`_placed`) or with its run ref resolved once on a 422. Around every send: a
    command write's 403 named, and a page write refused for its text stamped (`_stamp_page_refusal`)."""
    op.pop(PAGE_REFUSAL_KEY, None)  # a stale stamp never outlives this send: only its own answer may set one
    try:
        placed = _placed(client, op)
        if placed is not None:
            return placed["response"]
        return _send_resolving_refs(client, op, body, ack, run_ids)
    except errors.ScopeError as exc:
        from ...settings.key_refusal import credential_refused

        if op.get("tag") not in (COMMAND_WRITE_TAG, HANDOFF_TAG) or credential_refused(403, str(exc)):
            raise  # not a queued command write, or the login itself refused: parked until the next login
        # A queued command write (`decision add`, a daemon's kept one): a 403 is about this write, never the
        # login, so it is a dead letter naming why, not a parked credential.
        raise get_access_refusal(exc, f"queued {op['method']} {op['path']}") from None
    except errors.ValidationError as exc:
        _stamp_page_refusal(op, exc)
        raise


def _send_resolving_refs(client, op: dict, body: Any, ack: dict, run_ids: dict[str, str]) -> dict | None:
    """The request; on a 422, sent once more with its run ref, relation ends or scope slugs named by id."""
    try:
        return client.transport.request(op["method"], op["path"], json_body=body, **ack)
    except errors.ValidationError as exc:
        if errors.get_idempotency_code(exc) is not None:
            from ..sender.resend_rule import is_key_kept
            from ..transport.transport import is_own_key

            # `classify`: a 422 "reused" names this op landing only for its own key, on a server that keys the
            # route (and so says 409 while a request under it still runs, E6).
            exc.is_own_key = (errors.get_idempotency_code(exc) == errors.IDEMPOTENCY_KEY_REUSED and is_own_key(op)
                              and is_key_kept(client, op["method"], op["path"]))
            raise  # the key's answer, never a petname to resolve
        try:
            resolved = _resolve_queued_run_ref(client, routes.run_ref_of(op["path"]), run_ids)
            ends = None if resolved is not None else _resolve_queued_relation_ends(
                client, op["method"], op["path"], body, run_ids)
            scoped = None if resolved is not None or ends is not None else _resolve_queued_scope_refs(
                client, op["path"], body, run_ids)
        except RefNotFound:
            # Its run, relation end or slug has no row yet: the 422 may pass once it lands, never a shape refusal (D8).
            exc.awaits_ref = True
            raise exc from None
        if ends is not None:
            # As a petname below: this attempt only, the op file keeps the ends as queued.
            return client.transport.request(op["method"], op["path"], json_body=ends, **ack)
        if scoped is not None:
            return client.transport.request(op["method"], scoped[0], json_body=scoped[1], **ack)
        if resolved is None:
            raise
        # Rewritten for THIS attempt only; the op file keeps the queued ref. Persisting
        # it would rewrite history, and `run_ref` is the barrier-drain scoping key: a
        # queued petname must keep matching the barrier armed on the same petname.
        return client.transport.request(
            op["method"],
            op["path"].replace(resolved[0], resolved[1], 1),
            json_body=body,
            **ack,
        )


_SUMMARY_PATH = re.compile(r"^/v1/projects/[^/]+(?:/experiments/[^/]+)?/summary$")
_PANE_PATH = re.compile(r"^/v1/projects/[^/]+/panes/[^/]+$")
_VISUALS_PATH = re.compile(r"^/v1/projects/[^/]+(?:/experiments/[^/]+)?/visuals$")


@functools.cache
def _get_page_rule_codes() -> tuple[tuple[re.Pattern, frozenset[str]], ...]:
    """Per page write route (PUT), the 422 codes that refuse its text alone, so the same text is refused again. Not
    the ones that read Probe's data (`_get_page_data_codes`), nor a pane that failed in the browser (its draw reads
    data). Lazy: the generated enums stay off the service's start path."""
    from ....generated.enums import PaneErrorCode, SummaryRefusalCode as Summary, VisualsRefusalCode

    # `series_refused` and `no_chart`: a page written wrong (T21); data still on its way is `series_not_known_yet`.
    summary = (Summary.kept_block_missing, Summary.kept_block_reordered, Summary.too_long, Summary.credential_shape,
               Summary.empty, Summary.page_refused, Summary.script_refused, Summary.series_refused, Summary.no_chart)
    pane = (PaneErrorCode.pane_refused,)
    return ((_SUMMARY_PATH, frozenset(code.value for code in summary)),
            (_PANE_PATH, frozenset(code.value for code in pane)),
            (_VISUALS_PATH, frozenset({VisualsRefusalCode.visuals_refused.value})))


@functools.cache
def _get_page_data_codes() -> tuple[tuple[re.Pattern, frozenset[str]], ...]:
    """Per page write route (PUT), the 422 codes that read Probe's data, so they can pass once queued runs or metrics
    land: a summary's `series_not_known_yet` (T21), a visuals list's `visuals_not_known_yet` (#10)."""
    from ....generated.enums import SummaryRefusalCode as Summary, VisualsRefusalCode

    return ((_SUMMARY_PATH, frozenset({Summary.series_not_known_yet.value})),
            (_VISUALS_PATH, frozenset({VisualsRefusalCode.visuals_not_known_yet.value})))


def get_page_data_refusal(op: dict, exc: BaseException) -> str | None:
    """The code when ``exc`` is Probe refusing a queued page write for data not landed yet (it may pass later, T19),
    else None. Its loss counts only once its automatic retries give up (`auto_retries.COUNT_AT_GIVE_UP_KEY`)."""
    return _get_page_code(op, exc, _get_page_data_codes())


def _get_page_code(op: dict, exc: BaseException, routes: tuple[tuple[re.Pattern, frozenset[str]], ...]) -> str | None:
    """The 422 `code` of ``exc`` on ``op``'s page PUT when ``routes`` lists it for that route, else None."""
    if not isinstance(exc, errors.ValidationError) or errors.get_idempotency_code(exc) is not None:
        return None
    if str(op.get("method")).upper() != "PUT":
        return None
    detail = exc.detail if isinstance(exc.detail, dict) else {}
    code = detail.get("code")
    path = str(op.get("path") or "").split("?", 1)[0]
    if not isinstance(code, str) or not any(pattern.match(path) and code in codes for pattern, codes in routes):
        return None  # a non-string code (a list) would raise in the set lookup, inside the dead letter
    return code


def get_page_text_refusal(op: dict, exc: BaseException) -> str | None:
    """The page rule's code when ``exc`` is Probe refusing a queued page write for its text alone (sent again, the
    same text is refused again), else None. Judged on this answer: the stamp and the dead letter both read it."""
    code = _get_page_code(op, exc, _get_page_rule_codes())
    if code is None:
        return None
    from ....generated.enums import PaneErrorCode, PaneRule

    detail = exc.detail if isinstance(exc.detail, dict) else {}
    violations = detail.get("violations") if isinstance(detail.get("violations"), list) else []
    if any(isinstance(item, dict) and item.get("rule") == PaneRule.failed_in_browser.value for item in violations):
        return None
    # The one code a pane's text rules and its in-browser draw share: only its `violations` tell them apart.
    if code == PaneErrorCode.pane_refused.value and not violations:
        return None  # no violations to prove it was the text, not the draw: never assume (fail closed)
    return str(code)


def _stamp_page_refusal(op: dict, exc: errors.ValidationError) -> None:
    """A queued command's page write the page rules refused for its text (an older CLI's op too) waits for the person
    (`PAGE_REFUSAL_KEY`): sent again by itself, the same text would be refused the same way. Only this answer sets
    it (`_send_http_request` drops an older CLI's, which its `probe outbox retry` keeps): a stale one would park a
    refusal that can pass."""
    code = get_page_text_refusal(op, exc) if op.get("tag") in (COMMAND_WRITE_TAG, HANDOFF_TAG) else None
    if code is not None:
        op[PAGE_REFUSAL_KEY] = code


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
            timeline_event_id=upload.get("timeline_event_id", upload.get("span_id")),
            step_index=upload.get("step_index"),
            coords=upload.get("coords") or None,
            labels=upload.get("labels") or None,
            **({"direct": True} if direct and upload["anchor"] == "run" else {}),
        )

    try:
        return _upload(upload["anchor_id"])
    except errors.ValidationError as exc:
        # `artifact add --from-manifest` rows anchored on a petname reported
        # `anchors_resolved: 0` and `failed: 0`, then dead-lettered here. Same
        # 422-then-resolve retry as the http ops, for the RUN anchor only: project and
        # experiment slugs resolve at enqueue; workspace/shared anchors have ids only.
        try:
            resolved = (
                _resolve_queued_run_ref(client, upload["anchor_id"], run_ids)
                if upload["anchor"] == "run"
                else None
            )
        except RefNotFound:
            exc.awaits_ref = True  # its run has no row yet: as `_send_resolving_refs`
            raise exc from None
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
from probe.sdk.delivery.ops.classify import RefNotFound, _resolve_queued_relation_ends, _resolve_queued_run_ref, _resolve_queued_scope_refs, get_access_refusal  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.ops.op_handlers.http import _placed  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.contract import has_plain_names  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk import routes  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.ops.ingest_queue import build_async_ack_kwargs  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.ops.ops import (  # noqa: E402 -- pieces need each other; the front door loads this one first
    CATALOG_HOST,
    CATALOG_MANIFEST,
    COMMAND_WRITE_TAG,
    DIAGNOSTIC_BUNDLE,
    FIRST_SENT_KEY,
    HANDOFF_TAG,
    KEY_EXPIRED_KEY,
    NOTE_CHANGE,
    PAGE_CHECKOUT_KEY,
    PAGE_REFUSAL_KEY,
    SUB_NOTE_CHANGE,
    TAG_CHANGE,
    _attempts,
    _queued_at,
    is_http_op,
    get_set_aside_text,
    is_key_past_life,
)
