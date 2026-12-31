"""the op record: schema, op kinds, namespaces, and what an op says about itself (run lane, attempts, day, pinned server)."""

from __future__ import annotations
import importlib
import json
import re
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

from ... import errors, routes
from ....foundation.idempotency import idempotency as idempotency_routes

if TYPE_CHECKING:
    from probe.sdk.delivery.journal.journal import Journal


SCHEMA = "probe.outbox/1"

#: Op kinds this release's drain delivers (plan 1.11), advertised in each worker's caps file; an
#: op of another kind (a newer SDK's) is held in its run's lane, never attempted or dead-lettered.
#: Why each kind is here, and where it is queued: DESIGN.md.
CATALOG_MANIFEST = "catalog_manifest"
#: A note append, edit or checked-out push queued while Probe was unreachable (`op_handlers/note_change.py`).
NOTE_CHANGE = "note_change"
#: On a `note_change` (or `sub_note_change`, `tag_change`) dead letter: why it was refused (`note_change.NoteRefusal`,
#: or a 403's code). Such a letter is never sent again by itself (`auto_retries.get_next_retry_at`): it could apply
#: long after the person saw it fail and did the change by hand. `probe outbox retry` sends it again.
NOTE_REFUSAL_KEY = "note_refusal"
#: An http op that carries its own `idempotency_key` (T9.1, E4): every attempt, the live send's included,
#: sends that one key. A kind of its own so a drain from before keys holds it in its run's order
#: instead of sending it unkeyed (`journal/contract.py`). Read both kinds through `is_http_op`.
KEYED_HTTP = "keyed_http"
#: A debug log `probe doctor --bundle --send` could not send: the zip in `blobs/`, sent by the drain
#: (`op_handlers/diagnostic_bundle.py`, outbox T9.23).
DIAGNOSTIC_BUNDLE = "diagnostic_bundle"
#: On its `bundle`: when an agent sent it unasked (epoch seconds), so it goes only while "Share product feedback" is
#: not off; None: a person sent it, or asked for it. Read through `get_agent_sent_at`.
BUNDLE_AGENT_SENT_KEY = "agent_sent_at"
#: On its `bundle`: an agent sent it, asked to or not, so once it lands the person is owed a line: `{"session": <chat>}`.
BUNDLE_OWED_LINE_KEY = "owed_line"
#: On a `diagnostic_bundle` op: the id of the bundle whose zip is stored, so a retry completes it, never a second.
BUNDLE_UPLOADED_KEY = "uploaded"
#: On a dead letter set aside past the server's key life (`errors.KeyExpired`): never retried by itself.
KEY_EXPIRED_KEY = "key_expired"
#: On a dead letter refused because its run token ended (401 `X-Probe-Run-Token: ended`, plan O D19b): never sent again
#: by itself, since it is pinned to that token (X5); its run's next token is minted by a person (`probe run token`).
RUN_TOKEN_ENDED_KEY = "run_token_ended"
#: On a queued write sent with a run token outside a run handle: its uploader slot's session (D19b), which whoever
#: drains it beats and ends. Older drainers ignore it.
UPLOADER_SESSION_KEY = "uploader_session"
#: An op's `tag` (never sent) for a write a CLI command queued (`decision add`, `queue_failed_write`):
#: its 403 is about this write, a dead letter naming why, never a parked login (`_send_http_request`).
COMMAND_WRITE_TAG = "command_write"
#: An op's `tag` for a write the daemon kept from a jailed command (`daemon/.../handoff`): a command write too.
HANDOFF_TAG = "daemon_handoff"
#: An op's `tag` for the log copy a process sends at exit with what printed after its run finished (B2). The run
#: already has its whole log, so nothing waits for this copy and nobody is told it is pending (`is_after_finish`).
AFTER_FINISH_TAG = "after_finish"
#: How long such a copy waits for a key it can go out with (`outbox/after_finish`, D-B2.2).
AFTER_FINISH_KEEP_SECONDS = 24 * 3600.0
#: In a big captured output's `multipart` state: the pointer row queued ahead of it, `{"op_id", "body"}`
#: (`is_sent_after_close`). The file replaces that row; an upload that fails says why on it.
POINTER_KEY = "pointer"
#: On a command write's dead letter from a CLI up to 0.1021.0: the 403 code of a team switch that has since gone
#: (`decisions_off`, `threads_off`). Those CLIs never sent it again by themselves; this one does, at its first look
#: whatever the letter's age (`auto_retries._get_first_refused_at`), and drops the mark as it goes (`forget_setting_refusal`).
SETTING_REFUSAL_KEY = "setting_refusal"
#: On a queued page write's dead letter (a summary, visuals or pane PUT): the code Probe's page rules refused its text
#: with (422). Never sent again by itself (`auto_retries.get_next_retry_at`): the same text is refused the same way.
#: `probe outbox retry` sends it again.
PAGE_REFUSAL_KEY = "page_refusal"
#: On a dead letter the server refused for its shape (FastAPI's 422 list, `errors.names_invalid_request`): the fields
#: it named. Never sent again by itself (`auto_retries.get_next_retry_at`, D8): the stored body is resent unchanged, so
#: no newer CLI can fix it. Not stamped while a ref lookup may still find its row (`classify.RefNotFound`), on a write
#: built at send time, or for fields only a newer server knows (`settle._is_shape_refused_for_good`).
SHAPE_REFUSAL_KEY = "shape_refusal"
#: On a dead letter `probe outbox rename` gave a new artifact name, until that rename's requeue: the name it was
#: refused under. A rename stopped between the two is finished by the next one, its fallback reference found by this
#: name (`outbox_rename`); `retry_failed` drops it as it requeues the letter.
RENAME_PENDING_KEY = "rename_pending"
#: On a dead letter set aside because the deferred run it needs was refused (`create_run.RunNeverCreated`): that
#: run's `local:` ref. Its create landing requeues every letter naming it (`retry_failed(waits_for_run=)`), any run's.
WAITS_FOR_RUN_KEY = "waits_for_run"
#: On a letter whose create a person discarded (`probe outbox discard`): set aside for good, never sent again by
#: itself (`auto_retries.get_next_retry_at`). `probe outbox retry` sends it again.
CREATE_DISCARDED_KEY = "create_discarded"
#: On a queued project or experiment create (T9.13): ``{"kind", "slug"}`` it makes. Its answer's id is kept beside
#: the queue (`local_runs.json`, under `op:<op id>`), and the writes queued after it naming the slug bind to it.
CREATES_KEY = "creates"
#: On a queued write that needs an earlier queued op first (T9.13, `ops/awaited.py`): ``{"op:<op id>": the slug
#: it names that op's created id by, or None for order alone (a dataset's manifest)}``.
AFTER_KEY = "after"
#: On an op: another ref of the run than the one it is filed under (the petname typed or read for it, or the id read
#: for a petname), which a later `probe run end` with Probe down finds its queued close by (`journal.set_typed_ref`,
#: #6959). Never sent.
TYPED_REF_KEY = "typed_ref"
#: On a queued write the server reads as of when it was made (a use of `dataset:x` or `@latest`, or a registration
#: whose `composition` names one; outbox T9.22): the refs of its `AFTER_KEY` that are registrations of that dataset
#: queued here before it (`awaited.stamp_read_after`). It waits while one is queued or dead-lettered with no answer
#: (an automatic retry sends it), so the version it makes counts; one that landed, was refused, set aside or
#: discarded releases it, never sets it aside (it then reads as of its own time).
READ_AFTER_KEY = "read_after"
#: The path of a dataset's registration (`POST`), which `READ_AFTER_KEY` waits for.
REGISTRATIONS_PATH = "/v1/catalog/datasets"
#: The lane of a run's uses that wait for a registration (`READ_AFTER_KEY`), plus the run's lane: never the run's
#: own, so its metrics and close never wait behind a dataset's bytes (review of #6884 R1-1). One per run, so those
#: uses keep their order.
READ_LANE_PREFIX = "dataset-use:"
#: On the letter of an op others may wait for (a queued create, a manifest; T9.13): the 4xx Probe refused it with.
#: Only such a refusal (or a discard) frees its slug and sets its waiters aside; a letter without it (out of retry
#: budget, its key not kept) still holds them (review of #6849 B2).
REFUSED_STATUS_KEY = "refused_status"
#: When an attempt of this op first may have reached the server (T9.1, D2; epoch seconds). Never
#: cleared by an automatic retry: the server's key life runs from that send. On a `note_change` op,
#: when its latest `note_sent` went (I2).
FIRST_SENT_KEY = "first_sent_at"
#: How long after that send the client still counts on the server replaying the key (I4): the server
#: keeps it `KEY_TTL_SECONDS` from its claim, while the stamp may trail the claim by a slow attempt and
#: the two clocks differ, so the client gives up an hour sooner.
KEY_TRUSTED_SECONDS = idempotency_routes.KEY_TTL_SECONDS - 3600
#: The create of a deferred `run child`/`run fork` (T9.8): it names its parent (`home_of_run`, a `local:` parent)
#: in fields no `create_run` reader before 0.803 knows, so an older drain holds it in order (plan 1.11) instead of
#: refusing it for want of a project.
CHILD_CREATE_KIND = "create_child_run"
#: The create of a run that waits on this machine for its chat's project (daemon-files-runs B4, D18): it names the
#: chat (`HOME_OF_SESSION_KEY`) whose project it is filed in once that is set, in a field no `create_run` reader
#: before it knows, so an older drain holds it in order (plan 1.11) instead of refusing it for want of a project.
WAITING_CREATE_KIND = "create_waiting_run"
#: On a `create_waiting_run`'s `create`: the chat (session id) whose project it waits for (`op_handlers/create_run.bind_session_home`).
HOME_OF_SESSION_KEY = "home_of_session"
#: On a `create_waiting_run`: the chat's project record (`waiting_creates.get_session_home_mark`) a drain last found set for
#: another Probe server or team; the rescue sweep starts no drain for it again until the chat's project changes.
HOME_TRIED_KEY = "home_tried"
#: Every kind that creates a `local:` run (`offline.CREATE_KINDS` reads it). A tuple: a malformed (list) kind tests
#: false against it, where a set would raise out of the drain (review of #2052).
RUN_CREATE_KINDS = ("create_run", CHILD_CREATE_KIND, WAITING_CREATE_KIND)
#: A `run|project|paper tag` queued while Probe did not answer: its adds and removes, applied to the tags Probe
#: holds when it is sent (`op_handlers/tag_change.py`, outbox T9.14).
TAG_CHANGE = "tag_change"
#: A hosted dataset's bytes queued while Probe did not answer (`op_handlers/catalog_host.py`, outbox T9.22): its
#: files copied into `blobs/`, sent through the hosting door ahead of the registration, behind its manifest. One op
#: (`HOST_KEY` naming every file) hosts them all, whatever their number.
CATALOG_HOST = "catalog_host"
#: On a `catalog_host` op: ``{name, manifest_hash, files: [{blob, size_bytes, relpath}], verifying?}``.
HOST_KEY = "host"
#: A `catalog_host` op's copies are `blobs/.host-<sha256>`: a dot name, which every blob gc from before this kind
#: skips (it keeps only what an op's `upload` names, one blob per op), so no op per blob need hold them; this
#: release's gc frees one once no op names it (`uploads.get_hosted_blobs`). Review of #6884 F6.
HOST_BLOB_PREFIX = ".host-"


