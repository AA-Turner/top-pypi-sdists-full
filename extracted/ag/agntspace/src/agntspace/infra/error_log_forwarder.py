"""Forward ERROR-level log records into the persistent error log (/logs).

``ErrorLogger`` (the table behind /logs) was fed only by explicit callers: the
HTTP error middleware, agent and subagent tool crashes, and the KB ingest
safety net. Every other ``log.error`` / ``log.exception`` — the work queue,
cron, the watcher, finance reconcile, the journal backfill — reached only the
rotating ``errors.log`` file. Measured 2026-10-02: /logs held ONE row while
``errors.log`` held 27 ERROR entries in six days, one of them a bug recurring
that morning. An empty error page read as a healthy system (Rules 4d, 20).

This handler closes that gap at the logging layer, so a new background error
needs no call site of its own:

* ``emit`` never blocks and never touches the database. It snapshots the
  record (the traceback is formatted now; the exception object is not kept)
  and hands it to the event loop with ``call_soon_threadsafe`` — safe from a
  worker thread, and a no-op when the loop has gone.
* One drain task writes. It waits a short window after the first record of a
  burst and folds identical records into ONE ``log_error`` call carrying the
  true ``occurrences`` count, so a hot loop costs one row update per window,
  not one per record — and the count still tells the truth.
* Grouping is by the log CALL SITE: the source is ``logger:<name>`` and the
  fingerprint key is the record's unformatted template plus the exception
  type. A retry loop that logs ``attempt=1 … attempt=6`` is one issue with six
  occurrences, not six issues.
* Records a site has already persisted itself carry
  ``extra={RECORDED_ATTR: True}`` and are skipped, so nothing is counted twice.
  Records raised while the drain is writing are skipped too (no feedback loop).
* A non-retryable ``LLMError`` (invalid key, quota, unknown model, content
  policy, context window) is not an incident. Recording it would keep one
  active row and add an occurrence on every scheduler tick. The call site
  logs a warning; this handler is the backstop for a site that still uses
  ``log.exception``. The skip is counted on ``stats["skipped_terminal"]``.
* A full queue drops the record and COUNTS it; the next drain writes one row
  saying how many were lost, rather than letting /logs under-report silently.

Each process of the multiplexed stack installs its own forwarder on its own
``ErrorLogger``; all of them write the shared audit.db.
"""

from __future__ import annotations

import asyncio
import contextlib
import contextvars
import logging
import os
import threading
import traceback
from typing import Any

log = logging.getLogger(__name__)

#: ``extra={RECORDED_ATTR: True}`` on a log call whose error the site has
#: already written to ``ErrorLogger`` itself.
RECORDED_ATTR = "error_log_recorded"

#: Set inside the drain task: a record emitted while persisting one is skipped.
_FORWARDING: contextvars.ContextVar[bool] = contextvars.ContextVar(
    "agntspace_error_log_forwarding", default=False,
)

_MAX_MESSAGE = 2000
_MAX_TRACEBACK = 20000
_MAX_KEY = 500
# Records produced by the persistence path itself are never forwarded.
_SKIP_LOGGERS = ("agntspace.infra.error_logger", __name__)

DROPPED_SOURCE = "logger:" + __name__

# Queued by ``aclose`` to wake a drain waiting on an empty queue.
_STOP = object()


def _snapshot(record: logging.LogRecord, process_mode: str) -> dict[str, Any]:
    """Everything ``log_error`` needs, built while the record is still live."""
    try:
        message = record.getMessage()
    except Exception:  # noqa: BLE001 — a bad %-format must not lose the error
        message = str(record.msg)
    error_type = ""
    tb = ""
    exc_text = ""
    if record.exc_info and record.exc_info[1] is not None:
        exc = record.exc_info[1]
        error_type = type(exc).__name__
        exc_text = str(exc)
        tb = "".join(traceback.format_exception(*record.exc_info))[-_MAX_TRACEBACK:]
        if exc_text and exc_text not in message:
            message = f"{message} — {exc_text}"
    context: dict[str, Any] = {
        "logger": record.name,
        "function": record.funcName,
        "line": record.lineno,
        "module": record.module,
        "pid": os.getpid(),
    }
    if process_mode:
        context["process_mode"] = process_mode
    if exc_text:
        context["exception"] = exc_text[:_MAX_MESSAGE]
    return {
        "source": f"logger:{record.name}",
        "message": message[:_MAX_MESSAGE],
        "error_type": error_type,
        "tb": tb,
        "context": context,
        "level": "CRITICAL" if record.levelno >= logging.CRITICAL else "ERROR",
        "fingerprint_key": str(record.msg)[:_MAX_KEY],
    }


