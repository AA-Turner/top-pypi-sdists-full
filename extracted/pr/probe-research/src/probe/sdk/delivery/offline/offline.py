"""``PROBE_MODE=offline`` and ``probe sync`` (plan 2.12): an offline run queues its create and every
write as ``local:<key>`` with no network; `probe sync` delivers them later (DESIGN.md)."""

from __future__ import annotations

import contextlib
import hashlib
import json
import os
import time
import uuid
from pathlib import Path
from collections.abc import Iterator
from typing import Any, Callable

from ... import errors
from ....foundation.safe_warn import safe_warn as _diagnostics
from ...client.client import Client
from ...client.resources.runs.home import (
    RunHome,
    ask_filer_for_home,
    build_missing_home_error,
    get_filer_session,
    mark_home_source,
    print_notice,
    resolve_run_home,
)
from ...settings.settings import Settings
from ..ops.ops import HOME_OF_SESSION_KEY, RUN_CREATE_KINDS, WAITING_CREATE_KIND
from ...settings.settings import resolve as resolve_settings
from ....foundation.durable.durable import file_lock, now_iso, write_text_atomic
from ..journal.journal import Journal
from ....foundation.outbox_root import get_shared_outbox_root
from ...run.run import Run, guard_run
from ...run.metrics.values import _now
from ...run.summary import _one_summary, _summary_wire
from ...run.closing.closing import _FINISHING, FinishClaim
from ...run.handle import _UNSET
from ...values import unstorable
from ...values.values import to_metadata
from probe.sdk.routes import WriteOp, path_for
MANIFEST_NAME = "offline.json"
MANIFEST_SCHEMA = "probe.offline/1"
MANIFEST_LOCK_NAME = ".offline.lock"
LOCAL_PREFIX = "local:"
#: The journal op kind that opens a `local:` run: an offline run's (`probe sync` drains it) or a deferred one's
#: (T9.8, the outbox's drain; an older worker that knows the kind delivers it too, single by its creation key).
CREATE_KIND = "create_run"
#: Every kind that opens a `local:` run: `CREATE_KIND`, a deferred child's and a run waiting for its chat's project,
#: which older drains hold (`ops.py`).
CREATE_KINDS = RUN_CREATE_KINDS
#: The manifest field noting the last close queued for the run: status, summary and the handle
#: (`session_id`) that queued it (`OfflineRun._close_by_another`).
CLOSE_NOTE_FIELD = "close"
FALLBACK_ENV = "PROBE_INIT_FALLBACK"
#: `metadata.offline_owner` when the recording machine had no cached identity.
UNKNOWN_OWNER = "unknown"
#: What an offline run cannot do yet (see DESIGN.md). "outputs" is output capture's file
#: uploads; the run's reads and writes ARE recorded.
SKIPPED_CAPTURE = ("code_snapshot", "outputs", "hardware")

#: `probe.init()` keywords an offline run records for its create.
_CREATE_FIELDS = (
    "name",
    "slug",
    "description",
    "notes",
    "source",
    "external_id",
    "parent_run_id",
    "parent_relation",
    "parent_provenance",
    "group_id",
    "config",
    "tags",
    "metadata",
    "labeled_point_budget",
    "authored_by",
    "started_at",
    "run_type",
    "total_steps",
    "hidden",
    "email_alerts",
    "stage",
)
#: Keywords that choose WHERE the run lives, resolved at sync.
_HOME_FIELDS = ("project", "experiment", "question", "experiment_name", "workspace")
#: Keywords whose feature an offline run skips (warned once, never an error).
#: `capture_reads`, `capture_outputs` and `ignore` shape its read and write
#: recording; `probe.init` takes them before this sees `kw`.
_SKIPPED_FIELDS = ("hw", "snapshot", "outputs", "heartbeat", "awaiting_attach", "launcher", "on_slug_taken")


def offline_root(base: str | os.PathLike | None = None) -> Path:
    """Where this machine's offline runs queue: ``<outbox>/offline``. At the outbox ROOT,
    never under a torchrun/SLURM rank's ``rank-N/`` (`journal.default_root`): `probe sync`
    usually runs where no RANK is set and each run has its own directory."""
    return (Path(base).expanduser() if base is not None else get_shared_outbox_root()) / OFFLINE_DIRNAME


def local_ref(key: str) -> str:
    return f"{LOCAL_PREFIX}{key}"