def get_host_blob_name(digest: str) -> str:
    """A `catalog_host` op's copy of blob ``digest`` in `blobs/` (`HOST_BLOB_PREFIX`)."""
    return f"{HOST_BLOB_PREFIX}{digest}"


#: One dataset's lane (`lane` on every queued registration of it, and on a queued version's manifest and hosted
#: bytes): its bytes go one slice per pass, and the run's metrics and close must never wait behind them, as for a
#: multipart upload (review of #6884 R1-1). One per dataset name, so its versions land in the order they were made:
#: Probe numbers them as they arrive, and `@latest` is the highest number (R23-1). Its ops' `run_ref` stays the
#: run's, so a `local:` run's id is still bound once its create lands.
DATASET_LANE_PREFIX = "catalog-dataset:"


def get_dataset_lane(name: str) -> str:
    """The lane of dataset ``name``'s queued versions (`DATASET_LANE_PREFIX`)."""
    return f"{DATASET_LANE_PREFIX}{name}"


#: Kinds others wait on by order alone (`AFTER_KEY` value None): a dataset's manifest, then its hosted bytes.
ORDER_ONLY_KINDS = (CATALOG_MANIFEST, CATALOG_HOST)
#: A sub-note create or rename queued while Probe did not answer (`op_handlers/sub_note_change.py`, B17): the same
#: `note` field as a `note_change`, but a kind of its own, so a worker from before it holds the op in order
#: (`OP_KINDS`) instead of reading an unknown `change` as malformed and dead-lettering it (review of #6873 F4).
SUB_NOTE_CHANGE = "sub_note_change"
#: On a queued summary PUT (outbox T9.14): the checkout it was pushed from, ``{"kind", "id", "draft",
#: "queued_version"}``. When it lands, the checkout's base moves to the text sent (`notes_file.record_delivery`), so
#: the next push is not read as a conflict with itself; a later queued push of that checkout that 409s on it goes
#: out on top of it (`op_handlers/page_push.py`, review of #6873 F1).
PAGE_CHECKOUT_KEY = "page_checkout"
OP_KINDS = frozenset(
    {"http", "upload", "rejected_http", "create_run", "multipart_upload", CATALOG_MANIFEST, NOTE_CHANGE, KEYED_HTTP,
     DIAGNOSTIC_BUNDLE, CHILD_CREATE_KIND, TAG_CHANGE, SUB_NOTE_CHANGE, CATALOG_HOST, WAITING_CREATE_KIND}
)


