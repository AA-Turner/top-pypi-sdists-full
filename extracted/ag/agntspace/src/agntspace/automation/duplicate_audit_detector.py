"""Rule-21 detector: unresolved duplicate-transaction groups → ONE proposal.

Eyes: the same pure audit engine the /finance/duplicates page runs
(``finance/duplicate_audit.py`` — shared path, Rule 25: the count the card
quotes and the count the page shows cannot disagree). Mouth: a single
flood-capped summary proposal (kind ``finance-duplicate``, stable target
``ledger``) deep-linking to the review surface. Action: the OWNER resolves
or suppresses groups on that page — approving the card only acknowledges it
(Rule 16: the card must never claim a repair this route does not perform).

Self-retiring: when every group is resolved or suppressed, the pending card
is withdrawn on the next scan. Config: ``_meta/finance-duplicate-detect/
config/detect.yaml`` (Rule 12); verdict strategy lives with the ingest-time
dedup rules in the transaction-audit skill's ``audit.yaml``.
"""

from __future__ import annotations

import logging
from pathlib import Path

from agntspace.automation.capability_proposals import (
    get_proposal,
    list_pending,
    reject_proposal,
    stable_proposal_id,
    write_proposal,
)
from agntspace.finance.duplicate_audit import (
    run_duplicate_audit,
    unread_document_members,
    unresolved_summary,
)

log = logging.getLogger(__name__)

_KIND = "finance-duplicate"
_TARGET = "ledger"  # one summary card, stable id — never per-group flooding