@contextlib.contextmanager
def refuse_unwritable_queue(directory: str | os.PathLike) -> Iterator[None]:
    """A run's first write to its own queue that the disk refuses: nowhere to save it (`errors.ProbeCannotRecord`, on
    `CRITICAL`). Only here: any other OSError (a print's broken pipe) is no full disk."""
    try:
        yield
    except OSError as exc:
        raise errors.ProbeCannotRecord(
            f"the offline queue at {directory} could not be written ({exc}): nowhere to keep it. Free disk space, or "
            "point PROBE_OUTBOX_DIR at a writable folder."
        ) from exc


@guard_run
class OfflineRun(Run):
    """A run recorded with no network. Writes journal; ``finish`` queues the
    close behind them and never waits for a server."""

    offline = True

    @property
    def offline_dir(self) -> Path:
        return self._client.journal.dir

    def snapshot(self, *_a: Any, **_kw: Any) -> None:
        return None  # needs the server (execution records); skipped offline

    def start_heartbeat(self, *_a: Any, **_kw: Any) -> None:
        return None  # nothing to beat to

    def _close_by_another(self) -> dict | None:
        """The close another handle (a child `execute()` ran) queued after this handle's last one:
        the manifest's note, one small file that outlives a `probe sync`, never the queue."""
        note = (read_manifest(self.offline_dir) or {}).get(CLOSE_NOTE_FIELD)
        if (
            isinstance(note, dict)
            and note.get("session_id") != self.session_id
            and note.get("status") in _TERMINAL_STATUSES
        ):
            return note
        return None

    def _recorded_status(self) -> str | None:
        """The verdict `probe sync` would deliver: another process's later close, else this
        handle's own. Another's becomes this handle's, so the exit hook repeats it."""
        other = self._close_by_another()
        if other is not None:
            self._closed_status = other["status"]
        return getattr(self, "_closed_status", None)

    def set_status(self, status: str, *, only_if_running: bool = False, **kw: Any):
        """`Run.set_status` that notes a close it queues (`_note_close`), so a process holding this
        run (the launcher, or its child) reads it; `only_if_running` checks that note first."""
        if only_if_running and status in _TERMINAL_STATUSES:
            current = self._recorded_status()
            if current in _TERMINAL_STATUSES and current != "crashed":
                return None
            # `only_if_running` goes through: the base re-reads the same note, and a guarded finalizer names no end,
            # so the server never takes it over a close it keeps for the job (I15d). The job's end goes ahead only
            # when nobody closed the run yet: a `crashed` close carries the job's own end, which an end-only PATCH
            # landing on the closed run would overwrite (0600 sets `ended_at` on a run no longer open).
            if current is None and kw.get("ended_at") is None and getattr(self, "_sends_terminal_status", True):
                self._queue_job_end()
        data = super().set_status(status, only_if_running=only_if_running, **kw)
        if status in _TERMINAL_STATUSES and getattr(self, "_sends_terminal_status", True):
            self._note_close(status, _one_summary(kw.get("summary_metrics"), kw.get("summary")))
        return data

    def _queue_job_end(self) -> None:
        """A launcher's guarded close names no end (I15d: a close the job kept still wins over it), so the server
        stamps it when it lands: hours after the job, from a queue. The job's end goes first, alone: an open run
        keeps it for the close that follows (0600's `pending_ended_at`). Never raises: the close still goes."""
        body: dict[str, Any] = {"ended_at": getattr(self, "_job_ended_at", None) or _now()}
        if self.write_epoch is not None:
            body["write_epoch"] = self.write_epoch
        try:
            self._client.write("PATCH", path_for(WriteOp.RUN_PATCH, self.id), body, sync=False, strict=False,
                               admitted=True)
        except Exception:  # noqa: BLE001 -- the end is a detail; the verdict must still be queued
            pass

    def execute(self, argv: list[str], *, finalize: bool = True, **kw: Any):
        """`Run.execute`. A launch that closes the run reopens it here first, as the child's
        `probe.init()` reopens it online: its verdict is this launch's (the child's close, else
        its exit code), never an earlier launch's."""
        if finalize:
            self._closed_status = None
        self._job_ended_at = None  # an earlier launch's end is never this one's
        return super().execute(argv, finalize=finalize, **kw)

    def _note_close(self, status: str, summary: dict | None) -> None:
        # As the queued body is: a numpy scalar in the summary must not fail the note.
        summary = unstorable.normalize_json(summary)
        _note_in_manifest(
            self.offline_dir,
            **{CLOSE_NOTE_FIELD: {"status": status, "summary": summary, "session_id": self.session_id}},
        )

    def refresh(self) -> "OfflineRun":
        """A no-op: there is no server copy to re-read yet. This handle's own
        state (config, tags, status) IS the record until `probe sync`."""
        return self

    def finish(
        self,
        status: str | None = None,
        *,
        exit_code: int | None = None,
        summary_metrics: dict | None = None,
        summary: dict | None = None,
        flush_timeout: float | None = None,
        strict: bool | None = None,
        wait: bool = True,
    ):
        """``wait`` is accepted for `Run.finish`'s signature: nothing here waits on a server.
        Queue the close behind the run's writes, with the client's end time. Idempotent
        like `Run.finish`. Never waits on a server, never raises over the queue: a close the
        disk cannot take is warned about and the server closes the run when its sync grace
        ends. What the run read and wrote is hashed first (local work, at most
        `inputs.FINISH_WAIT_S` and half the close's time -- ``flush_timeout``, a reinit's
        10 s, a SIGTERM close's grace -- as `Run._close_finalize` bounds it) and queued
        ahead of the close; a Ctrl-C there leaves those lists for a later recovery, queues
        the close `canceled`, and is raised after."""
        if status is None:
            # As `Run.finish`: ``completed``, or what a wrapper's exit code maps to.
            status = "completed" if exit_code is None else self._map_exit_code(exit_code)
        claim = FinishClaim(time.monotonic() + self._resolve_finish_timeout(flush_timeout))
        try:
            is_mine, answer = self._claim_finish(claim)
            if not is_mine:
                return answer
            return self._close_offline(status, summary_metrics if summary is None else summary, flush_timeout)
        except BaseException:
            is_open = self._finish_result is _FINISHING or self._finish_result is _UNSET
            if is_open and self._is_finish_claimed_by(claim):  # nothing was closed: a later finish() may try again
                self._settle_finish(_UNSET)
            raise

    def _close_offline(self, status: str, summary: dict | None, flush_timeout: float | None) -> dict:
        """`finish()`'s body, run at most once per handle."""
        interrupted: KeyboardInterrupt | None = None
        try:
            from ...capture import lineage as _inputs

            if _inputs.is_recording(self.id):
                timeout = self._resolve_finish_timeout(flush_timeout)
                _inputs.finalize(
                    self._client, self.id, wait_s=min(_inputs.FINISH_WAIT_S, 0.5 * timeout)
                )
        except KeyboardInterrupt as exc:
            interrupted, status = exc, "canceled"
        except Exception:  # noqa: BLE001 -- lineage evidence never gates a close
            pass
        try:
            # The kept config file, the config inputs' links and their launch note are queued ahead of
            # the close; offline they are local writes, so half the close's time is theirs to take.
            from ...fluent.config_args import settle_run_config

            settle_run_config(self, time.monotonic() + 0.5 * self._resolve_finish_timeout(flush_timeout))
        except Exception:  # noqa: BLE001 -- a close never raises over a launch note
            pass
        try:
            # Uploads queued for a credential scan become ops first (local CPU), so the
            # close lands behind them.
            self._promote_uploads_before_close(strict=False, timeout=60.0)
        except Exception:  # noqa: BLE001 -- a close never raises over a scan
            pass
        # Merged over a `probe_finish` the caller passed (a reinit's `closed_by`).
        given = (summary or {}).get("probe_finish")
        marker: dict[str, Any] = {
            **(given if isinstance(given, dict) else {}),
            "offline": True,
            "session_id": self.session_id,
        }
        # Writes the disk floor (or an unwritable queue) refused while recording never
        # reached the queue, so no sync can deliver them: the record says so, as online
        # (`probe_finish.dropped_writes`, plan 0.1).
        dropped = max(
            0,
            int(getattr(self._client, "dropped_writes", 0) or 0)
            - int(getattr(self, "_dropped_baseline", 0) or 0),
        )
        if dropped:
            marker["dropped_writes"] = dropped
        result: dict[str, Any] = {"offline": True, "dir": str(self.offline_dir)}
        if getattr(self, "_sends_terminal_status", True):
            self._queue_close(status, summary, marker, result)
        else:
            # A child its launcher closes (`execute()`), or a non-zero rank: its data is queued,
            # the verdict is the launcher's (or rank 0's), as online.
            self._closed_status = status
            result["finish_queued"] = False
        if dropped:
            result["dropped_writes"] = dropped
            _note_in_manifest(self.offline_dir, dropped_writes=dropped)
            _diagnostics.warn(
                f"probe: {dropped} write(s) for offline run {self.id} were dropped before "
                "they reached its queue (the disk was under the outbox's free-space floor, "
                "or the queue was unwritable -- see the earlier warning); the run is marked "
                f"probe_finish.dropped_writes={dropped} and `probe sync` reports it"
            )
        # The run's log (T18), with what this close printed (its queued-in notice): the tee is handed on here, so
        # what prints next is the next run's, never this one's. `probe sync` uploads it behind the close.
        self._finalize_capture()
        self._end_capture()
        self._release_run_lock()
        self._settle_finish(result)
        # The close is over: an unbound (`reinit="create_new"`) run lets go of
        # its binding here, as `Run.finish` does.
        self._settled()
        if interrupted is not None:
            raise interrupted
        return result


    def _get_close_notice(self, status: str) -> str:
        return f"probe: offline run {self.id} closed {status}; it is queued in {self.offline_dir} -- deliver it with `probe sync`"

    def _queue_close(self, status: str, summary: dict | None, marker: dict, result: dict) -> None:
        """Queue the run's verdict behind its writes, into ``result``; warns, never raises. A close
        another process queued since (a child `execute()` ran) keeps its verdict, and its summary
        is carried under this one's: the server replaces a run's summary whole."""
        other = self._close_by_another()
        earlier = other["status"] if other is not None else getattr(self, "_closed_status", None)
        if earlier is not None:
            # A verdict is already queued (`execute()`'s close, or its child's): the exit hook's
            # default `completed` must not replace it. Queued again with the end time and marker.
            status = earlier
        summary = _carry_summary((other or {}).get("summary"), summary, marker)
        body: dict[str, Any] = {"status": status, "ended_at": _now(), **_summary_wire(summary)}
        try:
            # `admitted`: the close is the ONE op no room check may refuse; a run that logged
            # to the disk floor still has to end (as online).
            self._client.journal.append_http(
                "PATCH", path_for(WriteOp.RUN_PATCH, self.id), body, run_ref=self.id, admitted=True
            )
            self._closed_status = status
            self._note_close(status, summary)
            result["finish_queued"] = True
            print(self._get_close_notice(status), flush=True)
        except Exception as exc:  # noqa: BLE001 -- see `finish`
            result["finish_queued"] = False
            _diagnostics.warn(
                f"probe: offline run {self.id} could not queue its close "
                f"({_diagnostics.describe(exc)}); `probe sync` will deliver its data and "
                "the server closes the run after its sync grace"
            )


