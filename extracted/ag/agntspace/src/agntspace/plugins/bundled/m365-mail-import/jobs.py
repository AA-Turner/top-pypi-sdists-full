"""In-memory job registry for Microsoft 365 (Graph) email imports.

Each call to ``POST /api/plugins/m365-mail-import/run`` (and each agent-tool
invocation of ``m365_mail_import``) registers a ``JobState`` in this module's
process-level registry. Callers poll
``GET /api/plugins/m365-mail-import/progress/{job_id}`` for live counters + ETA
while the import runs, or read ``GET /jobs`` for history.

State lives in-process only — restarts lose job history, but actual import
progress is persisted via ``m365-state.json`` in the plugin data dir so the
next run resumes idempotently (already-ingested emails are skipped by
``internetMessageId``). Jobs are a UX concern, not a correctness concern;
keeping them in memory avoids a second source-of-truth.

A near-copy of the COM ``outlook-import`` JobRegistry — the
counters-by-Message-ID + bounded-history pattern is genuinely
source-agnostic. Duplicated rather than shared per the
plan-m365-graph-mail-ingest.md "duplicate now, extract only if a 3rd email
source appears" decision; the COM copy lives in a sibling bundled plugin and
plugins must not cross-import each other.
"""

from __future__ import annotations

import asyncio
import secrets
from dataclasses import dataclass, field
from datetime import UTC, datetime


def new_job_id() -> str:
    """8-char URL-safe random id. Short enough to be pasteable; long enough
    to avoid collision within a single process's imports."""
    return secrets.token_urlsafe(6)


def _iso_now() -> str:
    return datetime.now(UTC).isoformat()