class DuplicateAuditDetector:
    def __init__(
        self,
        vault_dir: Path,
        *,
        skills,
        ledger,
        config: dict | None = None,
    ) -> None:
        self._vault_dir = Path(vault_dir)
        self._skills = skills
        self._ledger = ledger
        self._config = config or {}
        self._activity = None  # set by main.py wiring
        # Set by main.py: the optical check reads receipt images through the
        # work queue (one vision call per image, retried on failure).
        self._work_queue = None
        # Set by main.py: re-runs the arrival-time duplicate rules on rows
        # that carry their labels, so a corrected rule clears its old labels.
        self._receipt_ingest = None

    @property
    def enabled(self) -> bool:
        return bool(self._config.get("enabled", True))

    @property
    def cadence_hours(self) -> float:
        return float(self._config.get("cadence_hours", 24))

    @property
    def min_groups(self) -> int:
        return int(self._config.get("min_groups", 1))

    def _audit_cfg(self) -> dict:
        if self._skills is None:
            return {}
        try:
            full = self._skills.load_skill_config_file("transaction-audit", "audit.yaml") or {}
            block = full.get("duplicate_audit")
            return block if isinstance(block, dict) else {}
        except Exception:  # pragma: no cover — broken YAML degrades to engine defaults
            return {}

    async def _queue_image_reads(self, result, suppressed: set[str], cfg: dict) -> int:
        """Queue optical reads for document groups not read yet, bounded per
        run by ``optical.max_reads_per_cycle``. The verdicts change on the
        next run once the reads are stored."""
        if self._work_queue is None:
            return 0
        optical = cfg.get("optical") or {}
        limit = int(optical.get("max_reads_per_cycle") or 0)
        if limit <= 0:
            return 0
        queued = 0
        for txn_id in unread_document_members(result, suppressed, limit=limit):
            if await self._work_queue.enqueue("finance_identity_read", {"txn_id": txn_id, "force": False}) is not None:
                queued += 1
        return queued

    async def detect_and_propose(self) -> dict:
        """Scan the verified ledger; file/refresh/withdraw the summary card.

        Never raises — the heartbeat treats any exception as a skipped cycle.
        """
        report: dict = {
            "groups_unresolved": 0,
            "surplus": "0",
            "proposals_written": 0,
            "skipped_unchanged": 0,
            "retired": 0,
        }
        if not self.enabled:
            report["disabled"] = True
            return report
        if getattr(self._ledger, "privacy_withheld", False) is True:
            # No scan, proposal or retirement may be inferred from withheld rows.
            return {"skipped": "strictly_private", "proposals_written": 0}
        if self._ledger is None:
            report["error"] = "ledger_unavailable"
            return report
        try:
            if self._receipt_ingest is not None:
                report["arrival_labels"] = await self._receipt_ingest.recheck_duplicate_flags()
            cfg = self._audit_cfg()
            result = await run_duplicate_audit(self._ledger, cfg)
            suppressed = {
                s["group_key"] for s in await self._ledger.list_duplicate_suppressions()
            }
            report["image_reads_queued"] = await self._queue_image_reads(
                result, suppressed, cfg,
            )
            summary = unresolved_summary(result, suppressed)
            report["groups_unresolved"] = summary["groups"]
            report["surplus"] = summary["surplus"]

            proposal_id = stable_proposal_id(_KIND, _TARGET)
            existing = get_proposal(self._vault_dir, _KIND, proposal_id)

            if summary["groups"] < self.min_groups:
                # Self-retire: the finding no longer exists, so the card
                # must not keep asking (price-staleness precedent).
                if existing is not None and reject_proposal(self._vault_dir, _KIND, proposal_id):
                    report["retired"] = 1
                return report

            if existing is not None and (existing.payload or {}).get("groups") == summary["groups"] and (
                existing.payload or {}
            ).get("surplus") == summary["surplus"]:
                # Same finding as the pending card — rewriting would only
                # bump created_at and make an old card look fresh.
                report["skipped_unchanged"] = 1
                return report

            by_verdict = summary["by_verdict"]
            parts = [
                f"{n} {v.replace('_', ' ')}" for v, n in sorted(by_verdict.items())
            ]
            proposal, err = write_proposal(
                self._vault_dir,
                _KIND,
                target=_TARGET,
                title=f"{summary['groups']} duplicate transaction group(s) await review",
                description=(
                    f"The duplicate audit found {summary['groups']} unresolved group(s) "
                    f"({', '.join(parts)}) — up to {summary['surplus']} in over-counted "
                    "spending if all are true duplicates. Review each group's evidence "
                    "at /finance/duplicates; nothing is archived without your click."
                ),
                rationale=(
                    "Duplicate rows inflate period totals and budgets. The audit "
                    "adjudicates by receipt number, line-item identity, and date "
                    "corroboration — but archiving is always the owner's act."
                ),
                proposed_by="duplicate-audit-detector",
                payload={
                    "groups": summary["groups"],
                    "surplus": summary["surplus"],
                    "by_verdict": by_verdict,
                    "empty_date_rows": summary["empty_date_rows"],
                },
            )
            if proposal is not None:
                report["proposals_written"] = 1
                self._emit_activity(summary)
            elif err:
                report["error"] = err
        except Exception:
            log.exception("Duplicate-audit detector scan failed")
            report["error"] = "scan_failed"
        return report

    def _emit_activity(self, summary: dict) -> None:
        if self._activity is None:
            return
        try:
            self._activity.log(
                category="agent",
                action="finance_duplicate_proposed",
                summary=(
                    f"Flagged {summary['groups']} duplicate transaction group(s) "
                    f"(≤{summary['surplus']} over-counted) for review"
                ),
                details=summary,
                importance="medium",
            )
        except Exception:  # pragma: no cover — activity is best-effort
            log.debug("activity emit failed", exc_info=True)


def acknowledge_finance_duplicate_proposal(
    vault_dir: Path, proposal_id: str
) -> tuple[bool, str]:
    """Approve = acknowledge only (Rule 16 — no claimed repair): consume the
    card. The real actions live on /finance/duplicates; the detector re-files
    only while unresolved groups remain."""
    existing = get_proposal(vault_dir, _KIND, proposal_id)
    if existing is None:
        return False, "proposal_not_found"
    if not reject_proposal(vault_dir, _KIND, proposal_id):
        return False, "could_not_consume"
    return True, "acknowledged"


def list_finance_duplicate_proposals(vault_dir: Path) -> list:
    return list_pending(vault_dir, _KIND)