def _carry_summary(earlier: dict | None, summary: dict | None, marker: dict) -> dict:
    """``summary`` over the summary an earlier close (another process's) queued, with both
    closes' ``probe_finish`` facts; dropped writes add up."""
    earlier = dict(earlier or {})
    earlier_finish = earlier.get("probe_finish") if isinstance(earlier.get("probe_finish"), dict) else {}
    finish = {**earlier_finish, **marker}
    dropped = int(earlier_finish.get("dropped_writes") or 0) + int(marker.get("dropped_writes") or 0)
    if dropped:
        finish["dropped_writes"] = dropped
    return {**earlier, **(summary or {}), "probe_finish": finish}


# -- recording ----------------------------------------------------------------
def cached_identity(settings: Settings) -> dict[str, str | None]:
    """The tenant and user this machine last saw for its credential, read from the telemetry
    identity cache WITHOUT a request (any age). ``{"customer_id": None, "user_id": None}``
    when never cached."""
    unknown: dict[str, str | None] = {"customer_id": None, "user_id": None}
    token = settings.token or ""
    if not token:
        return unknown
    try:
        from ....analytics.core import _state_home

        home = _state_home()
        if not home:
            return unknown
        key = hashlib.sha256(f"{settings.base_url}|{token}".encode()).hexdigest()[:16]
        cached = json.loads((Path(home) / "identity.json").read_text())
        if cached.get("key") != key:
            return unknown
        return {"customer_id": cached.get("customer_id"), "user_id": cached.get("user_id")}
    except Exception:  # noqa: BLE001 -- identity is best-effort evidence
        return unknown


