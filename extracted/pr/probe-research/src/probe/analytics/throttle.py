"""decide when a repeat report is due (file-stamp throttle) and whether an outbox is stuck."""

from __future__ import annotations
import os
from datetime import datetime, timezone
from probe.foundation.compat.compat import fromisoformat
from probe.foundation.credential_refusal import is_credential_refused
from probe.generated.units import SECONDS_PER_HOUR


# Outbox: the drainer reports what delivery did; a stuck queue has no drainer, so the banner does.
# Metadata only: `last_error` is free text, so only its exception TYPE goes. DESIGN.md.

#: Rate-limit stamp, in the journal dir so it is per-outbox and dies with it.
_STUCK_STAMP = "telemetry-stuck.stamp"
#: Stuck is a level every `probe` command re-sees: 6 h caps a loop shelling out thousands of
#: times at 4 reports a day, and bounds how long a newly wedged queue stays unseen.
STUCK_REPORT_INTERVAL_S = 6 * 3600.0
#: Seconds: held writes (for a credential nothing here can send) this old make a queue stuck;
#: they wait for that credential, which for a revoked one is never.
STUCK_HELD_S = 3600.0


def _error_kind(last_error: str | None) -> str | None:
    """The exception TYPE from a journal `last_error`, or None.

    `last_error` is `_redact(f"{type(exc).__name__}: {exc}")`; only the class name is
    metadata, and anything that is not a bare identifier is dropped, never guessed at.
    """
    if not isinstance(last_error, str):
        return None
    head = last_error.split(":", 1)[0].strip()
    return head if head.isidentifier() else None


def _age_hours(stamp: str | None) -> float | None:
    """Whole-ish hours since an ISO stamp; None when it will not parse."""
    if not stamp or not isinstance(stamp, str):
        return None
    try:
        parsed = fromisoformat(stamp)
    except (TypeError, ValueError):
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    delta = (datetime.now(timezone.utc) - parsed).total_seconds()
    return round(max(delta, 0.0) / 3600.0, 2)


def report_due(spool_dir: str | None, key: str, *, interval_s: float) -> bool:
    """Whether a report keyed on `key` is due, claiming the window when it is.

    A stamp FILE, not a counter: a loop running `probe log` per step is N fresh processes.
    O_CREAT|O_EXCL picks one winner; an expired stamp is claimed by a utime bump. An
    unwritable dir or ``spool_dir`` None answers False, else every command would report.
    The caller resolves ``spool_dir`` (unset `--spool-dir`: the journal's `default_dir()`).
    Why: DESIGN.md (report_due).
    """
    if not spool_dir:
        return False
    path = _stamp_path(spool_dir, key)
    try:
        # Never-reported: an atomic create decides the single winner.
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        os.close(fd)
        return True
    except FileExistsError:
        pass
    except OSError:
        return False
    try:
        if datetime.now(timezone.utc).timestamp() - os.stat(path).st_mtime < interval_s:
            return False
        os.utime(path, None)  # claim the new window
    except OSError:
        return False
    return True


def is_report_due(spool_dir: str | None, key: str, *, interval_s: float) -> bool:
    """`report_due` without claiming: for a report that claims its window only once it was sent
    (`claim_report`), so a failed send never mutes the next one (C4). False where it cannot stamp."""
    if not spool_dir:
        return False
    path = _stamp_path(spool_dir, key)
    try:
        return datetime.now(timezone.utc).timestamp() - os.stat(path).st_mtime >= interval_s
    except FileNotFoundError:
        return os.access(os.path.dirname(path), os.W_OK)
    except OSError:
        return False


def claim_report(spool_dir: str, key: str) -> None:
    """Start `key`'s window now: its report was sent (`is_report_due`). Never raises."""
    path = _stamp_path(spool_dir, key)
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0), 0o600)
        try:
            # Windows has no utime on a descriptor (a TypeError there): the path, as `report_due` does.
            os.utime(fd) if os.utime in os.supports_fd else os.utime(path, None)
        finally:
            os.close(fd)
    except (OSError, NotImplementedError, TypeError):
        pass


def release_report(spool_dir: str, key: str) -> None:
    """End `key`'s claim now (an in-flight claim whose send settled). Never raises."""
    try:
        os.unlink(_stamp_path(spool_dir, key))
    except OSError:
        pass


def _stamp_path(spool_dir: str, key: str) -> str:
    return os.path.join(os.path.expanduser(spool_dir), f"telemetry-{_safe_key(key)}.stamp")


def _safe_key(key: str) -> str:
    """A stamp-filename-safe form of a report key. The keys are hand-written
    literals, so this only has to stop a typo from escaping the directory."""
    return "".join(c if c.isalnum() or c in "._-" else "_" for c in key)[:64]


def stuck_report_due(spool_dir: str | None, *, interval_s: float = STUCK_REPORT_INTERVAL_S) -> bool:
    """The stuck-report throttle. See :func:`report_due`."""
    return report_due(spool_dir, "stuck", interval_s=interval_s)


def _is_only_scope_refused(status: dict) -> bool:
    """Whether every refusal on ``status`` is a scope/project 403 (e.g. a project-bound key writing
    outside its project, or a read-only token) rather than a dead credential (401 or revoked/expired/team-gone 403)."""
    has_queue_block = bool(status.get("auth_blocked_since"))
    refused = status.get("refused_fingerprints")
    has_fp_block = isinstance(refused, dict) and bool(refused)
    if not has_queue_block and not has_fp_block:
        return False
    if has_queue_block:
        kind, _, message = str(status.get("last_error") or "").partition(": ")
        if not (kind == "ScopeError" and not is_credential_refused(403, message)):
            return False
    if has_fp_block:
        scope_refused = status.get("scope_refused_fingerprints")
        if not isinstance(scope_refused, dict) or not set(refused).issubset(set(scope_refused)):
            return False
    return True


def stuck_status(status: dict, *, auth_blocked_since: str | None) -> bool:
    """Whether this queue is STUCK, as opposed to merely carrying old scars.

    Not the banner's condition: dead letters are permanent, so counting them made a
    drained queue report every 6 h forever (DESIGN.md (stuck_status)); their count only
    rides the event. Stuck is: blocked on credentials (not a scope/project 403 alone),
    paused with work pending, or one queue's oldest held write STUCK_HELD_S old
    (`blocked_oldest_pending`, judged per queue by `Journal.read_status`, a run close
    waiting on its data or a scope/project 403 left out).
    ``auth_blocked_since`` is the caller's `journal.auth_blocked_since(status)`.
    """
    if auth_blocked_since and not _is_only_scope_refused(status):
        return True
    if bool(status.get("pending")) and bool(status.get("paused")):
        return True
    blocked_hours = _age_hours(status.get("blocked_oldest_pending"))
    return blocked_hours is not None and blocked_hours * SECONDS_PER_HOUR >= STUCK_HELD_S
