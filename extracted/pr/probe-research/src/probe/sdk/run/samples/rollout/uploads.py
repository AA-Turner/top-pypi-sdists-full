"""A file a rollout attached, uploaded in a worker thread (never on the caller's event loop) and read back as the
sample's `TrialFile` once it landed, or as a `FileToLink` while the outbox still holds it (EL N17)."""

from __future__ import annotations

import mimetypes
import os
import stat
import threading
import time
from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeout
from dataclasses import dataclass, field
from pathlib import PurePosixPath
from typing import Any

from ....artifact.hashing import fingerprint

#: Seconds an export waits for one file's upload, counted from the upload's start (A1).
UPLOAD_TIMEOUT_S = 30.0
#: Seconds an export waits for an upload still queued behind others to start, from its attach; then it is canceled.
#: A stalled store costs the files behind it, never the rollout (`PROBE_SAMPLE_UPLOAD_QUEUE_TIMEOUT_S`).
UPLOAD_QUEUE_TIMEOUT_S = 60.0
UPLOAD_QUEUE_TIMEOUT_ENV = "PROBE_SAMPLE_UPLOAD_QUEUE_TIMEOUT_S"
#: Upload threads one process shares across its rollouts (`PROBE_SAMPLE_UPLOAD_THREADS`).
UPLOAD_WORKERS = 4
UPLOAD_THREADS_ENV = "PROBE_SAMPLE_UPLOAD_THREADS"
#: What a file's bytes are, from its suffix, where mimetypes says nothing useful (Harbor's `get_file_kind` rules).
_KINDS = {".json": "json", ".jsonl": "json", ".ndjson": "json", ".html": "html", ".htm": "html", ".diff": "text",
          ".patch": "text", ".log": "text", ".txt": "text", ".out": "text", ".err": "text", ".md": "text", "": "text",
          ".tar": "archive", ".gz": "archive", ".tgz": "archive", ".zip": "archive", ".zst": "archive"}  # fmt: skip
_MEDIA = frozenset({"image", "audio", "video", "text"})

_POOL: ThreadPoolExecutor | None = None
_POOL_LOCK = threading.Lock()


def get_upload_pool() -> ThreadPoolExecutor:
    """The process's upload threads, made on first use (a process that never attaches starts none)."""
    global _POOL
    with _POOL_LOCK:
        if _POOL is None:
            _POOL = ThreadPoolExecutor(max_workers=get_upload_threads(), thread_name_prefix="probe-rollout-upload")
        return _POOL


def get_upload_threads() -> int:
    """`PROBE_SAMPLE_UPLOAD_THREADS` (at least 1), else 4."""
    try:
        return max(1, int(os.environ.get(UPLOAD_THREADS_ENV) or UPLOAD_WORKERS))
    except ValueError:
        return UPLOAD_WORKERS


def get_upload_queue_timeout() -> float:
    """`PROBE_SAMPLE_UPLOAD_QUEUE_TIMEOUT_S` (seconds, at least 0), else 60."""
    try:
        value = float(os.environ.get(UPLOAD_QUEUE_TIMEOUT_ENV) or UPLOAD_QUEUE_TIMEOUT_S)
    except ValueError:
        return UPLOAD_QUEUE_TIMEOUT_S
    return value if value >= 0 and value != float("inf") else UPLOAD_QUEUE_TIMEOUT_S


def _reset_pool_in_child() -> None:
    """A forked child (a Ray or multiprocessing worker) inherits the pool without its threads: it makes its own."""
    global _POOL, _POOL_LOCK
    _POOL = None
    _POOL_LOCK = threading.Lock()


if hasattr(os, "register_at_fork"):
    os.register_at_fork(after_in_child=_reset_pool_in_child)


def get_file_kind(path: str) -> str:
    """text, json, html, image, audio, video, archive or other, from the file's name."""
    suffix = PurePosixPath(path).suffix.lower()
    if suffix in _KINDS:
        return _KINDS[suffix]
    major = (mimetypes.guess_type(path, strict=False)[0] or "").partition("/")[0]
    return major if major in _MEDIA else "other"