def open_offline_run(
    kw: dict,
    *,
    sent: dict | None = None,
    fallback: bool | str = False,
    settings: Settings | None = None,
    base: str | os.PathLike | None = None,
) -> OfflineRun:
    """Mint an offline run from ``probe.init()``'s keywords. No network.

    ``fallback``: an online init this records for, not a run the caller asked to record offline:
    True for ``PROBE_INIT_FALLBACK=offline``, else why (`probe.init()`'s ladder, a refusal below the bar). ``sent`` (fallback too) is the last create that init
    SENT and got no run back for, ``{"path", "body"}``: the offline create reuses its key,
    resolved home and body (plus the offline marks); the request is kept for
    `deliver_create` to replay verbatim if its key turns out to have landed."""
    kw = dict(kw)
    on_conflict, sent_body = _check_offline_conflict(kw, sent, fallback)
    settings = settings or resolve_settings()
    identity = cached_identity(settings)
    started_at = now_iso()
    # Who recorded it. "unknown" when this machine never reached the API under its
    # credential (nothing cached): said so again at sync.
    owner = identity.get("user_id") or UNKNOWN_OWNER
    run_home = resolve_run_home(kw.get("project"), kw.get("experiment"), settings, question=kw.get("question"))
    if run_home.is_from_env:
        # No project named (or FROM_ENV): resolved now, never queued (D32): `probe sync` files it where it would
        # have gone today.
        kw["project"], kw["experiment"] = run_home.project, run_home.experiment
    # None set yet, in a chat with a filer: the create waits in this queue for the chat's project, which `probe sync`
    # reads when it delivers (B4, as online's `create_waiting_run`); a resolved one is frozen now (D32, U7).
    waiting_session = get_filer_session(settings) if run_home.source is None and sent is None else None

    def make_body(body: dict) -> dict:
        return _offline_body(body, started_at=started_at, owner=owner)

    if sent is not None:
        key, body, create, home, skipped = _create_from_sent(kw, sent, sent_body, on_conflict, make_body)
    else:
        key, body, create, home, skipped = _create_from_init(kw, on_conflict, make_body, run_home,
                                                             home_of_session=waiting_session)
    if not create.get(HOME_OF_SESSION_KEY):
        waiting_session = None  # it names its own project or experiment after all
    ref = local_ref(key)
    directory = offline_root(base) / key
    with refuse_unwritable_queue(directory):
        journal = _start_offline_queue(directory, settings, identity, key, ref, started_at, body, home, bool(fallback))
        op = journal._base_op(WAITING_CREATE_KIND if waiting_session else CREATE_KIND, ref)
        op["create"] = create
        op_id = journal._append(op, admitted=True)
    run = _open_offline_handle(settings, journal, ref, key, body, started_at)
    from probe.sdk.diagnostics import mark_run_opened_during

    mark_run_opened_during(run)  # opened maybe inside an `except`: that error is not its death
    why = fallback if isinstance(fallback, str) else (
        "the API could not be reached (PROBE_INIT_FALLBACK=offline)" if fallback else "PROBE_MODE=offline"
    )
    print(
        f"probe: recording OFFLINE ({why}) -- run {ref} queues in {directory}; "
        "deliver it later with `probe sync`",
        flush=True,
    )
    print_notice(run_home, None)
    if waiting_session:
        # On the chat's waiting list, marked offline: the hooks name it while the chat has no project, and `probe
        # session project set` fixes that project into its create as an online run's first send would (D19), sending
        # nothing: only `probe sync` sends it (P25). It lives exactly as long as its queued create.
        from ... import session_marker
        from .deferred import _find_op_file, say_waiting

        op_name = _find_op_file(journal, op_id)
        if op_name is not None:
            session_marker.add_waiting_run(str(waiting_session), ref, body.get("name"), str(journal.dir), op_name,
                                           is_offline=True)
            # A project set since the create was queued found nothing listed to bind: bind it now.
            from .queue import bind_offline_waiting_runs

            bind_offline_waiting_runs(str(waiting_session))
        ask_filer_for_home(waiting_session)
        say_waiting(waiting_session, ref, body.get("name"), directory, sent_when="`probe sync` runs")
    if skipped or not fallback:
        _diagnostics.warn(
            "probe: an offline run records metrics, timeline events, files, config updates, what "
            "it reads and writes, and its close; code snapshot, output capture (file "
            "uploads) and hardware metrics are skipped offline"
            + (f" (ignored: {', '.join(skipped)})" if skipped else "")
        )
    return run


