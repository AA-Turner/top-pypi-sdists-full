"""Integration-gap detector (Rule 21, bots A2, 2026-09-02).

A tool that refuses because its integration is not connected returns the
structured ``not_connected:<integration>`` result (``ToolExecutor
._not_connected``), which ``classify_tool_result`` stamps on the decision
row as ``error_type``. That is the evidence: every time the agent NEEDED
email and could not use it is a row. This detector tallies those rows over
a window, and when one integration was needed more than ``min_attempts``
times it writes ONE proposal per integration to the ``/proposals`` inbox.

What approve does: acknowledge. Connecting is the user's move, in
Settings, with their own credentials (Rule 7) — no route can do it for
them, and a card claiming otherwise would be the fabricated capability
Rule 16 forbids. The proposal's payload carries the settings anchor so the
card can deep-link straight to the form.

Strategy (window, threshold, cadence, flood cap, per-integration labels
and anchors) lives in ``_meta/integration-gap-detect/config/detect.yaml``;
this module is the engine.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from agntspace.automation.capability_proposals import (
    get_proposal,
    list_pending,
    reject_proposal,
    stable_proposal_id,
    write_proposal,
)

log = logging.getLogger(__name__)

_KIND = "integration-gap"

_NOT_CONNECTED_PREFIX = "not_connected"  # arch:deterministic — the error_type stamp classify_tool_result emits
_RATIONALE_TOOL = re.compile(r"^Tool (\S+) ")  # arch:deterministic — parses our own decision-log rationale format


@dataclass
class IntegrationGapFinding:
    integration: str
    attempts: int
    tools: dict[str, int]
    last_seen: str
    window_days: int

    @property
    def target(self) -> str:
        return self.integration


def tally_gaps(rows: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Pure: decision rows → ``{integration: {attempts, tools, last_seen}}``.
    Only rows whose ``error_type`` carries the not-connected stamp count; a
    stamp with no integration suffix lands under ``unknown``."""
    out: dict[str, dict[str, Any]] = {}
    for row in rows:
        et = str(row.get("error_type") or "")
        if not et.startswith(_NOT_CONNECTED_PREFIX):
            continue
        integration = et.split(":", 1)[1].strip() if ":" in et else "unknown"
        integration = integration or "unknown"
        entry = out.setdefault(integration, {"attempts": 0, "tools": {}, "last_seen": ""})
        entry["attempts"] += 1
        tool = str(row.get("target") or "")
        if not tool:
            # The main agent's `tool` rows carry no target; the name rides in the
            # rationale ("Tool read_inbox failed (…)") the same logger wrote.
            m = _RATIONALE_TOOL.match(str(row.get("rationale") or ""))
            tool = m.group(1) if m else "?"
        entry["tools"][tool] = entry["tools"].get(tool, 0) + 1
        stamp = str(row.get("timestamp") or row.get("created_at") or "")
        if stamp > entry["last_seen"]:
            entry["last_seen"] = stamp
    return out


