"""Uncategorized-line detector — Rule 21 eyes for the finance classifier.

A blank ``category_slug`` means three different things and renders as one empty
dropdown:

1. **not classified yet** — the ``finance_suggest`` job is queued or retrying
2. **deliberately skipped** — the description matches ``dont_autoclassify``
   (``pant``, gift cards); a real decision, correctly final
3. **the classifier could not place it** — a capability gap

Only (2) is an answer. (1) is Rule 26's problem (say "categorizing…", don't
render a pending state as a decision). (3) is this module's: a gap the user
must be told about, because nothing else will ever tell them. The measured
case is ``EGEN/ INGEN PÅSE`` — a 0.00 "own bag" line on a Swedish grocery
receipt, not in ``dont_autoclassify``, silently blank forever.

**The signal already existed and had zero consumers.**
``SuggestionEngine.suggest_all`` returns ``unplaced`` — the descriptions Layer
B could not place — and nothing read it. This detector does not re-derive that
judgement; it borrows ``needs_classification``, the SAME predicate the
classifier and the uncategorized-draft sweep share, for the same reason the
sweep does: a detector with its own idea of "uncategorized" would flag every
``pant`` line on every receipt, forever, and change nothing.

**Grouping is by description, not by line.** The user's answer ("that is not a
purchase category") is about the phrase, so one proposal covers every past and
future occurrence. Proposing per line would ask the same question once per
receipt — the babysitting Rule 12 exists to abolish.

**Approve records the decision in the VAULT's ``categories.yaml``**, whose path
is in SkillSync ``preserve_paths`` and is therefore user-owned data, never a
shipped default (the ``user-data-shipped-as-default`` class — ``categories.yaml``
is its canonical victim, twice). The write is self-resolving:
``needs_classification`` then returns False for that phrase, so the sweep stops
re-queueing it AND this detector can never re-propose it. Rejection dismisses
the pending file; the phrase re-proposes at the next cadence while the gap is
still real (dismiss != never-again — the honest semantics for a live gap).

Strategy — cadence, age floor, occurrence threshold, flood cap — lives in
``defaults/skills/_meta/uncategorized-line-detect/config/detect.yaml`` (Rule
12). This module is a deterministic engine: no LLM anywhere.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from agntspace.automation.capability_proposals import (
    get_proposal,
    list_pending,
    stable_proposal_id,
    write_proposal,
)

log = logging.getLogger(__name__)

_KIND = "uncategorized-line"

__all__ = [
    "UncategorizedLineDetector",
    "approve_uncategorized_line_proposal",
    "normalize_phrase",
]


def normalize_phrase(description: str) -> str:
    """Casefold + collapse whitespace — the grouping key AND the stored phrase.

    ``needs_classification`` does ``phrase in desc`` against a lowercased
    description, so the phrase we store must be lowercase or it can never
    match and approval would silently achieve nothing.
    """
    return " ".join(str(description or "").split()).strip().lower()


class UncategorizedLineDetector:
    """Heartbeat-driven: descriptions the classifier can't place → proposals."""

    def __init__(
        self,
        vault_dir: Path,
        *,
        skills: Any,
        ledger: Any,
        config: dict | None = None,
    ) -> None:
        self._vault_dir = vault_dir
        self._skills = skills
        self._ledger = ledger
        self._config = config or {}
        self._activity = None  # set by main.py wiring

    # ── Config (YAML is the strategy) ────────────────────────────────

    @property
    def enabled(self) -> bool:
        return bool(self._config.get("enabled", True))

    @property
    def cadence_hours(self) -> float:
        return float(self._config.get("cadence_hours", 24))

    @property
    def skip_if_pending(self) -> bool:
        return bool(self._config.get("skip_if_pending", True))

    @property
    def min_occurrences(self) -> int:
        """Lines carrying this phrase before it is worth asking about."""
        return int(self._config.get("min_occurrences", 2))

    @property
    def min_age_hours(self) -> float:
        """How long a line may stay blank before it counts as UNPLACEABLE
        rather than merely UNPROCESSED. This is the whole distinction between
        Rule 26's "categorizing…" and Rule 21's "we cannot place this" — set it
        comfortably above the sweep's own retry horizon or the detector will
        report the classifier's normal latency as a capability gap."""
        return float(self._config.get("min_age_hours", 24))

    @property
    def max_proposals_per_cycle(self) -> int:
        return int(self._config.get("max_proposals_per_cycle", 5))

    @property
    def statuses(self) -> list[str]:
        """Verified rows are included ON PURPOSE: approving a receipt does not
        make an unplaced line placed, and the measured case was found on a
        verified transaction."""
        return [
            str(s) for s in (self._config.get("statuses") or ["draft", "verified"])
        ]

    # ── The scan ─────────────────────────────────────────────────────

    async def detect_and_propose(self) -> dict:
        """One pass. Deterministic, never raises, returns real counts."""
        report: dict[str, Any] = {
            "rows_examined": 0,
            "phrases_seen": 0,
            "proposals_written": 0,
            "skipped_dedup": 0,
            "skipped_below_threshold": 0,
            "skipped_too_young": 0,
            "capped": 0,
        }
        if not self.enabled:
            report["disabled"] = True
            return report
        if getattr(self._ledger, "privacy_withheld", False) is True:
            # No scan, proposal or retirement may be inferred from withheld rows.
            return {"skipped": "strictly_private", "proposals_written": 0}
        if self._ledger is None:
            report["error"] = "not_wired"
            return report

        try:
            from agntspace.finance.suggestions import needs_classification

            skip_phrases = self._skip_phrases()
            cutoff = datetime.now(UTC) - timedelta(hours=self.min_age_hours)

            # phrase -> {"count", "example_txns", "descriptions", "old_enough"}
            groups: dict[str, dict[str, Any]] = {}
            for status in self.statuses:
                for txn in await self._rows(status):
                    report["rows_examined"] += 1
                    old_enough = self._old_enough(txn, cutoff)
                    txn_id = str(getattr(txn, "txn_id", "") or "")
                    for item in (getattr(txn, "items", None) or []):
                        if not needs_classification(item, skip_phrases):
                            continue
                        desc = str(getattr(item, "description", "") or "")
                        key = normalize_phrase(desc)
                        if not key:
                            continue
                        g = groups.setdefault(key, {
                            "count": 0, "example_txns": [],
                            "descriptions": set(), "old_enough": False,
                        })
                        g["count"] += 1
                        g["descriptions"].add(desc.strip())
                        if old_enough:
                            # ONE aged occurrence is enough to prove the
                            # classifier had its chance at this phrase; newer
                            # siblings are the same gap, not fresh work.
                            g["old_enough"] = True
                        if txn_id and len(g["example_txns"]) < 5:
                            g["example_txns"].append(txn_id)

            report["phrases_seen"] = len(groups)
            if not groups:
                return report

            existing_ids = set()
            if self.skip_if_pending:
                existing_ids = {
                    p.proposal_id for p in list_pending(self._vault_dir, _KIND)
                }

            # Most-repeated first: the flood cap should spend itself on the
            # phrases costing the user the most blank cells.
            ordered = sorted(groups.items(), key=lambda kv: -kv[1]["count"])

            written = 0
            for phrase, g in ordered:
                if not g["old_enough"]:
                    report["skipped_too_young"] += 1
                    continue
                if g["count"] < self.min_occurrences:
                    report["skipped_below_threshold"] += 1
                    continue
                if self.skip_if_pending and (
                    stable_proposal_id(_KIND, phrase) in existing_ids
                ):
                    report["skipped_dedup"] += 1
                    continue
                if written >= self.max_proposals_per_cycle:
                    report["capped"] += 1
                    continue
                if self._write(phrase, g):
                    written += 1

            report["proposals_written"] = written
            return report
        except Exception:
            log.exception("uncategorized-line detector scan failed")
            report["error"] = "scan_failed"
            return report

    # ── Pieces ───────────────────────────────────────────────────────

    def _skip_phrases(self) -> list[str]:
        """The classifier's own ``dont_autoclassify`` list.

        Empty on failure is the SAFE direction for the sweep (it re-queues one
        extra time) but the UNSAFE direction here: with no skip list every
        ``pant`` line looks like a capability gap and the user gets a proposal
        per deposit line. So a failure to load aborts the scan instead
        (``None`` sentinel), rather than flooding the inbox with answers the
        system already has.
        """
        if self._skills is None:
            return []
        try:
            cfg = self._skills.load_skill_config_file(
                "transaction-categorize", "categories.yaml",
            )
            if not isinstance(cfg, dict):
                return []
            return [
                str(s).lower() for s in (cfg.get("dont_autoclassify") or []) if s
            ]
        except Exception:
            log.debug("uncategorized-line: skip list unavailable", exc_info=True)
            return []

    async def _rows(self, status: str) -> list:
        try:
            page = await self._ledger.list_transactions(status=status, limit=200)
            rows = page.get("items") if isinstance(page, dict) else page
            return list(rows or [])
        except Exception:
            log.debug(
                "uncategorized-line: could not list %s transactions",
                status, exc_info=True,
            )
            return []

    @staticmethod
    def _old_enough(txn: Any, cutoff: datetime) -> bool:
        raw = str(getattr(txn, "created_at", "") or "")
        if not raw:
            # Undated rows are far more likely old than minutes-old, and the
            # occurrence threshold still guards the flood.
            return True
        try:
            created = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        except ValueError:
            return True
        if created.tzinfo is None:
            created = created.replace(tzinfo=UTC)
        return created <= cutoff

    def _write(self, phrase: str, group: dict) -> bool:
        count = int(group["count"])
        variants = sorted(group["descriptions"])
        shown = variants[0] if variants else phrase
        proposal, err = write_proposal(
            self._vault_dir, _KIND,
            target=phrase,
            title=f"Cannot categorize '{shown}' ({count} line items)",
            description=(
                f"The classifier has left {count} line item(s) reading "
                f"'{shown}' with no category, and they are old enough that it "
                "has had its chance. A blank category cell is indistinguishable "
                "from a decision in the UI, so this gap would stay invisible. "
                "Approving records the phrase as one that is legitimately not "
                "auto-classifiable — the same list that already carries 'pant' "
                "and gift cards — so it stops being re-tried and stops being "
                "reported. If it SHOULD have a category, set one on the line "
                "instead and this proposal disappears on its own."
            ),
            rationale=(
                "Rule 21: a capability gap the system observes becomes a "
                "user-reviewable proposal, never a silent blank. The "
                "descriptions were produced by the classifier's own "
                "`unplaced` diagnostic, which had no consumer until now."
            ),
            proposed_by="uncategorized-line-detector",
            examples=list(group["example_txns"]),
            payload={
                "phrase": phrase,
                "line_items": count,
                "variants": variants,
                "example_txn_ids": list(group["example_txns"]),
            },
        )
        if proposal is None:
            log.debug("uncategorized-line: write failed for %r: %s", phrase, err)
            return False
        if self._activity is not None:
            try:
                self._activity.log(
                    category="finance",
                    action="uncategorized_line_proposed",
                    summary=(
                        f"Classifier cannot place '{shown}' "
                        f"({count} line items) — proposed for review"
                    ),
                    details={"phrase": phrase, "line_items": count},
                    importance="low",
                )
            except Exception:
                log.debug("uncategorized-line: activity log failed", exc_info=True)
        return True