@dataclass
class Attachment:
    """One attached file: its name in the rollout, its role, whether the sample reads it as a log or an output, and
    its upload. `wait` gives the `TrialFile` once the bytes landed, or None (failed, refused, or past its time)."""

    name: str
    role: str
    is_log: bool
    attached_at: float = field(default_factory=time.monotonic)
    #: When a worker thread began the upload (None while it waits for one).
    started_at: float | None = None
    future: Future | None = None
    #: A temp file holding attached text, deleted once its upload ends.
    temp_path: str | None = None
    #: Queues the upload in the outbox (S3): the journal's answer (`op_id`, `staged`, `blob`), or None when nothing
    #: took it. Called once, through `hand_to_outbox`.
    queue: Callable[[], dict | None] | None = None
    #: A media file's own meta (`probe.Audio`: sample rate, caption, words) beside the sample's, and its step.
    meta: dict[str, Any] = field(default_factory=dict)
    step: int | None = None
    #: Its run file's name (`samples/e<epoch>/<attempt>/<name>`): what the sample names while it is on its way.
    published: str = ""
    #: Its bytes' sha256 when `log_artifact` queued its own copy (`take_source_digest`): the link's digest, so it
    #: names that version, never another under the same name. A running upload named to land has none (the newest
    #: version of its name links: names are per rollout attempt).
    source_digest: str | None = None
    #: The outbox's answer once handed over (`queue`); empty when nothing took it.
    queued: dict[str, Any] | None = None
    #: Its upload ended with no stored row but may still land (an upload `log_artifact` queued itself, or a pointer
    #: row the server judges): the sample names it, and the server links it or counts it failed.
    can_land: bool = False
    _started: threading.Event = field(default_factory=threading.Event, repr=False)
    #: One hand-over at a time: the export's (a late upload) and the worker's (a failed one) never both queue it.
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)

    def mark_started(self) -> None:
        """Called by the worker thread as the upload begins: the wait's clock starts here."""
        self.started_at = time.monotonic()
        self._started.set()

    def wait(self, timeout: float = UPLOAD_TIMEOUT_S, queue_timeout: float | None = None) -> dict | None:
        """The `TrialFile` (plus `is_log`), waiting at most ``timeout`` seconds after the upload STARTED (a busy pool
        never fails a file that is only queued), and at most ``queue_timeout`` (default `get_upload_queue_timeout`)
        after the attach for it to start. A file past either is canceled where it has not started and queued in the
        outbox either way (S3), so the sample names it to link (`to_link`, EL N17) instead of losing it; one already
        running may land too, as the same row (DESIGN.md "Rollout capture")."""
        future = self.future
        if future is None:
            return None
        if queue_timeout is None:
            queue_timeout = get_upload_queue_timeout()
        if not self._started.wait(max(0.0, self.attached_at + queue_timeout - time.monotonic())) and not future.done():
            self._hand_over_late()
            return self._get_landed()  # it may have started and landed during the hand-over
        started = self.started_at if self.started_at is not None else time.monotonic()
        try:
            row = future.result(timeout=max(0.0, started + timeout - time.monotonic()))
        except FutureTimeout:
            self._hand_over_late()
            return self._get_landed()  # it may have landed while the outbox took its copy
        except Exception:  # noqa: BLE001 -- a failed upload: the worker already handed it over or judged it refused
            return None
        return self.to_file(row)

    def to_link(self) -> dict | None:
        """The file as a `FileToLink` the sample names while it is on its way (the outbox holds its upload, or it may
        land on its own): the server links it once stored (EL N17). None: it will never be stored from here."""
        with self._lock:
            queued = self.queued or {}
            if not self.published or not (queued.get("op_id") or self.can_land):
                return None
        found = {"name": self.published, "path": self.name, "role": self.role, "kind": get_file_kind(self.name),
                 "sha256": queued.get("blob") or self.source_digest, "is_log": self.is_log}  # fmt: skip
        return {key: value for key, value in found.items() if value not in (None, False)}

    @property
    def is_staged(self) -> bool:
        """The outbox holds its own copy of the bytes."""
        with self._lock:
            return bool(self.queued and self.queued.get("staged"))

    def hand_to_outbox(self) -> bool:
        """Queue the upload in the outbox, once (S3); True once the outbox holds its own copy of the bytes."""
        with self._lock:
            if self.queued is None:
                self.queued = (self.queue() if self.queue is not None else None) or {}
            return bool(self.queued.get("staged"))

    def take_source_digest(self, path: str | None) -> None:
        """Hash a regular source file (never a pipe or a device) in the upload worker, right after `log_artifact`
        queued its copy: the digest of the bytes that go up (stored as they are)."""
        try:
            if path and stat.S_ISREG(os.stat(path).st_mode):
                self.source_digest = fingerprint(path)[0]
        except OSError:
            self.source_digest = None

    def _hand_over_late(self) -> None:
        """An upload past its time: queued in the outbox and then canceled where it has not started, so its bytes
        are on this machine's disk before the sample names it (a running one may land too: the same row). A running
        one the outbox cannot take (a multipart-sized file) keeps its upload, and the sample names it to land. Its
        temp file goes once the outbox holds a copy and no upload still reads it."""
        is_staged = self.hand_to_outbox()
        future = self.future
        if future is None:
            return
        if (self.queued or {}).get("op_id"):
            if future.cancel() and is_staged:
                self.delete_temp()
        elif not future.cancel() and not future.done():
            self.can_land = True  # running: its own upload may still land it (a finished one settled itself)
        # else never started and nothing took it: canceled, kept on disk and counted (S3)

    def _get_landed(self) -> dict | None:
        future = self.future
        if future is None or not future.done() or future.cancelled() or future.exception() is not None:
            return None
        return self.to_file(future.result())

    def to_file(self, row: Any) -> dict | None:
        """The stored artifact row as a `TrialFile`; None when no bytes were stored (no row, or a reference row the
        credential gate left in place of the bytes). A multipart upload's status names its row as `artifact_id`."""
        artifact_id = (row.get("id") or row.get("artifact_id")) if isinstance(row, dict) else None
        if not artifact_id or row.get("is_reference"):
            return None
        found = {"artifact_id": str(artifact_id), "path": self.name, "role": self.role,
                 "size_bytes": row.get("size_bytes"), "sha256": row.get("content_hash"),
                 "kind": get_file_kind(self.name), "is_log": self.is_log}  # fmt: skip
        return {key: value for key, value in found.items() if value is not None}

    def delete_temp(self) -> None:
        """Delete the attached text's temp copy, unless the outbox reads it in place (no room to copy it)."""
        with self._lock:
            if not self.temp_path or (self.queued and self.queued.get("op_id") and not self.queued.get("staged")):
                return
            try:
                os.unlink(self.temp_path)
            except OSError:
                pass