@dataclass(frozen=True)
class SentWrite:
    """A write sent live under the op id and key it is queued with if it falls back (T9.1, D1):
    `Sender.land` mints both before the send, so the drain's retry replays on the server."""

    op_id: str
    key: str
    #: The send may have been stored (`is_possibly_landed`): the op counts it as its first attempt.
    is_possibly_landed: bool = False
    #: When it was sent (epoch seconds, taken just before): the op's `first_sent_at` when it may have landed (E18).
    sent_at: float | None = None
    #: Its failure, as an op's `last_error` keeps it.
    error: str | None = None


def is_http_op(op: Any) -> bool:
    """Whether ``op`` is one HTTP request, keyed or not (kind `http` or `keyed_http`)."""
    return isinstance(op, dict) and op.get("kind") in ("http", KEYED_HTTP)


#: Every name a run's own log is saved under (`capture/outputs`): ``probe/run.log``, ``probe/run.rank3.log``, ...
_RUN_LOG_NAME = re.compile(r"probe/run(\.[A-Za-z0-9_-]+)*\.log")


def is_after_finish(op: Any) -> bool:
    """Whether ``op`` is a finished run's exit-time log copy: tagged one (`AFTER_FINISH_TAG`), and a non-blocking upload
    named as a run's log, so no other write ever gets its laxer rules. One queued before the tag is an ordinary write."""
    if not isinstance(op, dict) or op.get("tag") != AFTER_FINISH_TAG:
        return False
    upload = op.get("upload")
    name = upload.get("name") if isinstance(upload, dict) else None
    return (op.get("kind") == "upload" and op.get("blocking") is False
            and isinstance(name, str) and _RUN_LOG_NAME.fullmatch(name) is not None)


