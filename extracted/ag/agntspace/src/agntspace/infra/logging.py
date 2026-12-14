"""Structured logging setup with file rotation and JSON format.

Provides:
- Console handler (human-readable) for stderr
- Rotating file handler (JSON structured) for ~/.agntspace/logs/
- Per-service log level configuration
- Redacts known PII + secret patterns from the persisted file logs
  (§9.19): a secret can reach a log line via any ``log.exception`` whose
  exception carries it — the canonical case is an httpx error quoting
  ``api.telegram.org/bot<TOKEN>/…``. The three DB log sinks (decisions /
  activity / errors) already redact at their persistence boundary; the
  rotating file logs did NOT until this formatter started scrubbing every
  ``msg`` / exception / traceback it writes. Pattern redaction covers the
  known vendor formats; format-LESS secrets are covered by the known-value
  registry (§9.19 second half — the CredentialStore registers every secret
  value it holds, and ``redact`` scrubs registered literals regardless of
  shape). See ``infra/pii_redaction`` for both layers.
"""

from __future__ import annotations

import json
import logging
import logging.handlers
import sys
import traceback
from datetime import UTC, datetime
from pathlib import Path

from agntspace.infra.pii_redaction import redact


class JSONFormatter(logging.Formatter):
    """Structured JSON log formatter for file output.

    Every free-text field it emits (``msg``, the exception message + each
    traceback line, and string-valued extras such as the request ``path``)
    is passed through ``redact()`` before serialization — the file logs are
    a persistent surface that leaves the machine in support bundles, and a
    secret in an exception trace must not land there in plaintext (§9.19).
    """

    def format(self, record: logging.LogRecord) -> str:
        entry: dict = {
            "ts": datetime.fromtimestamp(record.created, tz=UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "msg": redact(record.getMessage()),
        }
        if record.exc_info and record.exc_info[1]:
            entry["error"] = {
                "type": type(record.exc_info[1]).__name__,
                "message": redact(str(record.exc_info[1])),
                "traceback": [redact(line) for line in traceback.format_exception(*record.exc_info)],
            }
        # Extra fields from LoggerAdapter or extra={}. String values are
        # redacted defensively — e.g. a request `path` can carry a token in a
        # query string or path segment (Telegram/webhook callback URLs).
        for key in ("request_id", "method", "path", "status_code", "duration_ms",
                     "service", "action", "user_agent"):
            val = getattr(record, key, None)
            if val is not None:
                entry[key] = redact(val) if isinstance(val, str) else val
        return json.dumps(entry, default=str)


def setup_logging(level: str = "WARNING", log_dir: Path | None = None) -> None:
    """Configure application logging.

    Args:
        level: Default log level for console output.
        log_dir: Directory for log files. If provided, adds a rotating
                 file handler with JSON-structured output at DEBUG level.
    """
    root = logging.getLogger("agntspace")
    # Prevent duplicate handlers on re-init
    if root.handlers:
        return
    root.setLevel(logging.DEBUG)  # Let handlers decide their own level

    # ── Console handler (human-readable, respects level arg) ──
    console = logging.StreamHandler(sys.stderr)
    console.setLevel(getattr(logging, level.upper(), logging.WARNING))
    console.setFormatter(logging.Formatter(
        fmt="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    ))
    root.addHandler(console)

    # ── File handler (JSON structured, DEBUG level, with rotation) ──
    if log_dir:
        log_dir.mkdir(parents=True, exist_ok=True)
        log_file = log_dir / "agntspace.log"
        file_handler = logging.handlers.RotatingFileHandler(
            str(log_file),
            maxBytes=10 * 1024 * 1024,  # 10 MB
            backupCount=5,
            encoding="utf-8",
        )
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(JSONFormatter())
        root.addHandler(file_handler)

        # Separate error-only file for quick triage
        error_file = log_dir / "errors.log"
        error_handler = logging.handlers.RotatingFileHandler(
            str(error_file),
            maxBytes=5 * 1024 * 1024,  # 5 MB
            backupCount=3,
            encoding="utf-8",
        )
        error_handler.setLevel(logging.ERROR)
        error_handler.setFormatter(JSONFormatter())
        root.addHandler(error_handler)

    # Suppress noisy library loggers
    for name in ("httpx", "httpcore", "uvicorn.access", "litellm",
                 "watchfiles", "aiosqlite"):
        logging.getLogger(name).setLevel(logging.WARNING)


#: Library loggers whose records belong in AgntSpace's log files. Both
#: report failures that otherwise only reach stderr, which ``pythonw`` lacks.
_ROUTED_LIBRARY_LOGGERS = ("uvicorn.error", "asyncio")


def route_uvicorn_errors_to_files() -> None:
    """Write uvicorn's error log to the same files as AgntSpace's own log.

    uvicorn reports a failed application startup (with the traceback) on
    the ``uvicorn.error`` logger, and uvicorn's logging config sends that
    logger to stderr only. The background service runs under ``pythonw``,
    where stderr does not exist, so a startup failure left no trace in any
    file (measured 2026-11-22: web and worker failed startup after a computer
    start and nothing recorded why). This attaches the file handlers that
    ``setup_logging`` gave the ``agntspace`` logger to ``uvicorn.error``.

    Call it after the ``uvicorn.Config`` is built: uvicorn applies its own
    logging config in the Config constructor, which would remove handlers
    added before. Idempotent; the console handler is not copied, so a
    console run does not print each line twice.

    The ``asyncio`` logger gets the same handlers. The event loop's default
    exception handler reports there: a failed accept that closes a
    listening socket, a task exception nobody retrieved, a callback that
    raised. Measured 2026-12-13: the web process lost port 8000 to such a
    report and no file recorded it (see ``infra/listener_guard.py``).
    """
    files = [h for h in logging.getLogger("agntspace").handlers if isinstance(h, logging.FileHandler)]
    for name in _ROUTED_LIBRARY_LOGGERS:
        target = logging.getLogger(name)
        for handler in files:
            if handler not in target.handlers:
                target.addHandler(handler)