def attach_offline_run(
    ref: str, *, settings: Settings | None = None, base: str | os.PathLike | None = None
) -> OfflineRun:
    """Join the offline run ``ref`` (``local:<key>``) another process on this machine opened:
    `execute()` hands its child that id, as online. Writes go to the run's own queue behind the
    opener's; no second create. Raises when no such queue is here."""
    key = ref[len(LOCAL_PREFIX):]
    directory = offline_root(base) / key
    manifest = read_manifest(directory) if key and Path(key).name == key and key != ".." else None
    if manifest is None:
        # A run opened while Probe was unreachable (T9.8) queues in the outbox itself.
        from .deferred import attach_deferred_run

        deferred = attach_deferred_run(ref, settings=settings or resolve_settings(), base=base)
        if deferred is not None:
            return deferred
    if manifest is None or manifest.get("run_ref") != ref:
        raise errors.CannotJoinRun(
            f"PROBE_RUN_ID={ref} names an offline run, but there is no offline queue for it in "
            f"{offline_root(base)}: an offline run can be joined only on the machine (and outbox) "
            "that recorded it. Unset PROBE_RUN_ID to record a new run."
        )
    settings = settings or resolve_settings()
    journal = Journal(
        directory, context={"name": manifest.get("context"), "base_url": manifest.get("base_url")}
    )
    body = (_read_create(journal) or {}).get("body") or {"name": manifest.get("name")}
    run = _open_offline_handle(settings, journal, ref, key, body, manifest.get("recorded_at") or now_iso())
    run.attached = True
    print(f"probe: attached to offline run {ref} via PROBE_RUN_ID (queued in {directory})", flush=True)
    return run