@dataclass
class JobState:
    """Live state of one import run. Mutated by the importer as it works.

    Pure data — no behavior methods that touch the filesystem or the
    registry. ``to_public_dict`` is how the HTTP layer returns a stable
    snapshot to the client.
    """

    job_id: str
    state: str = "pending"  # pending | running | completed | failed | cancelled
    started_at: str = ""
    finished_at: str = ""

    # Request parameters (echoed back so callers know what they kicked off).
    category: str = ""

    # Chat conversation that initiated this job, captured from the agent
    # contextvar at tool-call time. When set, the plugin posts a follow-up
    # message here on terminal state. Empty when started from a non-chat
    # path (REST, CLI) — the follow-up hook becomes a no-op.
    origin_conversation_id: str = ""

    # Counters — updated live by the importer.
    emails_total: int = 0
    emails_processed: int = 0  # imported + skipped + errored
    emails_imported: int = 0
    emails_skipped: int = 0

    # Current activity — for "Processing: <folder> / <subject>" UX.
    current_folder: str = ""
    current_subject: str = ""

    # Error / completion shape.
    errors: list[dict] = field(default_factory=list)
    error: str = ""  # fatal error that aborted the whole run
    summary: dict = field(default_factory=dict)

    # Cooperative cancellation flag checked by the importer between emails.
    cancel_requested: bool = False

    # Work-queue job id when this import was enqueued durably. The panel's
    # read routes use it to REFRESH this in-memory JobState from the SHARED
    # SQLite work-queue row. This is load-bearing under multiplexed
    # deployment (``start-all`` → web + worker + scheduler processes): the
    # worker process drains the job + marks ITS OWN JobRegistry copy
    # completed, while the web process serves /progress from a DIFFERENT
    # copy that never gets the mark_* calls. Without this bridge the panel
    # shows "pending" forever even though the import finished.
    wq_job_id: int | None = None

    # ── mutations (called from importer) ─────────────────────────────

    def mark_running(self) -> None:
        self.state = "running"
        if not self.started_at:
            self.started_at = _iso_now()

    def mark_completed(self, summary: dict) -> None:
        self.state = "completed"
        self.finished_at = _iso_now()
        self.summary = summary

    def mark_failed(self, message: str, summary: dict | None = None) -> None:
        self.state = "failed"
        self.finished_at = _iso_now()
        self.error = message
        if summary is not None:
            self.summary = summary

    def mark_cancelled(self, summary: dict | None = None) -> None:
        self.state = "cancelled"
        self.finished_at = _iso_now()
        if summary is not None:
            self.summary = summary

    def set_current(self, folder: str, subject: str) -> None:
        self.current_folder = folder
        self.current_subject = subject

    def inc_imported(self) -> None:
        self.emails_imported += 1
        self.emails_processed += 1

    def inc_skipped(self) -> None:
        self.emails_skipped += 1
        self.emails_processed += 1

    def record_error(self, entry: dict) -> None:
        self.errors.append(entry)
        self.emails_processed += 1

    def hydrate_from_wq(self, *, status: str, result: object, error: str = "") -> bool:
        """Refresh this in-memory JobState from a SHARED work-queue row.

        The cross-process bridge: under multiplexed deployment the import
        runs in the worker process; this web-process copy never receives the
        importer's mark_* calls. We read the worker's outcome from the shared
        SQLite work-queue row instead.

        Only TERMINAL work-queue states mutate this job:
          - ``completed`` → hydrate counters from the summary dict + mark done.
          - ``dead_letter`` → mark failed (terminal failure after retries).
        Transient ``failed`` between retries is NOT terminal and is ignored.
        A ``running`` row promotes a still-``pending`` local job so the panel
        shows motion. Returns True when the local state actually changed.
        """
        if self.state in {"completed", "failed", "cancelled"}:
            return False  # already terminal locally — nothing to refresh
        if status == "completed":
            summary = result if isinstance(result, dict) else {}
            # Single-account result has top-level emails_imported/skipped;
            # the multi-account aggregate nests them under "totals".
            totals = summary.get("totals")
            totals = totals if isinstance(totals, dict) else {}
            self.emails_imported = int(
                summary.get("emails_imported", totals.get("imported", 0)) or 0
            )
            self.emails_skipped = int(
                summary.get("emails_skipped", totals.get("skipped", 0)) or 0
            )
            errs = summary.get("errors")
            self.errors = list(errs) if isinstance(errs, list) else []
            self.emails_processed = (
                self.emails_imported + self.emails_skipped + len(self.errors)
            )
            if self.emails_total <= 0:
                self.emails_total = self.emails_processed
            self.mark_completed(summary)
            return True
        if status == "dead_letter":
            self.mark_failed(
                error or "Import failed after retries.",
                result if isinstance(result, dict) else None,
            )
            return True
        if status == "running" and self.state == "pending":
            self.mark_running()
            return True
        return False

    # ── read shape (for HTTP responses) ──────────────────────────────

    def to_public_dict(self) -> dict:
        elapsed = _elapsed_seconds(self.started_at, self.finished_at)
        eta = _estimate_eta(
            emails_total=self.emails_total,
            emails_processed=self.emails_processed,
            elapsed_s=elapsed,
            running=(self.state == "running"),
        )
        ratio = (
            self.emails_processed / self.emails_total
            if self.emails_total > 0
            else 0.0
        )
        return {
            "job_id": self.job_id,
            "state": self.state,
            "started_at": self.started_at,
            "finished_at": self.finished_at,
            "elapsed_s": round(elapsed, 2),
            "eta_s": eta,
            "progress_ratio": round(ratio, 4),
            "category": self.category,
            "emails_total": self.emails_total,
            "emails_processed": self.emails_processed,
            "emails_imported": self.emails_imported,
            "emails_skipped": self.emails_skipped,
            "errors_count": len(self.errors),
            # Only expose the first few errors to keep the response small;
            # the full list lives in the completed summary.
            "errors": self.errors[:5],
            "current_folder": self.current_folder,
            "current_subject": self.current_subject,
            "error": self.error,
            "summary": self.summary if self.state in {"completed", "failed", "cancelled"} else {},
            "cancel_requested": self.cancel_requested,
            "wq_job_id": self.wq_job_id,
        }