class IntegrationGapDetector:
    """Heartbeat-driven. Construct at boot, inject ``_decisions`` (the
    DecisionLogger) and ``_activity`` post-hoc, call ``detect_and_propose``
    on the YAML cadence. Stateless between runs."""

    def __init__(self, vault_dir: Path, *, config: dict | None = None):
        self._vault_dir = Path(vault_dir)
        self._config = dict(config or {})
        self._decisions = None
        self._activity = None

    @property
    def enabled(self) -> bool:
        return bool(self._config.get("enabled", True))

    @property
    def cadence_hours(self) -> int:
        return int(self._config.get("cadence_hours", 24))

    @property
    def window_days(self) -> int:
        return int(self._config.get("window_days", 7))

    @property
    def min_attempts(self) -> int:
        return int(self._config.get("min_attempts", 2))

    @property
    def max_proposals(self) -> int:
        return int(self._config.get("max_proposals", 5))

    @property
    def scan_limit(self) -> int:
        return int(self._config.get("scan_limit", 2000))

    @property
    def action_types(self) -> list[str]:
        raw = self._config.get("action_types")
        if isinstance(raw, list) and raw:
            return [str(a) for a in raw if str(a).strip()]
        return ["tool_call", "tool", "skill_invoke"]

    @property
    def skip_if_pending(self) -> bool:
        return bool(self._config.get("skip_if_pending", True))

    def integration_meta(self, integration: str) -> dict[str, str]:
        known = self._config.get("integrations") or {}
        meta = dict(known.get(integration) or {}) if isinstance(known, dict) else {}
        meta.setdefault("label", integration.replace("_", " ").title())
        meta.setdefault("settings_anchor", f"settings-{integration}")
        return meta

    async def detect_and_propose(self) -> dict[str, Any]:
        """One-shot scan. Structured report; never raises."""
        empty = {"findings": 0, "proposals_written": 0, "skipped_dedup": 0}
        if not self.enabled:
            return {"skipped": "disabled", **empty}
        if self._decisions is None:
            return {"skipped": "no_decisions", **empty}

        since = (datetime.now(UTC) - timedelta(days=self.window_days)).isoformat()
        rows: list[dict[str, Any]] = []
        for action_type in self.action_types:
            try:
                rows.extend(await self._decisions.query(
                    action_type=action_type, since=since, limit=self.scan_limit,
                ))
            except Exception:
                log.debug("integration-gap: decision query failed (%s)", action_type, exc_info=True)
        tally = tally_gaps(rows)
        findings = [
            IntegrationGapFinding(
                integration=name, attempts=data["attempts"], tools=dict(data["tools"]),
                last_seen=data["last_seen"], window_days=self.window_days,
            )
            for name, data in tally.items()
            if data["attempts"] >= self.min_attempts
        ]
        findings.sort(key=lambda f: (-f.attempts, f.integration))
        if not findings:
            return {**empty, "scanned": len(rows)}

        pending_ids: set[str] = set()
        if self.skip_if_pending:
            try:
                pending_ids = {p.proposal_id for p in list_pending(self._vault_dir, _KIND)}
            except Exception:
                pending_ids = set()

        written = 0
        skipped = 0
        for finding in findings[: self.max_proposals]:
            if stable_proposal_id(_KIND, finding.target) in pending_ids:
                skipped += 1
                continue
            meta = self.integration_meta(finding.integration)
            tools_desc = ", ".join(f"{t} ×{n}" for t, n in sorted(finding.tools.items(), key=lambda kv: -kv[1]))
            proposal, err = write_proposal(
                self._vault_dir, _KIND,
                target=finding.target,
                title=f"Connect {meta['label']} — the agent needed it {finding.attempts} times in {finding.window_days} days",
                description=(
                    f"{finding.attempts} tool calls refused because {meta['label']} is not connected "
                    f"({tools_desc}). The agent answered without it each time and said so; it did not guess."
                ),
                rationale=(
                    "A capability the agent keeps needing and cannot use is a gap the user should decide on "
                    "— connect it in Settings, or keep going without it. Approve only acknowledges."
                ),
                proposed_by="integration-gap-detector",
                payload={
                    "integration": finding.integration,
                    "label": meta["label"],
                    "settings_anchor": meta["settings_anchor"],
                    "attempts": finding.attempts,
                    "tools": finding.tools,
                    "last_seen": finding.last_seen,
                    "window_days": finding.window_days,
                },
            )
            if proposal is None:
                log.debug("integration-gap: write failed for %s: %s", finding.integration, err)
                continue
            written += 1
            if self._activity is not None:
                try:
                    self._activity.log(
                        "agent", "integration_gap_proposed",
                        f"Proposed connecting {meta['label']} ({finding.attempts} refused calls)",
                        {"integration": finding.integration, "attempts": finding.attempts,
                         "proposal_id": proposal.proposal_id},
                        importance="medium",
                    )
                except Exception:
                    log.debug("integration-gap: activity log failed", exc_info=True)
        return {"findings": len(findings), "proposals_written": written, "skipped_dedup": skipped,
                "scanned": len(rows)}


def approve_integration_gap_proposal(vault_dir: Path, proposal_id: str) -> tuple[bool, str, dict[str, Any]]:
    """Acknowledge: consume the proposal and hand back what the card needs to
    deep-link. Connects NOTHING (Rule 16 — the connect form is the user's,
    with their credentials)."""
    proposal = get_proposal(vault_dir, _KIND, proposal_id)
    if proposal is None:
        return False, "not_found", {}
    details = {
        "integration": proposal.payload.get("integration", proposal.target),
        "label": proposal.payload.get("label", proposal.target),
        "settings_anchor": proposal.payload.get("settings_anchor", f"settings-{proposal.target}"),
        "attempts": proposal.payload.get("attempts", 0),
    }
    if not reject_proposal(vault_dir, _KIND, proposal_id):
        return False, "not_found", details
    return True, "acknowledged", details
