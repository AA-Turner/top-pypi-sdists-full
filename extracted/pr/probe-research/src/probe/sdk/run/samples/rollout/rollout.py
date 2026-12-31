"""`RolloutCapture`: one rollout's messages as sent, its tool runs, and the files its own code attaches, hung on one
`environment` event and exported into the adapter's own generator part (D1). Fail-open: nothing here raises into the
rollout. Why: DESIGN.md "Rollout capture"."""

from __future__ import annotations

import asyncio
import contextlib
import hashlib
import json
import os
import re
import tempfile
import threading
from collections.abc import Iterable, Mapping
from contextvars import ContextVar, Token
from datetime import datetime, timezone
from functools import partial
from pathlib import Path
from typing import TYPE_CHECKING, Any

from .....foundation.safe_warn import safe_warn as _diagnostics
from ....artifact.filetype import kind_to_send, name_with_extension
from ....delivery.journal.artifact_names.artifact_names import get_name_refusal, warn_skipped_name
from ...losses import LossKind
from .messages import build_turns
from .uploads import UPLOAD_TIMEOUT_S, Attachment, get_upload_pool

if TYPE_CHECKING:
    from ...run import Run

#: The event every attaching rollout hangs its files on. Never `rollout`: that event type becomes a Trial (0135/0136)
#: and turns on the Trials view (D9).
ENVIRONMENT_EVENT = "environment"
#: The fields an export carries into a generator part (`update_part`); `extras` is merged, never replaced.
PART_FIELDS = ("turns", "turns_blob", "turn_count", "turns_source", "environment", "files_to_link")
#: Failed files named by a warning per process; later ones are counted (`run.losses`), not shown.
MAX_NAMED_FAILURES = 3
#: Files one sample names in `environment.logs` / `.outputs` (the contract's `MAX_TRIAL_FILES`).
MAX_FILES = 256
#: One segment of an artifact name, in bytes (the server's per-component cap; names here are ASCII).
MAX_NAME_SEGMENT = 255
#: A tool call's id and name (`TurnToolCall`), in characters.
MAX_CALL_CHARS = 256
_SAFE = re.compile(r"[^A-Za-z0-9_.:=@+-]+")
_CURRENT: ContextVar[RolloutCapture | None] = ContextVar("probe_rollout_capture", default=None)
#: This context's (capture, token) per open ``with capture:``: a task or thread restores only its own value.
_ENTERED: ContextVar[tuple[tuple[RolloutCapture, Token], ...]] = ContextVar("probe_rollout_entered", default=())
_WARNED: set[str] = set()
_WARNED_LOCK = threading.Lock()


def warn_once(key: str, message: str, *, stacklevel: int = 2) -> None:
    """One warning per ``key`` per process; ``stacklevel`` counts from this function's caller."""
    with _WARNED_LOCK:
        if key in _WARNED:
            return
        _WARNED.add(key)
    _diagnostics.warn(message, stacklevel=stacklevel + 1)


def get_current_rollout() -> RolloutCapture | None:
    """The rollout this code runs in (an adapter opened it), else None. Rides `asyncio` tasks the rollout starts;
    not threads or other processes (those get a handle: `RolloutCapture.from_handle`)."""
    return _CURRENT.get()


def attach_file(path: str | os.PathLike, *, role: str, as_log: bool = False) -> Attachment | None:
    """Attach the file at ``path`` to the rollout this code runs in (`RolloutCapture.attach_file`). Outside a
    rollout: None, and one warning. Never raises."""
    capture = _find_rollout("attach_file")
    return None if capture is None else capture.attach_file(path, role=role, as_log=as_log)


def attach_text(name: str, text: str, *, role: str, as_log: bool = False) -> Attachment | None:
    """Attach ``text`` as the file ``name`` to the rollout this code runs in. Outside a rollout: None, and one
    warning. Never raises."""
    capture = _find_rollout("attach_text")
    return None if capture is None else capture.attach_text(name, text, role=role, as_log=as_log)