def _elapsed_seconds(started_at: str, finished_at: str) -> float:
    """Seconds between start and now (or finish, if the job ended)."""
    if not started_at:
        return 0.0
    try:
        start = datetime.fromisoformat(started_at)
    except ValueError:
        return 0.0
    end: datetime
    if finished_at:
        try:
            end = datetime.fromisoformat(finished_at)
        except ValueError:
            end = datetime.now(UTC)
    else:
        end = datetime.now(UTC)
    return max(0.0, (end - start).total_seconds())


def _estimate_eta(
    *,
    emails_total: int,
    emails_processed: int,
    elapsed_s: float,
    running: bool,
) -> float | None:
    """Best-effort ETA in seconds. None when we can't estimate honestly.

    Honest ETA rules:
      - Not running → None (no forward motion)
      - emails_total unknown or 0 → None (we don't know the denominator)
      - emails_processed == 0 → None (no data point to extrapolate from)
      - emails_processed >= emails_total → 0 (we're done or done-ish)
    """
    if not running or emails_total <= 0 or emails_processed <= 0:
        return None
    if emails_processed >= emails_total:
        return 0.0
    rate = emails_processed / elapsed_s if elapsed_s > 0 else 0.0
    if rate <= 0:
        return None
    remaining = emails_total - emails_processed
    return round(remaining / rate, 2)


class JobRegistry:
    """Per-process store of running + finished jobs.

    Bounded history: retains at most ``history_limit`` finished jobs,
    oldest evicted first. Running jobs are never evicted.
    """

    def __init__(self, *, history_limit: int = 20) -> None:
        self._jobs: dict[str, JobState] = {}
        self._order: list[str] = []  # insertion order for eviction
        self._lock = asyncio.Lock()
        self._history_limit = history_limit

    async def create(
        self,
        *,
        category: str,
        job_id: str | None = None,
        origin_conversation_id: str = "",
    ) -> JobState:
        """Register a new JobState. With an explicit ``job_id`` the call is
        idempotent — if that id already exists (e.g. the work-queue handler
        re-runs while the enqueue-time JobState is still present) the
        existing one is returned unchanged rather than double-appended."""
        job = JobState(
            job_id=job_id or new_job_id(),
            category=category,
            origin_conversation_id=origin_conversation_id,
        )
        async with self._lock:
            existing = self._jobs.get(job.job_id)
            if existing is not None:
                return existing
            self._jobs[job.job_id] = job
            self._order.append(job.job_id)
            self._evict_old()
        return job

    async def get(self, job_id: str) -> JobState | None:
        async with self._lock:
            return self._jobs.get(job_id)

    async def list_recent(self, limit: int = 20) -> list[JobState]:
        async with self._lock:
            # Reverse so newest-first.
            ids = list(reversed(self._order))[:limit]
            return [self._jobs[jid] for jid in ids if jid in self._jobs]

    async def request_cancel(self, job_id: str) -> bool:
        async with self._lock:
            job = self._jobs.get(job_id)
            if job is None:
                return False
            if job.state in {"completed", "failed", "cancelled"}:
                return False
            job.cancel_requested = True
            return True

    def _evict_old(self) -> None:
        """Drop the oldest finished jobs once history exceeds the limit.

        Running jobs never get evicted — they're by definition in-progress.
        """
        if len(self._order) <= self._history_limit:
            return
        overflow = len(self._order) - self._history_limit
        evicted = 0
        new_order: list[str] = []
        for jid in self._order:
            job = self._jobs.get(jid)
            if (
                evicted < overflow
                and job is not None
                and job.state in {"completed", "failed", "cancelled"}
            ):
                self._jobs.pop(jid, None)
                evicted += 1
                continue
            new_order.append(jid)
        self._order = new_order