def _read_create(journal: Journal) -> dict | None:
    """The run's queued create: the queue's FIRST op (it opens the queue), one file read however
    long the queue is. None once `probe sync` delivered it."""
    try:
        first = min((p for p in journal.ops_dir.iterdir() if p.name.endswith(".json")), default=None)
        op = json.loads(first.read_text()) if first is not None else None
    except (OSError, ValueError):
        return None
    return op.get("create") if isinstance(op, dict) and op.get("kind") in CREATE_KINDS else None


def _check_offline_conflict(kw: dict, sent: dict | None, fallback: bool | str) -> tuple[str | None, dict]:
    """Pop ``on_conflict`` from ``kw`` and refuse one an offline run cannot honour; returns it with
    the sent create's body ({} when nothing was sent). The fallback first settles a resume as a linked retry."""
    if fallback:
        # Online, the default ("auto") RESUMES a crashed run of this external_id (a SLURM requeue's point).
        # Offline nothing can resume, so this attempt opens as a retry of it, linked, as deferred does (D33).
        from .deferred import _settle_as_retry

        why = fallback if isinstance(fallback, str) else "the API could not be reached (PROBE_INIT_FALLBACK=offline)"
        _settle_as_retry(kw, sent, why=why, until="`probe sync` delivers it")
    on_conflict = kw.pop("on_conflict", None)
    if on_conflict is not None and on_conflict not in _OFFLINE_CONFLICT:
        raise errors.ValidationError(
            f"on_conflict={on_conflict!r} cannot be honoured offline: resuming a run "
            "needs the server. Use on_conflict='error' (the default offline) or "
            "'supersede' (a colliding external_id opens as <id>-rN at sync)."
        )
    sent_body = (sent or {}).get("body") or {}
    return on_conflict, sent_body


def _create_from_sent(
    kw: dict, sent: dict, sent_body: dict, on_conflict: str | None, make_body: Callable[[dict], dict]
) -> tuple[str, dict, dict, dict, list[str]]:
    """The create an online init already SENT: arguments checked, home resolved online. Nothing
    else in `kw` is re-validated (an online-only argument must not turn the fallback into a
    failure). ``make_body`` makes the queued body from the sent one (offline, or deferred)."""
    home = {k: kw.get(k) for k in _HOME_FIELDS}
    skipped: list[str] = []
    key = str(sent_body["creation_key"])
    body = make_body(sent_body)
    create: dict[str, Any] = {
        "creation_key": key,
        "body": body,
        "path": sent["path"],
        "on_conflict": on_conflict or "error",
        # Replayed ONLY if the server says this key already made a run.
        "request": {"path": sent["path"], "body": sent_body},
    }
    return key, body, create, home, skipped