def is_sent_after_close(op: Any) -> bool:
    """Whether ``op`` is a big output file that capture picked up by itself: its run closes without waiting for it, and
    shows its path and size until the bytes are stored. A file the user logged has no pointer, and is waited for."""
    if not isinstance(op, dict) or op.get("kind") != "multipart_upload":
        return False
    state = op.get("multipart")
    return isinstance(state, dict) and isinstance(state.get(POINTER_KEY), dict)


def is_unfinished_rename(op: dict) -> bool:
    """Whether a stopped `probe outbox rename` still owns this dead letter (`RENAME_PENDING_KEY`). Not once it may
    have reached Probe since (an older CLI requeued it): it is an ordinary letter again, auto-retried as one."""
    return isinstance(op.get(RENAME_PENDING_KEY), str) and FIRST_SENT_KEY not in op and KEY_EXPIRED_KEY not in op
DELIVERY_NAMESPACE = "delivery-v1"
#: Where a client that stamps its credential (#2035) queues, one directory per credential
#: fingerprint: `<outbox>/credential-v1/<fingerprint>/`. No earlier release looks here, so
#: none can send such a write with the wrong login or stop its pass on one (#2041 reviews).
#: Each credential has its own queue, lease and worker: a token nothing else holds never
#: waits behind another credential's busy worker.
CREDENTIAL_NAMESPACE = "credential-v1"
DELIVERY_SCHEMA = "probe.outbox.delivery/1"


