"""Receipt drafts whose categorization never landed — found, and re-queued.

Ingest enqueues a durable ``finance_suggest`` job per draft. That job survives
restarts and LLM outages, which is Rule 10 working exactly as intended — but
it guarantees the job **runs**, not that it **achieved anything**. When the
classifier is broken at the moment it runs, the job completes, the queue
empties, and the draft keeps its blank categories forever with nothing
anywhere indicating a problem.

Measured on this vault: a receipt ingested 2026-08-04 17:22 had all 14 lines
uncategorized; the classifier fix landed at 19:39. The work queue read
``0 pending, 0 retrying, 0 dead_letter`` — every job had "succeeded". Running
the suggestion by hand placed all 14 with zero skipped reasons.

So this asks the question the queue cannot: not "did the job run" but "is the
work actually done".

**The predicate is borrowed, not reimplemented.** Whether a line still needs
classifying is decided by ``suggestions.needs_classification`` — the same
function the classifier itself uses. That is what keeps the sweep from
re-queueing forever the receipts whose only blanks are lines the classifier
deliberately skips: ``dont_autoclassify`` carries ``pant`` (Swedish bottle
deposit) and a normal grocery receipt has several, so a sweep with its own
idea of "uncategorized" would find work on almost every receipt, every cycle,
and change nothing each time.

Strategy — cadence, age floor, attempt bound, flood cap — lives in
``defaults/skills/finance/categorize-sweep/config/sweep.yaml`` (Rule 12). This
module is a deterministic engine; the LLM work happens inside the job it
enqueues, never here.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime, timedelta
from typing import Any

log = logging.getLogger(__name__)

__all__ = ["UncategorizedDraftSweep"]

_JOB_TYPE = "finance_suggest"


class UncategorizedDraftSweep:
    """Heartbeat-driven: drafts with unplaced lines get their job re-queued."""

    def __init__(
        self,
        *,
        ledger: Any,
        work_queue: Any,
        skills: Any = None,
        config: dict | None = None,
    ) -> None:
        self._ledger = ledger
        self._work_queue = work_queue
        self._skills = skills
        self._config = config or {}
        self._activity = None  # set by main.py wiring

    # ── Config (YAML is the strategy) ────────────────────────────────

    @property
    def enabled(self) -> bool:
        return bool(self._config.get("enabled", True))

    @property
    def cadence_hours(self) -> float:
        return float(self._config.get("cadence_hours", 6))

    @property
    def min_age_minutes(self) -> int:
        return int(self._config.get("min_age_minutes", 30))

    @property
    def max_attempts(self) -> int:
        return int(self._config.get("max_attempts", 4))

    @property
    def max_per_cycle(self) -> int:
        return int(self._config.get("max_per_cycle", 10))

    @property
    def statuses(self) -> list[str]:
        return [str(s) for s in (self._config.get("statuses") or ["draft"])]

    # ── Sweep ────────────────────────────────────────────────────────

    async def sweep(self, *, now: datetime | None = None) -> dict:
        """One pass. Never raises; returns a report with real counts."""
        report: dict[str, Any] = {
            "drafts_examined": 0,
            "requeued": 0,
            "skipped_complete": 0,
            "skipped_too_young": 0,
            "skipped_exhausted": 0,
            "capped": 0,
            "exhausted_drafts": [],
        }
        if not self.enabled:
            report["disabled"] = True
            return report
        if self._ledger is None or self._work_queue is None:
            report["error"] = "not_wired"
            return report

        try:
            from agntspace.finance.suggestions import needs_classification

            skip_phrases = self._skip_phrases()
            cutoff = (now or datetime.now(UTC)) - timedelta(
                minutes=self.min_age_minutes,
            )

            for status in self.statuses:
                for txn in await self._drafts(status):
                    report["drafts_examined"] += 1
                    txn_id = getattr(txn, "txn_id", "") or ""
                    if not txn_id:
                        continue

                    outstanding = sum(
                        1 for item in (getattr(txn, "items", None) or [])
                        if needs_classification(item, skip_phrases)
                    )
                    if outstanding == 0:
                        # Either everything is placed, or the only blanks are
                        # lines the classifier skips on purpose. Both are done.
                        report["skipped_complete"] += 1
                        continue

                    if not self._old_enough(txn, cutoff):
                        # Almost certainly still waiting on its own ingest job.
                        report["skipped_too_young"] += 1
                        continue

                    attempts = await self._attempts(txn_id)
                    if attempts >= self.max_attempts:
                        report["skipped_exhausted"] += 1
                        # Named, not merely counted: an exhausted draft is a
                        # fact the user can act on. A number alone is a loop
                        # nobody can see the end of.
                        report["exhausted_drafts"].append(
                            {"txn_id": txn_id, "outstanding": outstanding,
                             "attempts": attempts},
                        )
                        continue

                    if report["requeued"] >= self.max_per_cycle:
                        report["capped"] += 1
                        continue

                    if await self._requeue(txn_id, outstanding, attempts):
                        report["requeued"] += 1

            return report
        except Exception:
            log.exception("uncategorized-draft sweep failed")
            report["error"] = "sweep_failed"
            return report

    # ── Pieces ───────────────────────────────────────────────────────

    def _skip_phrases(self) -> list[str]:
        """The classifier's own `dont_autoclassify` list.

        An empty list on failure is the SAFE direction here: it makes the
        sweep consider more lines outstanding, so at worst a draft is
        re-queued once more than necessary — whereas inventing skip phrases
        would make it declare work finished that never happened.
        """
        if self._skills is None:
            return []
        try:
            cfg = self._skills.load_skill_config_file(
                "transaction-categorize", "categories.yaml",
            )
            if not isinstance(cfg, dict):
                return []
            return [str(s).lower() for s in (cfg.get("dont_autoclassify") or []) if s]
        except Exception:
            log.debug("sweep: taxonomy skip list unavailable", exc_info=True)
            return []

    async def _drafts(self, status: str) -> list:
        try:
            page = await self._ledger.list_transactions(
                status=status, limit=200,
            )
            rows = page.get("items") if isinstance(page, dict) else page
            return list(rows or [])
        except Exception:
            log.debug("sweep: could not list %s transactions", status, exc_info=True)
            return []

    @staticmethod
    def _old_enough(txn: Any, cutoff: datetime) -> bool:
        raw = str(getattr(txn, "created_at", "") or "")
        if not raw:
            # No timestamp: treat as old enough. A draft we cannot date is
            # more likely an old one than one created in the last half hour,
            # and the attempt bound still protects us either way.
            return True
        try:
            created = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        except ValueError:
            return True
        if created.tzinfo is None:
            created = created.replace(tzinfo=UTC)
        return created <= cutoff

    async def _attempts(self, txn_id: str) -> int:
        try:
            return int(await self._work_queue.count_jobs(
                _JOB_TYPE, {"draft_id": txn_id},
            ))
        except Exception:
            # Unknown attempt count means DO NOT re-queue: a runaway loop is
            # worse than a draft that waits for the next cycle.
            log.debug("sweep: attempt count failed for %s", txn_id, exc_info=True)
            return self.max_attempts

    async def _requeue(self, txn_id: str, outstanding: int, attempts: int) -> bool:
        try:
            await self._work_queue.enqueue(
                _JOB_TYPE, {"draft_id": txn_id}, deduplicate=True,
            )
        except Exception:
            log.exception("sweep: re-queue failed for %s", txn_id)
            return False
        if self._activity is not None:
            try:
                self._activity.log(
                    category="finance",
                    action="categorize_requeued",
                    summary=(
                        f"Re-queued categorization for draft {txn_id} "
                        f"({outstanding} line(s) still unplaced)"
                    ),
                    details={"txn_id": txn_id, "outstanding": outstanding,
                             "prior_attempts": attempts},
                    importance="low",
                )
            except Exception:
                log.debug("sweep: activity log failed", exc_info=True)
        return True