def _find_rollout(what: str) -> RolloutCapture | None:
    capture = _CURRENT.get()
    if capture is None:
        warn_once("outside", f"probe: samples.{what} ran outside a rollout Probe captures (no adapter opened one "
                  "here, or this thread or process does not carry it), so nothing was attached. Later calls are not "
                  "shown.", stacklevel=4)  # fmt: skip
    return capture


class RolloutCapture:
    """One rollout's capture. An adapter opens it as ambient context (``with RolloutCapture(run, key):``), the
    rollout's tools call `probe.samples.attach_file` / `attach_text`, the adapter records the messages and tool runs,
    and `export()` gives the fields its generator part carries (`update_part`)."""

    def __init__(self, run: Run, attempt_key: str, *, epoch: int | None = None, timeline_event_id: str | None = None,
                 upload_timeout: float = UPLOAD_TIMEOUT_S) -> None:  # fmt: skip
        self._run = run
        self.attempt_key = str(attempt_key)
        self.epoch = int(epoch or getattr(run, "write_epoch", None) or 1)
        self.upload_timeout = upload_timeout
        self._event_id = timeline_event_id
        #: Whether this capture wrote the event (its first attach), and when that write was queued (uploads wait for it).
        self._is_event_open = False
        self._event_sent = threading.Event()
        self._event_started_at: str | None = None
        #: The owner closes the event at export (`_close_span`); every write is final (`_send_span`).
        self._is_event_owner = True
        self._lock = threading.Lock()
        self._attachments: list[Attachment] = []
        self._files: list[dict] = []
        self._turns: list[dict] | None = None
        self._turns_source: str | None = None
        self._tools: list = []
        self._tool_runs: dict[str, dict] = {}
        #: Runs recorded with no call id, in order: each fills the first call of its name no run filled yet.
        self._unnamed_runs: list[dict] = []
        self._failed = 0
        #: Files past `MAX_FILES` that landed on the run but are not named on the sample (C-9).
        self._unlinked = 0
        #: Everything this capture could not record (attaches, a turns blob, an export), counted.
        self.failures = 0
        self._is_sealed = False

    # -- ambient context ---------------------------------------------------------------------------
    def __enter__(self) -> RolloutCapture:
        token = _CURRENT.set(self)
        _ENTERED.set((*_ENTERED.get(), (self, token)))
        return self

    def __exit__(self, *_exc: object) -> None:
        """Restores THIS context's value from before its own enter: N tasks entering one capture each get theirs."""
        entered = _ENTERED.get()
        index = next((index for index in range(len(entered) - 1, -1, -1) if entered[index][0] is self), None)
        if index is None:  # entered in another context only (a task's parent): that context keeps its own value
            return
        _ENTERED.set(entered[:index] + entered[index + 1:])
        try:
            _CURRENT.reset(entered[index][1])
        except (ValueError, RuntimeError):  # a token copied in from a parent context: never ours to reset
            pass

    # -- across processes --------------------------------------------------------------------------
    @property
    def timeline_event_id(self) -> str:
        """The `environment` event's id, derived from the run and the attempt (the same in every process)."""
        if self._event_id is None:
            from ...metrics.timeline import _timeline_event_id_for

            raw_key = hashlib.sha256(self.attempt_key.encode("utf-8")).hexdigest()
            self._event_id = _timeline_event_id_for(str(self._run.id), ENVIRONMENT_EVENT, f"samples/e{self.epoch}/{raw_key}")
        return self._event_id

    def to_handle(self) -> dict:
        """What another process needs to attach to this rollout (verl's reward worker, D11): plain JSON."""
        return {"run_id": str(self._run.id), "attempt_key": self.attempt_key, "epoch": self.epoch,
                "timeline_event_id": self.timeline_event_id}  # fmt: skip

    @classmethod
    def from_handle(cls, run: Run, handle: Mapping[str, Any]) -> RolloutCapture | None:
        """A capture in another process for the rollout ``handle`` names (`to_handle`): its attachments go back to the
        rollout's own capture through `collect_files` -> `add_files`. None (warned once) for a handle of another run,
        or one that is not a handle: its files would hang on an event of a run this one cannot see."""
        try:
            if str(handle.get("run_id")) != str(run.id):
                warn_once("handle-run", f"probe: a rollout handle for run {handle.get('run_id')!r} was opened in run "
                          f"{run.id!r}, so nothing is attached through it. Later ones are not shown.", stacklevel=3)
                return None
            capture = cls(run, str(handle["attempt_key"]), epoch=handle.get("epoch"), timeline_event_id=handle.get("timeline_event_id"))
        except Exception as exc:  # noqa: BLE001 -- fail open: never raises into the reward worker
            warn_once("handle-bad", f"probe: a rollout handle could not be opened ({type(exc).__name__}: {exc}), so "
                      "nothing is attached through it. Later ones are not shown.", stacklevel=3)  # fmt: skip
            return None
        capture._is_event_owner = False
        return capture

    # -- what the rollout's code attaches ----------------------------------------------------------
    def attach_file(self, path: str | os.PathLike, *, role: str, as_log: bool = False,
                    name: str | None = None) -> Attachment | None:  # fmt: skip
        """Upload the file at ``path`` (named ``name``, default its file name) onto this rollout: a log of the sample
        (``as_log``) or one of its outputs. Returns at once; the upload runs in a worker thread. None when it could
        not be taken (warned once)."""
        try:
            source = Path(path)
            return self._attach(name or source.name, str(source), role=role, is_log=as_log)
        except Exception as exc:  # noqa: BLE001 -- fail open: an attach never fails the rollout
            self._record_failure("attach_file", exc)
            return None

    def attach_media(self, name: str, media: Any, *, role: str, step: int | None = None) -> Attachment | None:
        """Upload ``media`` (a `probe.Audio` / `probe.Image`, or a file path) as one of this rollout's outputs, named
        ``name`` plus the media's extension, at ``step``; its meta (sample rate, caption, words) rides the file. None
        when it could not be taken (warned once)."""
        from ...media import Media

        temp: str | None = None
        try:
            if not isinstance(media, Media):  # a file path: uploaded as is, at the same step
                source = os.fspath(media)
                return self._attach(f"{name}{Path(source).suffix}", source, role=role, is_log=False, step=step)
            path, is_temp = media.to_file()
            temp = path if is_temp else None
            attachment = self._attach(f"{name}.{media.ext}", path, role=role, is_log=False, temp_path=temp,
                                      meta=media.get_meta(), step=step)  # fmt: skip
            temp = None  # the attachment deletes it once uploaded
            return attachment
        except Exception as exc:  # noqa: BLE001 -- fail open: an attach never fails the rollout
            self._record_failure("attach_media", exc)
            return None
        finally:
            if temp is not None:
                with contextlib.suppress(OSError):
                    Path(temp).unlink(missing_ok=True)

    def attach_text(self, name: str, text: str, *, role: str, as_log: bool = False) -> Attachment | None:
        """`attach_file` for text in hand (a test run's output, a diff): written to a temp file, uploaded, deleted."""
        temp: str | None = None
        try:
            handle, temp = tempfile.mkstemp(prefix="probe-rollout-", suffix=Path(name).suffix or ".txt")
            with os.fdopen(handle, "w", encoding="utf-8") as out:
                out.write(str(text))
            return self._attach(name, temp, role=role, is_log=as_log, temp_path=temp)
        except Exception as exc:  # noqa: BLE001 -- fail open
            if temp is not None:
                Path(temp).unlink(missing_ok=True)
            self._record_failure("attach_text", exc)
            return None

    def add_files(self, files: Iterable[Mapping[str, Any]], *, failed: int = 0) -> None:
        """Files another process attached to this rollout (`collect_files` there, e.g. verl's reward worker): landed
        ones and ones still on their way (named to link), and how many it could not (`failed_count` there)."""
        with self._lock:
            self._files.extend(dict(found) for found in files
                               if isinstance(found, Mapping) and (found.get("artifact_id") or found.get("name")))
            self._failed += max(0, int(failed))

    @property
    def failed_count(self) -> int:
        """Attaches that were taken but left nothing on the sample (failed, refused or late uploads)."""
        return self._failed

    def collect_files(self) -> list[dict]:
        """Every attached file: each that landed as a `TrialFile` plus `is_log`, each still on its way as a
        `FileToLink` (`name`, no `artifact_id`: the outbox holds its upload and the server links it, EL N17). Waits
        for the uploads still running (each up to `upload_timeout` after its upload STARTED; one still queued, up to
        the queue timeout after its attach, `uploads.get_upload_queue_timeout`); a late one is queued in the outbox,
        never left out. A file that will never be stored from here is left out, counted and warned by name."""
        with self._lock:
            pending, self._attachments = self._attachments, []
        for attachment in pending:
            found = attachment.wait(self.upload_timeout) or attachment.to_link()
            if found is None:
                self._count_unstored(attachment)
                continue
            with self._lock:
                self._files.append(found)
        with self._lock:
            return list(self._files)

    def _count_unstored(self, attachment: Attachment) -> None:
        """A file that will never be stored from here (refused, its source gone, nothing could queue it): counted on
        the sample (`extras.attach_failed`) and the run's losses, and warned by name for the first few (EL N17)."""
        with self._lock:
            self._failed += 1
        self._run.losses.add(LossKind.SAMPLE_FILES, detail="a sample's attached file was not stored or queued")
        with _WARNED_LOCK:
            named = sum(key.startswith("unstored:") for key in _WARNED)
        if named < MAX_NAMED_FAILURES:
            more = " Later ones are counted, not shown." if named + 1 == MAX_NAMED_FAILURES else ""
            warn_once(f"unstored:{self.attempt_key}:{attachment.name}", f"probe: {attachment.name!r} of sample "
                      f"{self.attempt_key!r} was not stored or queued, so the sample goes without it (counted in its "
                      f"extras.attach_failed).{more}", stacklevel=4)  # fmt: skip

    # -- what the adapter records ------------------------------------------------------------------
    def set_turns(self, turns: list[Mapping[str, Any]], *, source: str | None = None) -> None:
        """The sample's turns in the contract's shape (`Turn`), and where they came from (`TurnsSource`; default
        `as_sent`, `decoded` for text Probe rebuilt from tokens)."""
        from .....generated.samples import TurnsSource

        with self._lock:
            self._turns = [dict(turn) for turn in turns]
            self._turns_source = TurnsSource(source or TurnsSource.AS_SENT).value

    def set_tools(self, tools: Iterable[Any]) -> None:
        """The tools the model was offered (OpenAI-shaped function schemas; `wire.fit_tools` flattens them)."""
        with self._lock:
            self._tools = list(tools)

    def set_messages(self, messages: Iterable[Any], *, should_number_ids: bool = False) -> None:
        """The messages as the framework built them (OpenAI-shaped), as turns (`build_turns`)."""
        self.set_turns(build_turns(messages, should_number_ids=should_number_ids))

    def record_tool_run(self, call_id: str | None, name: str, *, is_ok: bool | None, duration_s: float | None = None,
                        error: str | None = None) -> None:  # fmt: skip
        """One tool call's run: whether it worked (None when unknown, never True by default), how long, its error.
        Joined at export to the turn whose reply asked for ``call_id`` (`TurnToolCall.id`)."""
        found = {"id": call_id[:MAX_CALL_CHARS] if call_id else None, "name": str(name)[:MAX_CALL_CHARS],
                 "is_ok": is_ok, "duration_s": duration_s,
                 "error": " ".join(str(error).split())[:1024] if error else None}  # fmt: skip
        run = {key: value for key, value in found.items() if value is not None}
        with self._lock:
            if call_id:
                self._tool_runs[run["id"]] = run
            else:
                self._unnamed_runs.append(run)

    # -- the export --------------------------------------------------------------------------------
    def export(self) -> dict:
        """The capture as plain JSON for the adapter's own generator part (`update_part`): the turns scrubbed by value
        (inline up to 64 KiB, else a `turns_blob` ref; inline at any size when the blob was not stored), `turns_source`,
        the tools offered, `environment` (event + landed files) and `files_to_link` (files the outbox still holds, which the
        server links once stored, EL N17). Closes the event when this capture opened it or the sample names it. Seals the
        capture: a later attach warns and is not linked (A2). Never raises; a file never stored is left out and counted
        in `extras.attach_failed`, files past the cap in `extras.files_unlinked` (C-9)."""
        with self._lock:
            self._is_sealed = True
        payload: dict[str, Any] = {}
        try:
            files = self.collect_files()
            if self._turns:
                payload.update(self._export_turns())
                if self._turns_source:  # only with turns: alone it would relabel the part's own (A6)
                    payload["turns_source"] = self._turns_source
            if self._tools:
                payload["tools"] = self._tools
            if files:
                payload["environment"], to_link = self._to_environment(files)
                if to_link:
                    named_at = datetime.now(timezone.utc).timestamp()
                    payload["files_to_link"] = [{**found, "named_at": named_at} for found in to_link]
            self._close_event(is_named=bool(files))
        except Exception as exc:  # noqa: BLE001 -- fail open: the part goes without what failed
            self._record_failure("export", exc)
        extras = {"attach_failed": self._failed, "files_unlinked": self._unlinked}
        if any(extras.values()):
            payload["extras"] = {name: count for name, count in extras.items() if count}
        return payload

    async def export_async(self) -> dict:
        """`export` from a coroutine (verl's agent loop): it waits for uploads, so it runs in a thread, never on the
        event loop."""
        return await asyncio.to_thread(self.export)

    @staticmethod
    def update_part(part: dict, payload: Mapping[str, Any] | None) -> dict:
        """``part`` (a generator part) with an export's fields: the turns (with their `turns_source`) and `environment`
        replace the part's own; `extras` is merged. A payload without turns never touches the part's turns or their
        label (an adapter's `decoded` turns stay `decoded`). The one reader of `export`'s shape."""
        if not isinstance(payload, Mapping):
            return part
        has_turns = payload.get("turns") not in (None, [], {}) or payload.get("turns_blob") not in (None, {})
        for name in PART_FIELDS:
            if name == "turns_source" and not has_turns:
                continue
            if payload.get(name) not in (None, [], {}):
                part[name] = payload[name]
        if has_turns and payload.get("turns_source") is None:
            part.pop("turns_source", None)
        if "turns_blob" in payload:
            part.pop("turns", None)
        extras = payload.get("extras")
        if isinstance(extras, Mapping) and extras:
            part["extras"] = {**(part.get("extras") or {}), **extras}
        return part

    # -- inside -----------------------------------------------------------------------------------
    def _get_event_key(self) -> str:
        """`samples/e<epoch>/<attempt key>`: the key as is when it is a safe name segment, else made one plus a hash
        of the raw key, so two keys that read alike never share a name."""
        safe = _SAFE.sub("_", self.attempt_key)
        if safe != self.attempt_key or len(safe) > MAX_NAME_SEGMENT or safe in ("", ".", ".."):
            digest = hashlib.sha256(self.attempt_key.encode("utf-8")).hexdigest()[:12]
            safe = f"{safe[:MAX_NAME_SEGMENT - 13]}~{digest}"
        return f"samples/e{self.epoch}/{safe}"

    def _attach(self, name: str, path: str, *, role: str, is_log: bool, temp_path: str | None = None,
                meta: dict | None = None, step: int | None = None) -> Attachment:  # fmt: skip
        # Checked and the upload queued under ONE hold of the lock: an export between them would miss this file without
        # counting it. The event is SENT after the lock (a low-disk send does network I/O); the upload waits for it.
        should_send_event = False
        problem = None
        try:
            with self._lock:
                is_late = self._is_sealed
                if is_late:
                    self._failed += 1
                else:
                    if not self._is_event_open:
                        self._is_event_open = should_send_event = True
                        self._event_started_at = _get_now()
                    attachment = Attachment(name=str(name), role=str(role), is_log=bool(is_log), temp_path=temp_path,
                                            meta=dict(meta or {}), step=step)  # fmt: skip
                    segment = _SAFE.sub("_", str(name))[:MAX_NAME_SEGMENT]
                    segment = "file" if segment in ("", ".", "..") else segment  # never an empty or dot path segment
                    # `log_artifact` adds the source's extension (attached text's `.txt`): every door uses that name.
                    published = name_with_extension(f"{self._get_event_key()}/{segment}", path)
                    problem = get_name_refusal(published)
                    if problem is not None:
                        self._failed += 1  # never queued: refused on every resend (T2); said by name below
                    else:
                        attachment.published = published
                        attachment.queue = partial(self._queue_upload, attachment, path, published)
                        attachment.future = get_upload_pool().submit(self._upload, attachment, path, published)
                        self._attachments.append(attachment)
        finally:
            if should_send_event:  # even when the submit failed: later uploads and the close wait for this write
                self._send_event()
        if is_late:
            warn_once(f"late:{self.attempt_key}", f"probe: {name!r} was attached to rollout {self.attempt_key!r} after "
                      "its sample was written, so the sample does not name it (counted as a failed attach).")  # fmt: skip
            raise _AttachRefused("attached after the rollout's sample was written")
        if problem is not None:
            warn_skipped_name(published, problem)
            raise _AttachRefused(f"artifact {problem}")
        return attachment

    def _upload(self, attachment: Attachment, path: str, published: str) -> Any:
        """One upload (`log_artifact`, sync): named under the rollout (`samples/e<epoch>/<attempt>/<name>`) so two
        rollouts' identical bytes stay two rows, each on its own event (O2)."""
        attachment.mark_started()
        row, is_answered = None, False
        try:
            # The file cites the event: its write must be queued first (`log_artifact` flushes queued timeline events, else 422).
            self._event_sent.wait(self.upload_timeout)
            from probe.sdk.guard import raise_to_caller

            with raise_to_caller("a rollout's file"):  # a raise hands the file to the outbox (`_settle_upload`)
                row = self._run.log_artifact(published, sync=True, path=path, kind="file", timeline_event_id=self.timeline_event_id,
                                             strict=False, meta=self._get_file_meta(attachment),
                                             step_index=attachment.step)  # fmt: skip
            is_answered = True
            if row is None:  # `log_artifact` queued its own copy: the link names those bytes by digest (EL N17)
                attachment.take_source_digest(path)
            return row
        finally:
            self._settle_upload(attachment, row, is_answered)

    @staticmethod
    def _settle_upload(attachment: Attachment, row: Any, is_answered: bool) -> None:
        """A raise hands the file to the outbox (S3), an on-disk file too (outbox T9.10: a pointer to a pod's disk is
        the bytes gone); an attached text's failed upload's pointer row too. An on-disk file's pointer row is a real
        refusal (`log_artifact` queues every failure worth waiting out itself), so it is never queued again. An
        attached text's temp copy goes once its bytes are stored or the outbox holds its own copy (PR5 "keep temp
        copy"); None (`log_artifact` queued a copy, or could not say) and a refusal (`upload_error`: sent again it is
        refused again) keep it."""
        if attachment.to_file(row) is not None:
            attachment.delete_temp()
            return
        # No row in hand: `log_artifact` queued its own copy, or journaled a pointer row; the server judges which.
        attachment.can_land = is_answered and row is None
        if not attachment.temp_path:
            if not is_answered:
                attachment.hand_to_outbox()
            return
        meta = row.get("meta") if isinstance(row, dict) else None
        is_refused = isinstance(meta, dict) and bool(meta.get("upload_error"))
        is_unstored = (row is not None or not is_answered) and not is_refused
        if (is_unstored and attachment.hand_to_outbox()) or attachment.is_staged:
            attachment.delete_temp()  # the outbox holds its own copy (a late hand-over too)

    def _queue_upload(self, attachment: Attachment, path: str, published: str) -> dict | None:
        """S3: a late or failed upload goes to the outbox, which retries it until stored under the rollout's name and
        event; the sample names it to link (EL N17). The journal's answer (`op_id`, `staged`, `blob`); None when
        nothing took it (counted), and the file stays where it is (an attached text's temp file too)."""
        journal = getattr(getattr(self._run, "_client", None), "journal", None)
        queued: dict = {}
        try:
            if journal is not None:
                queued = journal.append_upload(
                    anchor="run", anchor_id=str(self._run.id), run_ref=str(self._run.id), name=published, src_path=path,
                    inline_hash=True, kind=kind_to_send("file"), timeline_event_id=self.timeline_event_id,
                    meta=self._get_file_meta(attachment), step_index=attachment.step)  # fmt: skip
        except Exception as exc:  # noqa: BLE001 -- fail open: the file stays, counted below
            self._record_failure("upload_queue", exc)  # not "attach_": `collect_files` counts it failed
        if not queued.get("op_id"):
            return None
        after_enqueue = getattr(self._run._client, "_after_enqueue", None)
        if callable(after_enqueue):
            after_enqueue()
        return queued

    def _get_file_meta(self, attachment: Attachment) -> dict:
        return {**attachment.meta, "sample_file": {"attempt_key": self.attempt_key, "epoch": self.epoch,
                                                   "role": attachment.role, "path": attachment.name}}

    def _send_event(self) -> None:
        """This capture's one write of the rollout's `environment` event, on its first attach (a rollout attaching
        nothing has none), outside the lock. Every write is final (`completed`, started and ended at its first
        attach), the owner's open included: a queued open can reach the server after a direct close (sync mode, or
        the low-disk switch), and a final write landing last can only move `ended_at`, never reopen the event
        (DESIGN.md "Rollout capture"). Never raises; the uploads waiting on it go on either way."""
        try:
            self._write_event("completed", started_at=self._event_started_at, ended_at=self._event_started_at)
        except Exception as exc:  # noqa: BLE001 -- fail open: the uploads still go (a missing event fails them, counted)
            self._record_failure("timeline", exc)
        finally:
            self._event_sent.set()

    def _close_event(self, *, is_named: bool) -> None:
        """The owner's close (`completed`, now), after its own open: when it opened the event, or the sample names it
        (``is_named``: files a handle attached came back through `add_files`). The event's start stays the first one
        stored (an upsert keeps `started_at`)."""
        if not self._is_event_owner or not (self._is_event_open or is_named):
            return
        if self._is_event_open:
            self._event_sent.wait(self.upload_timeout)  # queued after the open, never before it
        self._write_event("completed", started_at=self._event_started_at, ended_at=_get_now())

    def _write_event(self, status: str, *, started_at: str | None, ended_at: str | None = None) -> None:
        """One upsert of the event by its derived id (the same row from every process). A queued write."""
        self._run.timeline_event(ENVIRONMENT_EVENT, id=self.timeline_event_id, external_key=self._get_event_key(), name=self.attempt_key,
                       parent_event_id=None, status=status, started_at=started_at, ended_at=ended_at, blocking=False,
                       strict=False)  # fmt: skip

    def _export_turns(self) -> dict:
        from ....keep_secrets import make_text_scrub
        from ..wire import MAX_INLINE_TEXT_BYTES, fit_turns, measure_bytes, scrub_part

        turns = _join_tool_runs(fit_turns(self._turns or []), self._tool_runs, self._unnamed_runs)
        turns = scrub_part({"turns": turns}, make_text_scrub(self._run.id, "a sample's text"))["turns"]
        if measure_bytes(turns) <= MAX_INLINE_TEXT_BYTES:
            return {"turns": turns}
        ref = self._store_blob(json.dumps(turns, default=str))
        # Not stored: the turns stay inline and `run.samples.log` spills them as it spills any long turns.
        return {"turns": turns} if ref is None else {"turns_blob": ref, "turn_count": len(turns)}

    def _store_blob(self, text: str) -> dict | None:
        """Turns past 64 KiB, scrubbed, as their own text object through the SDK's one spill (`prepare.write_spill` +
        `upload_spill`): `{sha256, size_bytes}`, or None (counted, warned once) when the bytes were not stored."""
        from ..prepare import upload_spill, write_spill

        blob = write_spill(text)
        try:
            row = upload_spill(self._run, blob, should_wait=True)
        except Exception as exc:  # noqa: BLE001 -- fail open: the turns stay inline
            self._record_failure("turns_blob", exc)
            return None
        finally:
            blob[0].unlink(missing_ok=True)
        if not isinstance(row, dict) or not row.get("id") or row.get("is_reference"):
            self._record_failure("turns_blob", RuntimeError("the upload stored no bytes"))
            return None
        return {"sha256": blob[1], "size_bytes": blob[2]}

    def _to_environment(self, files: list[dict]) -> tuple[dict, list[dict]]:
        """`environment` (event + landed files) and the files still on their way (`FileToLink`s), both within the
        256-file cap per list, landed ones kept first; past it, counted in `files_unlinked`."""
        is_on_its_way = lambda found: not found.get("artifact_id")  # noqa: E731 -- a sort key: landed first
        logs = sorted((found for found in files if found.get("is_log")), key=is_on_its_way)
        outputs = sorted((found for found in files if not found.get("is_log")), key=is_on_its_way)
        self._unlinked = max(0, len(logs) - MAX_FILES) + max(0, len(outputs) - MAX_FILES)
        if self._unlinked:
            self._run.losses.add(LossKind.SAMPLE_FIELDS, self._unlinked, "environment files left out: past the "
                                 "256-file cap (stored on the run, not named on the sample)")  # fmt: skip
        kept = logs[:MAX_FILES] + outputs[:MAX_FILES]
        to_link = [found for found in kept if is_on_its_way(found)]
        logs = [_to_trial_file(found) for found in logs[:MAX_FILES] if not is_on_its_way(found)]
        outputs = [_to_trial_file(found) for found in outputs[:MAX_FILES] if not is_on_its_way(found)]
        environment: dict[str, Any] = {"timeline_event_id": self.timeline_event_id, "artifact_ids": [
            found["artifact_id"] for found in files if not is_on_its_way(found)][:64]}  # fmt: skip
        if logs:
            environment["logs"] = logs
        if outputs:
            environment["outputs"] = outputs
        return environment, to_link

    def _record_failure(self, what: str, exc: Exception) -> None:
        if isinstance(exc, _AttachRefused):
            return
        with self._lock:
            self._failed += what.startswith("attach")
            self.failures += 1
        effect = ("its turns stay on the sample inline and `run.samples.log` stores them" if what == "turns_blob"
                  else "its sample leaves that out")  # fmt: skip
        warn_once(f"failed:{what}", f"probe: a rollout's {what} could not record ({type(exc).__name__}: {exc}); the "
                  f"rollout continues, and {effect}. Later failures are counted, not shown.")  # fmt: skip