_SAFE_COMPONENT = re.compile(r"[^A-Za-z0-9._-]+")


def _safe_component(value: str) -> str:
    return _SAFE_COMPONENT.sub("_", value)[:120] or "producer"


#: Old names of `probe.sdk.routes` functions, kept one release for importers of this module.
run_ref_for_path = routes.run_ref_of
is_ingest_path = routes.is_ingest
unplaced_experiment_path = routes.unplaced_experiment_path
UNPLACED_PROJECT = routes.UNPLACED_PROJECT


def _is_uuid(ref: str) -> bool:
    try:
        uuid.UUID(ref)
    except (AttributeError, TypeError, ValueError):
        return False
    return True


def _meta_of(op: dict) -> tuple[int, str | None, bool]:
    """What a status recount needs from one op: (size_bytes, enqueued_at, `is_after_finish`)."""
    return int((op.get("upload") or {}).get("size_bytes") or 0), op.get("enqueued_at"), is_after_finish(op)


def op_meta(ops: list[tuple[Path, dict]]) -> dict[str, tuple[int, str | None, bool]]:
    """name -> (size_bytes, enqueued_at) for ops already parsed, so a status
    recount under the append lock need not parse them again."""
    out: dict[str, tuple[int, str | None]] = {}
    for path, op in ops:
        try:
            out[path.name] = _meta_of(op)
        except AttributeError:  # not an object: let the recount skip it
            out[path.name] = (0, None)
    return out


_DAY = re.compile(r"\d{4}-\d{2}-\d{2}")


def op_day(op: Any) -> str | None:
    """The UTC day ``op`` was queued (`enqueued_at`, unlike its file's mtime a retry does
    not rewrite it), as YYYY-MM-DD, or None."""
    at = op.get("enqueued_at") if isinstance(op, dict) else None
    return at[:10] if isinstance(at, str) and _DAY.fullmatch(at[:10]) else None


def op_base_url(op: Any) -> str | None:
    """The server ``op`` is pinned to, or None (no pin, or not an op)."""
    context = op.get("context") if isinstance(op, dict) else None
    pinned = context.get("base_url") if isinstance(context, dict) else None
    return str(pinned).rstrip("/") if isinstance(pinned, str) and pinned else None


def _read_op_file(path: Path) -> Any:
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return None