def _terminal_llm_rejection(record: logging.LogRecord) -> bool:
    """True when the record is a non-retryable provider rejection.

    Imported lazily so installing this handler at boot does not pull the
    provider stack, and so ``llm.base`` never imports the forwarder.
    """
    info = record.exc_info
    if not info or info[1] is None:
        return False
    from agntspace.llm.base import LLMError

    exc = info[1]
    return isinstance(exc, LLMError) and not getattr(exc, "retryable", True)


class ErrorLogForwarder(logging.Handler):
    """A ``logging.Handler`` that queues ERROR+ records for ``ErrorLogger``."""

    def __init__(
        self,
        error_logger: Any,
        loop: asyncio.AbstractEventLoop,
        *,
        process_mode: str = "",
        max_queue: int = 1000,
        window_seconds: float = 0.5,
    ) -> None:
        super().__init__(level=logging.ERROR)
        self._error_logger = error_logger
        self._loop = loop
        self._process_mode = process_mode
        self._window = max(0.0, float(window_seconds))
        self._queue: asyncio.Queue[Any] = asyncio.Queue(maxsize=max(1, int(max_queue)))
        self._task: asyncio.Task | None = None
        self._stop = asyncio.Event()
        self._lock = threading.Lock()
        self._dropped = 0
        self._dropped_reported = 0
        self._forwarded = 0
        self._skipped_terminal = 0
        self._logger_name = "agntspace"

    # ── emit (any thread, never blocks) ─────────────────────────────────
    def emit(self, record: logging.LogRecord) -> None:
        try:
            if record.levelno < logging.ERROR:
                return
            if getattr(record, RECORDED_ATTR, False) or _FORWARDING.get():
                return
            if record.name.startswith(_SKIP_LOGGERS):
                return
            if _terminal_llm_rejection(record):
                with self._lock:
                    self._skipped_terminal += 1
                return
            payload = _snapshot(record, self._process_mode)
            self._loop.call_soon_threadsafe(self._enqueue, payload)
        except Exception:  # noqa: BLE001 — logging must never raise; closed loop included
            self._note_dropped()

    def _enqueue(self, payload: dict[str, Any]) -> None:
        try:
            self._queue.put_nowait(payload)
        except asyncio.QueueFull:
            self._note_dropped()

    def _note_dropped(self) -> None:
        with self._lock:
            self._dropped += 1

    @property
    def stats(self) -> dict[str, int]:
        with self._lock:
            return {
                "forwarded": self._forwarded,
                "dropped": self._dropped,
                "skipped_terminal": self._skipped_terminal,
                "queued": self._queue.qsize(),
            }

    # ── drain (one task on the loop) ────────────────────────────────────
    def start(self) -> None:
        if self._task is None or self._task.done():
            self._task = self._loop.create_task(self._drain(), name="error-log-forwarder")

    async def _drain(self) -> None:
        """Write bursts until asked to stop; a stop writes what is held first.

        A record taken off the queue is never dropped by shutdown: ``aclose``
        sets the stop event (which also cuts the coalescing window short) and
        waits for this loop to write its batch, cancelling only on timeout.
        """
        _FORWARDING.set(True)
        while True:
            if self._stop.is_set() and self._queue.empty():
                return
            first = await self._queue.get()
            try:
                if self._window and first is not _STOP and not self._stop.is_set():
                    with contextlib.suppress(TimeoutError):
                        await asyncio.wait_for(self._stop.wait(), timeout=self._window)
                batch = [first, *self._take_all()]
                await self._write([item for item in batch if item is not _STOP])
            except asyncio.CancelledError:
                raise
            except Exception:  # noqa: BLE001 — the drain must outlive one bad batch
                log.debug("error log forward batch failed", exc_info=True)

    def _take_all(self) -> list[Any]:
        batch: list[Any] = []
        while True:
            try:
                batch.append(self._queue.get_nowait())
            except asyncio.QueueEmpty:
                return batch

    async def _write(self, batch: list[dict[str, Any]]) -> None:
        groups: dict[tuple[str, str, str], list[dict[str, Any]]] = {}
        for item in batch:
            key = (item["source"], item["error_type"], item["fingerprint_key"])
            groups.setdefault(key, []).append(item)
        for items in groups.values():
            latest = items[-1]
            try:
                await self._error_logger.log_error(
                    latest["message"],
                    source=latest["source"],
                    error_type=latest["error_type"],
                    tb=latest["tb"],
                    context=latest["context"],
                    level=latest["level"],
                    fingerprint_key=latest["fingerprint_key"],
                    occurrences=len(items),
                )
            except Exception:  # noqa: BLE001 — ErrorLogger swallows its own; belt and braces
                log.debug("error log forward failed", exc_info=True)
                continue
            with self._lock:
                self._forwarded += len(items)
        await self._report_dropped()

    async def _report_dropped(self) -> None:
        with self._lock:
            lost = self._dropped - self._dropped_reported
            self._dropped_reported = self._dropped
        if lost <= 0:
            return
        with contextlib.suppress(Exception):
            await self._error_logger.log_error(
                f"{lost} error log record(s) were not recorded: the forwarding queue was full. "
                "They are still in errors.log.",
                source=DROPPED_SOURCE,
                error_type="error_log_queue_full",
                fingerprint_key="queue_full",
                occurrences=lost,
            )

    async def aclose(self, timeout: float = 2.0) -> None:
        """Detach, write what is queued or in hand (bounded), stop the drain."""
        logging.getLogger(self._logger_name).removeHandler(self)
        self._stop.set()
        task, self._task = self._task, None
        if task is not None and not task.done():
            with contextlib.suppress(asyncio.QueueFull):
                self._queue.put_nowait(_STOP)  # wakes a drain blocked on an empty queue
            try:
                await asyncio.wait_for(asyncio.shield(task), timeout=timeout)
            except Exception:  # noqa: BLE001 — a timeout included: cancel and move on
                task.cancel()
                with contextlib.suppress(asyncio.CancelledError, Exception):
                    await task
            return
        pending = [item for item in self._take_all() if item is not _STOP]
        if pending:  # the drain never ran: write what was queued directly
            token = _FORWARDING.set(True)
            try:
                with contextlib.suppress(Exception):
                    await asyncio.wait_for(self._write(pending), timeout=timeout)
            finally:
                _FORWARDING.reset(token)


def install_error_log_forwarder(
    error_logger: Any,
    *,
    process_mode: str = "",
    logger_name: str = "agntspace",
    window_seconds: float = 0.5,
) -> ErrorLogForwarder:
    """Attach a forwarder to ``logger_name`` and start its drain task.

    Call from inside the running loop (the lifespan). A forwarder already on
    that logger is replaced, so a second lifespan in one process (tests) never
    stacks two of them.
    """
    target = logging.getLogger(logger_name)
    for handler in list(target.handlers):
        if isinstance(handler, ErrorLogForwarder):
            target.removeHandler(handler)
    forwarder = ErrorLogForwarder(
        error_logger,
        asyncio.get_running_loop(),
        process_mode=process_mode,
        window_seconds=window_seconds,
    )
    forwarder._logger_name = logger_name  # noqa: SLF001 — set by its own factory
    target.addHandler(forwarder)
    forwarder.start()
    return forwarder