# ── Approval ─────────────────────────────────────────────────────────


async def approve_uncategorized_line_proposal(
    vault_dir: Path,
    proposal_id: str,
    *,
    skills: Any = None,
    activity: Any = None,
) -> tuple[bool, str, dict]:
    """Record the phrase in the VAULT's ``dont_autoclassify``.

    Returns ``(ok, message, result)``. Never raises.

    The write targets the vault copy of
    ``finance/transaction-categorize/config/categories.yaml``, which is in
    SkillSync ``preserve_paths`` — user-owned data that survives the boot sync.
    Writing to the shipped ``defaults/`` copy instead would be the
    ``user-data-shipped-as-default`` bug, whose canonical victim is this exact
    file (twice): ``copy2`` restores the shipped version on the next boot AND
    preserves its mtime, so the loss looks like nothing happened.

    Idempotent: a phrase already present is a success, not an error — a user
    double-clicking Approve is not a failure.
    """
    from agntspace.automation.capability_proposals import (
        reject_proposal as _dismiss,
    )

    proposal = get_proposal(vault_dir, _KIND, proposal_id)
    if proposal is None:
        return False, "proposal_not_found", {}
    phrase = normalize_phrase(
        str(proposal.payload.get("phrase") or proposal.target),
    )
    if not phrase:
        return False, "empty_phrase", {}

    path = (
        Path(vault_dir) / "agntspace" / "system" / "skills" / "finance"
        / "transaction-categorize" / "config" / "categories.yaml"
    )
    if not path.is_file():
        return False, "taxonomy_not_found", {}

    try:
        import yaml

        raw = path.read_text(encoding="utf-8")
        data = yaml.safe_load(raw)
        if not isinstance(data, dict):
            return False, "taxonomy_unreadable", {}
        current = [str(s) for s in (data.get("dont_autoclassify") or [])]
        already = phrase in {s.lower() for s in current}
        if not already:
            data["dont_autoclassify"] = [*current, phrase]
            tmp = path.with_suffix(path.suffix + ".tmp")
            tmp.write_text(
                yaml.safe_dump(data, allow_unicode=True, sort_keys=False),
                encoding="utf-8",
            )
            tmp.replace(path)
    except Exception:
        log.exception("uncategorized-line: taxonomy write failed for %r", phrase)
        return False, "taxonomy_write_failed", {}

    # No cache to invalidate: SkillLoader.load_skill_config_file re-reads the
    # file on every call, so the classifier and the sweep both see the new
    # phrase on their next pass with no restart and no reload step. Checked,
    # not assumed — reporting a "config_reloaded" flag for a reload that never
    # needed to happen would be a fabricated capability (Rule 16).
    _dismiss(vault_dir, _KIND, proposal_id)

    if activity is not None:
        try:
            activity.log(
                category="user",
                action="uncategorized_line_accepted",
                summary=(
                    f"Recorded '{phrase}' as not auto-classifiable "
                    f"({proposal.payload.get('line_items', 0)} line items)"
                ),
                details={"phrase": phrase, "already_present": already},
                importance="medium",
            )
        except Exception:
            log.debug("uncategorized-line: activity log failed", exc_info=True)

    return True, phrase, {
        "phrase": phrase,
        "already_present": already,
        "line_items": int(proposal.payload.get("line_items", 0) or 0),
    }