def queued_ops(queue: "Journal") -> list[tuple[Path, dict]]:
    """``queue``'s pending ops, multipart uploads (``multipart/ops/``) included."""
    return queue.pending() + queue._read_dir(queue.dir / "multipart" / "ops")


_TERMINAL_RUN_STATUSES = frozenset({"completed", "failed", "crashed", "canceled", "untracked"})


def _is_run_close(op: dict) -> bool:
    """Whether ``op`` closes its run: a terminal status write (`Run.set_status`,
    `Run._queue_deferred_finish`, `probe run end --async`) or, on a `leases` run (2.8), a
    writer's lease release, from which the server closes the run (#2041 round 6: a release
    went out ahead of the run's writes queued under another credential; the run read
    completed without them)."""
    if not is_http_op(op):
        return False
    write = routes.classify(str(op.get("method") or ""), str(op.get("path") or "")).op
    if op.get("method") == "PATCH" and write is routes.WriteOp.RUN_PATCH:
        body = op.get("body")
        status = body.get("status") if isinstance(body, dict) else None
        # A hand-edited or corrupt status (a list) is not a close, never a crash of every pass.
        return isinstance(status, str) and status in _TERMINAL_RUN_STATUSES
    return op.get("method") == "POST" and write is routes.WriteOp.WRITER_RELEASE


#: The run's status a stale-writer 409 names (server: `app/runs/api/patch.py`, `deferred_close.save_status_close`).
STALE_RUN_STATUS_KEY = "run_status"


#: A close's fields its run already reflects once it ended with that status: the status and end (B4c's
#: `remove_close` drops them too), the epoch, and the tags the draining beacon read off the server to restore.
_REPEATED_CLOSE_FIELDS = frozenset({"status", "ended_at", "write_epoch", "tags", "summary", "summary_metrics"})
#: `probe_finish` keys beyond a close's own facts (`CLOSE_FACT_KEYS`) that count no loss.
_LOSSLESS_FINISH_KEYS = frozenset({"direct_sends"})
#: `probe_finish` loss counts (`close._count_close_accounting`): a zero or empty one counts no loss. Any other key, whatever
#: its value, is something new and keeps the report (review L1 of #7021: `all_delivered: False` is a loss).
_LOSS_COUNT_KEYS = frozenset({"dropped_writes", "dead_lettered", "set_aside", "losses"})


def is_repeated_close(op: dict, exc: BaseException) -> bool:
    """Whether ``op`` is a past attempt's run close the server already holds: refused as superseded, its 409 naming
    the run's status, and that status the one ``op`` sends (closing follow-ups T3). Not a lease release (no status),
    nor any 409 from a server that names no status, nor a close carrying more (`_is_bare_close`)."""
    if not _is_run_close(op) or not errors.names_stale_write_epoch(exc):
        return False
    detail = getattr(exc, "detail", None)
    run_status = detail.get(STALE_RUN_STATUS_KEY) if isinstance(detail, dict) else None
    body = op.get("body")
    return (
        isinstance(run_status, str)
        and isinstance(body, dict)
        and body.get("status") == run_status
        and _is_bare_close(body)
    )


def _is_bare_close(body: dict) -> bool:
    """Whether a close carries only its end: no person-chosen end, no summary metric, no loss count, no other field.
    Mirrors the server's repeat rule (`deferred_close.is_repeated_close`, which lands every other field)."""
    from probe.sdk.run.summary import CLOSE_FACT_KEYS, FINISH_KEY

    if body.get("ended_at_named") or not set(body) <= _REPEATED_CLOSE_FIELDS:
        return False
    lossless = CLOSE_FACT_KEYS | _LOSSLESS_FINISH_KEYS
    for field in ("summary_metrics", "summary"):
        summary = body.get(field) or {}
        finish = (summary.get(FINISH_KEY) or {}) if isinstance(summary, dict) else None
        if not isinstance(summary, dict) or set(summary) - {FINISH_KEY} or not isinstance(finish, dict):
            return False
        for key, value in finish.items():
            if key not in lossless and (key not in _LOSS_COUNT_KEYS or value):
                return False
    return True


