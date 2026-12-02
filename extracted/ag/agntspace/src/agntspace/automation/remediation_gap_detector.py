"""Remediation-gap detector — the Rule 21 eyes for failures only code can fix.

Rule 26 makes every failure surface show a cause and concrete options. Some of
those options are honestly ``kind: code`` — "nothing in the pipeline can read a
.docx", "scanned PDFs need OCR". Rendering that on a card is necessary but not
sufficient: the user clears the card and the gap is gone from view while still
being entirely real. That is the silent-gap pattern Rule 21 forbids.

So this detector is the PUSH half of the loop. It replays recent ingest
failures through the same ``RemediationCatalog`` the UI renders from, groups
them by catalog rule, and files a ``remediation-gap`` proposal for any
code-kind gap that has recurred enough to be worth development time.

Two properties are load-bearing:

* **It reads the SAME catalog the surface reads.** A separate list of
  "known gaps" here would drift from what users are actually shown.
* **It counts distinct FILES, not failure events.** One unreadable file
  retried by the work queue twenty times is one gap, not twenty. Counting
  events would clear any threshold instantly and make the signal meaningless.

Strategy (thresholds, cadence, flood cap) lives in
``defaults/skills/_meta/failure-remediation/config/limits.yaml`` (Rule 12).
Deterministic engine: no LLM anywhere.
"""

from __future__ import annotations

import logging
from collections import defaultdict
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from agntspace.automation.capability_proposals import (
    list_pending,
    stable_proposal_id,
    write_proposal,
)

log = logging.getLogger(__name__)

_KIND = "remediation-gap"

# Decision rows worth replaying. Ingest is the surface wired to the catalog
# today; extending Rule 26 to another surface means adding its action_type
# here so its code-kind gaps reach the inbox too.
_ACTION_TYPES: tuple[str, ...] = ("ingest_file",)

# Deliberately NO default threshold table here (Rule 12). Every knob lives in
# limits.yaml. If that config is unreadable the detector reports itself
# unconfigured and does nothing, rather than filing proposals against numbers
# nobody chose — a silent fallback would make the inbox's contents depend on a
# table no user can see or tune.
_REQUIRED_KEYS: tuple[str, ...] = ("cadence_hours", "min_occurrences", "window_hours", "max_proposals_per_scan")  # arch:deterministic — schema contract naming which limits.yaml keys must exist; the VALUES are the strategy and live only in YAML