def _create_from_init(
    kw: dict, on_conflict: str | None, make_body: Callable[[dict], dict], run_home: RunHome,
    home_of_run: str | None = None, home_of_session: str | None = None,
) -> tuple[str, dict, dict, dict, list[str]]:
    """The create built from ``probe.init()``'s keywords, refusing ones an offline run cannot take.
    With no project or experiment named it takes ``run_home`` (`resolve_run_home`, as online:
    the defaults), else refuses with the fix. ``make_body`` makes the queued body (offline, or deferred).
    ``home_of_run``: a run id (or `local:<key>`) whose home the run takes when its create is delivered (a deferred
    `run child`/`run fork`, T9.8: the parent's row is not readable while Probe is down). ``home_of_session``: the
    chat whose project the run takes when its create is delivered (a waiting run, B4: none is set yet)."""
    intent = kw.pop("intent", None)
    skipped = sorted(k for k in _SKIPPED_FIELDS if kw.pop(k, None) is not None)
    home = {k: kw.pop(k, None) for k in _HOME_FIELDS}
    create_kw = {k: kw.pop(k) for k in _CREATE_FIELDS if k in kw}
    if kw:
        raise errors.ValidationError(
            f"probe.init(mode='offline') does not take {', '.join(sorted(kw))}"
        )
    if home["experiment_name"] is not None and home["question"] is None:
        raise errors.BadArgument("experiment_name only titles an experiment question= creates",
                                 argument="experiment_name")
    if home["question"] is not None and not str(home["question"]).strip():
        # As online (`runs._check_run_arguments`): queued, `probe sync` would create the project, then fail on the
        # experiment, leaving the run undeliverable.
        raise errors.BadArgument("question= is empty. Creating an experiment needs one that says something; "
                                 "drop it to open an existing experiment", argument="question")
    if not home["project"] and home_of_run is None and (not home["experiment"] or home["question"] is not None):
        home["project"], home["experiment"] = run_home.project, run_home.experiment
    is_homed_later = home_of_run is not None or home_of_session is not None
    if not home["experiment"] and not home["project"] and not is_homed_later:
        # Offline: no daemon pick to wait for and no projects to list; the fix for this case.
        raise build_missing_home_error()
    # After the fill (D1): `question=` with no project takes the defaults' project (a waiting run's, at delivery).
    if home["question"] is not None and not (home["experiment"] and (home["project"] or home_of_session)):
        if home["experiment"] and home_of_run is None:
            raise build_missing_home_error()
        raise errors.BadArgument("question= creates an experiment, so it needs experiment= and a project",
                                 argument="question")
    # After the home, as online: a session home is only a project, so a group needs the run to name its experiment.
    if create_kw.get("group_id") is not None and not home["experiment"]:
        raise errors.BadArgument("a group needs an experiment: name the experiment or drop the group",
                                 argument="group_id")
    key = uuid.uuid4().hex
    create_kw["metadata"] = to_metadata(create_kw.get("metadata") or {})
    mark_home_source(run_home, create_kw)
    metadata = dict(create_kw.pop("metadata", None) or {})
    if intent is not None:
        metadata["intent"] = str(intent).strip()
    name = create_kw.pop("name", None)
    body = Client._run_create_body(
        name,
        description=create_kw.pop("description", None),
        notes=create_kw.pop("notes", None),
        source=create_kw.pop("source", None) or "api",
        external_id=create_kw.pop("external_id", None),
        parent_run_id=create_kw.pop("parent_run_id", None),
        parent_relation=create_kw.pop("parent_relation", None),
        parent_provenance=create_kw.pop("parent_provenance", None),
        group_id=create_kw.pop("group_id", None),
        config=create_kw.pop("config", None),
        tags=create_kw.pop("tags", None),
        metadata=metadata,
        labeled_point_budget=create_kw.pop("labeled_point_budget", None),
        slug=create_kw.pop("slug", None),
        heartbeat=False,
        authored_by=create_kw.pop("authored_by", None),
        started_at=create_kw.pop("started_at", None),
        run_type=create_kw.pop("run_type", None),
        total_steps=create_kw.pop("total_steps", None),
        hidden=create_kw.pop("hidden", None),
        email_alerts=create_kw.pop("email_alerts", None),
        stage=_to_offline_stage(create_kw.pop("stage", None)),
    )
    body["creation_key"] = key
    body = make_body(body)
    create = {
        "creation_key": key,
        "body": body,
        "on_conflict": on_conflict or "error",
        **{k: v for k, v in home.items() if v is not None},
    }
    if home_of_run is not None:
        create["home_of_run"] = home_of_run
    elif home_of_session is not None and not home["project"]:
        create[HOME_OF_SESSION_KEY] = home_of_session
    return key, body, create, home, skipped


def _to_offline_stage(stage: Any) -> str | None:
    """The stage the queued create carries, resolved at sync like online; a malformed key is dropped (one
    warning), never an error: a stage never stops a run."""
    from ...values.stage_key import STAGE_KEY_RULE, is_stage_key, warn_stage_once

    if stage is None or is_stage_key(stage):
        return stage
    warn_stage_once(f"bad:{stage}", f"probe: {stage!r} is not a stage key ({STAGE_KEY_RULE}); recorded without a stage.")
    return None