def _write_epoch_of(op: dict) -> int | None:
    """The write epoch an op carries (its body's ``write_epoch``), or None."""
    body = op.get("body") if isinstance(op, dict) else None
    value = body.get("write_epoch") if isinstance(body, dict) else None
    try:
        return int(value) if value is not None else None
    except (TypeError, ValueError):
        return None


def is_past_attempt(op: dict, min_epoch: int | None) -> bool:
    """Whether ``op`` carries an older write epoch than ``min_epoch``: refused as superseded, so nothing waits for it."""
    epoch = _write_epoch_of(op)
    return min_epoch is not None and epoch is not None and epoch < min_epoch


#: Key a takeover barrier (`Client._hold_status_writes`) stamps on a status op it set
#: aside in `failed/`: `{pid, host, until, last_error, blocking}`.
TAKEOVER_HOLD_KEY = "takeover_hold"
#: How the `last_error` of a status op that barrier retired starts (the reopen succeeded and the
#: relaunch owns the verdict): never re-sent by itself (`auto_retries`).
RETIRED_BY_TAKEOVER = "retired by a takeover"


def _attempts(op: dict) -> int:
    """An op's attempt count; a non-number (hand-edited, corrupt) reads 0 instead of
    raising out of `drain()` for the whole machine (review of #2053)."""
    value = op.get("attempts")
    if isinstance(value, bool):
        return 0
    try:
        return max(0, int(value or 0))
    except (TypeError, ValueError, OverflowError):
        return 0


def _lane_of(op: Any) -> Any:
    """An op's lane: its ``run_ref`` when a string (or None). Anything else (list, dict)
    is unhashable or not a run and gets a lane of its own, not a TypeError out of
    `drain()` (review of #2053).

    An op naming its own string ``lane`` rides that: a multipart upload (plan item (g))
    moves gigabytes over many passes, must never stand before the run's metrics, and
    nothing of the run is ordered after it (its artifact row is its own)."""
    if isinstance(op, dict) and isinstance(op.get("lane"), str) and op["lane"]:
        return op["lane"]
    ref = op.get("run_ref") if isinstance(op, dict) else None
    return ref if ref is None or isinstance(ref, str) else "<invalid run_ref>"


def _is_multipart(op: Any) -> bool:
    return isinstance(op, dict) and op.get("kind") == "multipart_upload"


def _queued_at(op: dict) -> str:
    """When ``op``'s work happened: a daemon command's `event_at`, else when it
    was queued (ISO 8601; '' for neither)."""
    return str(op.get("event_at") or op.get("enqueued_at") or "")


