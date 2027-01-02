"""What a failed import job's `error` says when nobody wrote a sentence for it, and which of those lines an older CLI
wrote for a lost connection. Stdlib only: the import worker writes the line, the Probe service looks for it at start."""

from __future__ import annotations

from datetime import datetime, timezone

from probe.generated.units import SECONDS_PER_DAY, SECONDS_PER_WEEK

#: The names of the errors `is_retryable_error` takes for a lost connection by their type alone
#: (`probe.cli.imports.jobs.errors`; `test_recover_once.py` checks that the worker waits on each). Complete: an older
#: CLI wrote them, the worker waits on any such error now, so a new error type is never added here.
LOST_CONNECTION_TYPES = frozenset({
    "TransportError", "DeadlineExceeded",
    "ConnectionError", "ConnectionAbortedError", "ConnectionRefusedError", "ConnectionResetError", "BrokenPipeError",
    "RemoteDisconnected", "TimeoutError", "gaierror",
    "NetworkError", "ConnectError", "ReadError", "WriteError", "CloseError", "RemoteProtocolError",
    "TimeoutException", "ConnectTimeout", "ReadTimeout", "WriteTimeout", "PoolTimeout",
    # Probe's own: the server, the service on this computer, a busy outbox.
    "DeploymentUnreachable", "HomeWaitsForFiler", "HeldHomeWaits", "HeldSlugUnsent", "_LockNotBack",
    "ServiceUnavailable", "Unanswered", "AnswerTimeout", "DeadlinePassed", "NotTaken", "RequestTimeout",
    "AppendLockBusy", "OutboxNotAnswering", "OffloadTimeout", "RetiredHereError",
    "DeadlineCutPoolTimeout", "DeadlineCutReadTimeout", "FolderTimeout", "KVTimeout", "LoginLate",
})
#: What the SDK raises a server's own 5xx and 429 as: the worker waits on those too.
SERVER_ERROR_TYPES = frozenset({"ServerError", "RateLimitedError", "TeamWriteSlowedError"})
#: How long after it failed such a job still starts again by itself.
RESTART_WITHIN_S = SECONDS_PER_WEEK


def say_unexpected_failure(type_name: str) -> str:
    """The type alone: the error's own text can hold a signed URL."""
    return f"Import failed ({type_name})."


_LOST_CONNECTION_LINES = frozenset(say_unexpected_failure(name) for name in LOST_CONNECTION_TYPES | SERVER_ERROR_TYPES)


def is_lost_connection_due(job: dict) -> bool:
    """Is this failed job's record one an older CLI ended on a lost connection, due the one restart the Probe service
    gives a job (`recovered_attempt`)? The caller checks that it failed. Since then the worker waits instead."""
    try:
        if job.get("cancel_requested") or job["error"] not in _LOST_CONNECTION_LINES:
            return False
        # Past this attempt: the service noted the restart and stopped before it queued the job (that clears `error`).
        if (job.get("recovered_attempt") or 0) == max(job["attempt"], 1):
            return False
        finished = datetime.fromisoformat(job["finished_at"].replace("Z", "+00:00"))
        age = (datetime.now(timezone.utc) - finished).total_seconds()
        return -SECONDS_PER_DAY <= age <= RESTART_WITHIN_S  # a day ahead at most: this computer's clock was set back
    except (AttributeError, KeyError, TypeError, ValueError):  # a damaged record, no time saved, or one without a zone
        return False