class RemediationGapDetector:
    """Heartbeat-driven scan: recurring code-kind failures → proposals.

    Exposes ``enabled`` / ``cadence_hours`` for the heartbeat's shared cadence
    gate, mirroring the sibling detectors.
    """

    def __init__(
        self,
        vault_dir: Path,
        *,
        catalog: Any,
        decisions: Any,
    ) -> None:
        self._vault_dir = Path(vault_dir)
        self._catalog = catalog
        self._decisions = decisions

    # ------------------------------------------------------------- config

    def _config(self) -> dict[str, Any]:
        """Read the detector block from limits.yaml. ``{}`` means unconfigured."""
        try:
            loaded = self._catalog.detector_config()
        except Exception:
            log.exception("remediation_gap: could not read detector config")
            return {}
        if not isinstance(loaded, dict):
            return {}
        missing = [k for k in _REQUIRED_KEYS if loaded.get(k) is None]
        if missing:
            log.warning(
                "remediation_gap: limits.yaml detector block is missing %s — "
                "staying disabled rather than inventing thresholds",
                ", ".join(missing),
            )
            return {}
        return dict(loaded)

    @property
    def enabled(self) -> bool:
        cfg = self._config()
        return bool(cfg) and bool(cfg.get("enabled", True))

    @property
    def cadence_hours(self) -> int:
        try:
            return max(1, int(self._config()["cadence_hours"]))
        except (KeyError, TypeError, ValueError):
            # Only reachable when unconfigured, in which case `enabled` is
            # already False and the heartbeat never asks. A long cadence is the
            # safe answer either way.
            return 24

    # --------------------------------------------------------------- scan

    async def detect_and_propose(self) -> dict[str, Any]:
        """Find recurring code-kind gaps and file proposals for them.

        Named for the heartbeat's shared detector contract — the tick calls
        ``detect_and_propose()`` and reads ``proposals_written`` /
        ``skipped_dedup`` off the result. Diverging from those names fails
        silently inside the tick's ``except``, so they are load-bearing.

        Returns a summary dict; never raises. Re-filing an existing proposal is
        a no-op by construction — ``stable_proposal_id`` keys on (kind, target)
        so the same gap overwrites its own slot instead of piling up.
        """
        empty = {
            "scanned": 0,
            "gaps": 0,
            "proposals_written": 0,
            "skipped_dedup": 0,
        }
        cfg = self._config()
        if not cfg:
            return {**empty, "skipped_reason": "unconfigured"}
        if not cfg.get("enabled", True):
            return {**empty, "skipped_reason": "disabled"}
        if self._decisions is None or self._catalog is None:
            return {**empty, "skipped_reason": "unavailable"}

        try:
            window_hours = int(cfg["window_hours"])
            min_occurrences = max(1, int(cfg["min_occurrences"]))
            max_per_scan = max(1, int(cfg["max_proposals_per_scan"]))
        except (KeyError, TypeError, ValueError):
            log.warning(
                "remediation_gap: limits.yaml thresholds are not numeric — "
                "skipping this scan rather than guessing",
            )
            return {**empty, "skipped_reason": "bad_config"}

        since = (datetime.now(UTC) - timedelta(hours=window_hours)).isoformat()
        rows = await self._collect(since)

        # rule_id -> {targets: set[str], sample: Remediation, examples: list}
        gaps: dict[str, dict[str, Any]] = defaultdict(
            lambda: {"targets": set(), "sample": None, "errors": []}
        )
        for row in rows:
            signal, error_text, target = _row_signal(row)
            if not signal and not error_text:
                continue
            try:
                result = self._catalog.explain(signal, error_text)
            except Exception:
                log.exception("remediation_gap: catalog lookup failed")
                continue
            if not result.needs_code_fix:
                continue
            entry = gaps[result.rule_id]
            # Distinct FILES, not events — the work queue retries, and a
            # per-event count would clear any threshold on one bad file.
            entry["targets"].add(target)
            if entry["sample"] is None:
                entry["sample"] = result
            if error_text and len(entry["errors"]) < 3:
                snippet = error_text.strip()[:160]
                if snippet not in entry["errors"]:
                    entry["errors"].append(snippet)

        # Highest-impact first, so the flood cap keeps the gaps that hurt most.
        ranked = sorted(
            (
                (rule_id, data)
                for rule_id, data in gaps.items()
                if len(data["targets"]) >= min_occurrences
            ),
            key=lambda item: len(item[1]["targets"]),
            reverse=True,
        )

        try:
            already = {p.target for p in list_pending(self._vault_dir, _KIND)}
        except Exception:
            already = set()

        proposed = 0
        refreshed = 0
        capped = 0
        for rule_id, data in ranked:
            if proposed >= max_per_scan:
                # Rule 20 — a silent cap reads as "that was everything".
                capped += 1
                continue
            if self._write(rule_id, data, already):
                proposed += 1
            else:
                refreshed += 1

        if capped:
            log.info(
                "remediation_gap: %d further gap(s) held back by the "
                "max_proposals_per_scan cap of %d — they re-propose next scan",
                capped,
                max_per_scan,
            )

        return {
            "scanned": len(rows),
            "gaps": len(ranked),
            "proposals_written": proposed,
            "skipped_dedup": refreshed,
            "withheld_by_cap": capped,
        }

    async def _collect(self, since: str) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for action_type in _ACTION_TYPES:
            try:
                rows = await self._decisions.query(
                    action_type=action_type, since=since, limit=1000,
                )
            except Exception:
                log.exception("remediation_gap: decision query failed for %s", action_type)
                continue
            out.extend(
                r
                for r in rows
                if (r.get("contract_result") or "") in ("failed", "skipped")
            )
        return out

    def _write(
        self, rule_id: str, data: dict[str, Any], already: set[str],
    ) -> bool:
        result = data["sample"]
        targets = sorted(data["targets"])
        code_remedies = [r for r in result.remedies if r.kind == "code"]
        headline = code_remedies[0].label if code_remedies else rule_id
        detail = code_remedies[0].detail if code_remedies else ""

        rationale_parts = [
            f"{len(targets)} distinct file(s) hit this in the scan window.",
            f"Cause shown to the user: {result.cause}",
        ]
        if detail:
            rationale_parts.append(f"What the fix involves: {detail}")
        if data["errors"]:
            rationale_parts.append("Observed errors: " + " | ".join(data["errors"]))
        if not result.matched:
            rationale_parts.append(
                "This failure matched no catalog rule — the first fix is to add "
                "one so users get real guidance instead of the generic fallback."
            )

        proposal, err = write_proposal(
            self._vault_dir,
            _KIND,
            target=rule_id,
            title=headline,
            description=(
                f"Repeated ingest failures ({len(targets)} files) whose only "
                f"real fix is a code change."
            ),
            rationale="\n\n".join(rationale_parts),
            proposed_by="remediation-gap-detector",
            examples=targets[:10],
            payload={
                "rule_id": rule_id,
                "affected_count": len(targets),
                "matched": result.matched,
                "cause": result.cause,
                "code_remedies": [r.as_dict() for r in code_remedies],
            },
        )
        if err:
            log.warning("remediation_gap: could not write proposal for %s: %s", rule_id, err)
            return False
        if proposal and proposal.target in already:
            # Refreshed an existing slot rather than opening a new one — real
            # work happened, but it is not a NEW proposal for the user.
            log.debug("remediation_gap: refreshed existing proposal for %s", rule_id)
            return False
        return True


def _row_signal(row: dict[str, Any]) -> tuple[str, str, str]:
    """Extract (signal, error_text, target) from a decision row."""
    details = row.get("details") or {}
    if not isinstance(details, dict):
        details = {}
    signal = str(details.get("reason") or details.get("skip_reason") or "")
    error_text = str(details.get("error") or details.get("error_type") or "")
    target = str(
        details.get("file")
        or details.get("filename")
        or row.get("action_target")
        or ""
    )
    return signal, error_text, target


__all__ = ["RemediationGapDetector", "stable_proposal_id"]