def _queued_bucket(op: dict) -> int | None:
    """The 5-minute effort bucket of `_queued_at` (the server's), or None."""
    from datetime import datetime

    try:
        return int(datetime.fromisoformat(_queued_at(op)).timestamp() // 300)
    except (ValueError, OverflowError, OSError):
        return None


#: The client an op is delivered with, by name: the drain builds one per credential, the
#: dead-letter checks one to ask the server. Loaded on build so delivery never imports
#: the client above it.
DELIVERY_CLIENT = "probe.sdk.client.client:Client"


def delivery_client() -> Any:
    """The class `DELIVERY_CLIENT` names, looked up on every call (a patch on it is seen)."""
    module, _, name = DELIVERY_CLIENT.partition(":")
    return getattr(importlib.import_module(module), name)


def mark_possibly_sent(op: dict, at: float) -> bool:
    """Mark ``op`` as possibly sent at ``at`` (`FIRST_SENT_KEY`), as a send whose answer never came does, when it
    goes under a key and says no send yet: a keyed http op (its `idempotency_key`), or a note change (keyed when it
    goes, `<op id>-<n>`). A sub-note create also gets the key its first send uses (`<op id>-1`), so a send past the
    key's life asks whether it landed instead of starting a fresh key's life. Unkeyed routes are stored by their own
    identity (`REPLAY_SAFE`): left alone. For a copy of this write that another machine sent (`outbox.home_copy`,
    F3b): resent within the key's life the server replays it, after it the write is set aside, never applied twice.
    Whether it changed ``op``."""
    if FIRST_SENT_KEY in op:
        return False
    kind = op.get("kind")
    if not isinstance(op.get("idempotency_key"), str) and kind not in (NOTE_CHANGE, SUB_NOTE_CHANGE):
        return False
    op[FIRST_SENT_KEY] = at
    note = op.get("note") if isinstance(op.get("note"), dict) else {}
    if kind == SUB_NOTE_CHANGE and note.get("change") == "create" and not isinstance(op.get("note_sent"), dict):
        op["note_sent"] = {"n": 1, "key": f"{str(op.get('op_id') or '')[:80]}-1", "text": note.get("text")}
    return True


def keep_text_on_retry(op: dict, why: str | None) -> bool:
    """`probe outbox retry --keep-secrets`: the op now keeps its text for ``why``. False, and unchanged, for one that may
    have landed: its key stands for the request as first sent, reason included, and the server reads another reason under
    it as another request, which would drop this one as already landed."""
    if FIRST_SENT_KEY in op:
        return op.get("keep_secrets") == why
    op["keep_secrets"] = why
    return True


def forget_setting_refusal(op: dict) -> None:
    """Drop `SETTING_REFUSAL_KEY` as ``op`` goes back in line. Its first send's time goes too: Probe answers a write it
    already holds from the write's key, so the 403 says no earlier send landed, and the key's life starts at the next.
    A decision says when it was made: sent weeks later without it, Probe would date it the day it arrived."""
    refusal = op.pop(SETTING_REFUSAL_KEY, None)
    if not refusal:
        return
    op.pop(FIRST_SENT_KEY, None)
    if refusal == "decisions_off" and isinstance(op.get("body"), dict) and op.get("enqueued_at"):
        op["body"].setdefault("decided_at", op["enqueued_at"])


def is_key_past_life(op: dict) -> bool:
    """Whether this op's first possibly-landed send is older than the client trusts its key (I4):
    a resend could then run a second time, so the op is set aside instead."""
    first_sent = op.get(FIRST_SENT_KEY)
    if isinstance(first_sent, bool) or not isinstance(first_sent, (int, float)):
        return False
    return time.time() - float(first_sent) > KEY_TRUSTED_SECONDS


def get_set_aside_text(op_id: object, cause: str) -> str:
    """Why a write that may have landed is kept and not resent, with what to do FIRST, so no cut of the
    text (a notice's 200 characters, a dead letter's 300) drops it. A bare `probe outbox retry` skips
    such a write: only a retry naming its op id sends it."""
    return (f"may already be in Probe, so not resent ({cause}): check it is not there, then "
            f"`probe outbox retry {op_id}` sends it, or `probe outbox discard {op_id}`")


def get_agent_sent_at(op: dict) -> float | None:
    """When an agent sent this debug log unasked; None for a person's. One an older release queued never noted it: from
    an agent's chat it is 0, before any No, else a person's."""
    return (op.get("bundle") or {}).get(BUNDLE_AGENT_SENT_KEY, 0 if op.get("agent_session") else None)


def get_owed_line(op: dict) -> dict | None:
    """Whose chat tells the person this debug log landed (`BUNDLE_OWED_LINE_KEY`); None when nobody has to. One an older
    release queued never noted it: the chat that queued it."""
    bundle = op.get("bundle") or {}
    if BUNDLE_AGENT_SENT_KEY in bundle or not op.get("agent_session"):
        return bundle.get(BUNDLE_OWED_LINE_KEY)
    return {"session": str(op["agent_session"]).partition(":")[2]}