class _AttachRefused(Exception):
    """An attach after the export: already warned by name, never counted as a failed upload."""


def _join_tool_runs(turns: list[dict], runs: Mapping[str, dict], unnamed: list[dict] = ()) -> list[dict]:
    """Each turn's `tool_calls` with the runs recorded for its calls: a run with an id fills the call with that id; a
    run without one fills the first call of its name, in turn order, no run filled yet. The entry `build_turns` made
    is filled, never repeated; only a run no call matches goes on the last turn as its own entry."""
    if not runs and not unnamed:
        return turns
    left = dict(runs)
    joined = [{**turn, "tool_calls": [dict(call) if isinstance(call, Mapping) else call
                                      for call in turn.get("tool_calls") or ()]} for turn in turns]  # fmt: skip
    filled: set[tuple[int, int]] = set()
    for turn_index, turn in enumerate(joined):
        for call_index, call in enumerate(turn["tool_calls"]):
            found = left.pop(call.get("id"), None) if isinstance(call, Mapping) and call.get("id") else None
            if found:
                call.update(found)
                filled.add((turn_index, call_index))
    extra = list(left.values())
    for run in unnamed:
        spot = next(((turn_index, call_index) for turn_index, turn in enumerate(joined)
                     for call_index, call in enumerate(turn["tool_calls"])
                     if isinstance(call, Mapping) and call.get("name") == run["name"]
                     and (turn_index, call_index) not in filled), None)  # fmt: skip
        if spot is None:
            extra.append(run)
            continue
        filled.add(spot)
        joined[spot[0]]["tool_calls"][spot[1]].update(run)
    if extra and joined:
        joined[-1]["tool_calls"].extend(extra)
    return [turn if turn["tool_calls"] else {key: value for key, value in turn.items() if key != "tool_calls"}
            for turn in joined]  # fmt: skip


def _to_trial_file(found: Mapping[str, Any]) -> dict:
    from ..wire import fit_trial_file

    return fit_trial_file({key: value for key, value in found.items() if key != "is_log"})


def _get_now() -> str:
    return datetime.now(timezone.utc).isoformat()