def _start_offline_queue(
    directory: Path, settings: Settings, identity: dict, key: str, ref: str, started_at: str,
    body: dict, home: dict, fallback: bool,
) -> Journal:
    """The offline run's own queue, with its manifest (`offline.json`) written first."""
    journal = Journal(
        directory,
        context={"name": _context_name(), "base_url": settings.base_url},
    )

    manifest = {
        "schema": MANIFEST_SCHEMA,
        "creation_key": key,
        "run_ref": ref,
        "recorded_at": started_at,
        "base_url": settings.base_url,
        "context": _context_name(),
        "customer_id": identity.get("customer_id"),
        "user_id": identity.get("user_id"),
        "name": body.get("name"),
        "project": home.get("project"),
        "experiment": home.get("experiment"),
        "fallback": fallback,
    }
    journal._ensure()
    write_text_atomic(directory / MANIFEST_NAME, json.dumps(manifest, indent=2) + "\n", mode=0o600)
    return journal


def _open_offline_handle(
    settings: Settings, journal: Journal, ref: str, key: str, body: dict, started_at: str, *,
    client: OfflineClient | None = None, run_class: type[OfflineRun] = OfflineRun, liveness_mode: str | None = "offline",
) -> OfflineRun:
    """The run the caller writes through (``run_class``, over ``client``: an `OfflineClient` on ``journal``
    by default), holding the run lock and counted as open."""
    client = client or OfflineClient(settings, journal)
    data = {
        "id": ref,
        "slug": None,
        "name": body.get("name") or f"offline-{key[:8]}",
        "description": body.get("description"),
        "status": "running",
        "config": body.get("config") or {},
        "tags": body.get("tags") or [],
        "metadata": body.get("metadata") or {},
        "run_type": body.get("run_type"),
        "total_steps": body.get("total_steps"),
        "project_id": None,
        "experiment_id": None,
        "write_epoch": 1,
        "started_at": body.get("started_at") or started_at,
        "liveness_mode": liveness_mode,
    }
    run = run_class(client, data)
    run._is_description_kept = is_description_kept(body)
    run._hold_run_lock(process_bound=True)
    from ...run.launch import open_runs as _open_runs

    _open_runs.opened(run)  # counted like an online run (F5 binding)
    return run


def is_description_kept(body: dict) -> bool:
    """Whether the create ``body`` says somebody wrote the run's description, so the server keeps it over a joining
    script's. Undeclared words are somebody's; Probe's own (`composed`) are a placeholder."""
    from ... import agent_session

    return bool(str(body.get("description") or "").strip()) and body.get("authored_by") != agent_session.AUTHORSHIP_COMPOSED


def _offline_body(body: dict, *, started_at: str, owner: str) -> dict:
    """``body`` as an OFFLINE create: the offline signal and real start, who recorded it and
    what was skipped, without the live-owner signals the server refuses beside ``offline``
    (heartbeat, launcher, hand-off). A copy: a kept sent request must stay byte-for-byte."""
    out = json.loads(json.dumps(body))
    for signal in ("heartbeat", "launcher", "awaiting_attach", "liveness_mode"):
        out.pop(signal, None)
    metadata = dict(out.get("metadata") or {})
    metadata["offline"] = {"recorded_at": started_at, "skipped": list(SKIPPED_CAPTURE)}
    metadata["offline_owner"] = owner
    out["metadata"] = metadata
    # A given start (a re-logged past run) is the run's real one; else the moment it was recorded.
    out.update(offline=True, started_at=out.get("started_at") or started_at)
    return out


def _note_in_manifest(directory: Path, **fields: Any) -> None:
    """Best effort: record ``fields`` in the queue's manifest (a full disk may
    refuse; the close already carries the same facts). Under a lock: a launcher, its
    child and the child's ranks may note at once. Never recreates a deleted queue."""
    try:
        if not (directory / MANIFEST_NAME).is_file():
            return
        with file_lock(directory / MANIFEST_LOCK_NAME):
            manifest = read_manifest(directory)
            if manifest is None:
                return
            manifest.update(fields)
            text = json.dumps(manifest, indent=2, default=str) + "\n"
            write_text_atomic(directory / MANIFEST_NAME, text, mode=0o600)
    except Exception:  # noqa: BLE001 -- evidence, never a failure of the close
        pass


def _context_name() -> str | None:
    try:
        from ...settings import settings as config_module

        return config_module.current_context_name() or None
    except Exception:  # noqa: BLE001
        return None


def fallback_enabled() -> bool:
    return os.environ.get(FALLBACK_ENV, "").strip().lower() == "offline"
from probe.sdk.delivery.offline.queue import OFFLINE_DIRNAME, _OFFLINE_CONFLICT, read_manifest  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.run.closing.status import _TERMINAL_STATUSES  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.offline.client import OfflineClient  # noqa: E402 -- pieces need each other; the front door loads this one first
