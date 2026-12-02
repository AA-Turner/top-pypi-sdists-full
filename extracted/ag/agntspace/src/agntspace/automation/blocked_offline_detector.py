"""Rule 21 — routines that could not run because the computer was asleep or
off (bots B6 half 1, 2026-09-07).

The cron engine records every run it had to BLOCK after a gap — a scheduled
time that fell outside the catch-up window — in the ``blocked_runs`` ledger
(``automation/cron.py``). This detector reads that ledger over a window and
proposes ONE card per routine: how many runs were missed, when, and the three
remedies a person can act on (keep the computer awake at those hours, move
the schedule to hours it is on, run it on a second machine). Approve is
*Acknowledge* — nothing here can un-miss a run, and claiming otherwise would
be the fabricated capability Rule 16 forbids; the ledger rows are marked
seen so the same misses are not proposed twice.

Strategy in ``_meta/always-on/config/always_on.yaml`` (``blocked_offline``).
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

_KIND = "routine-blocked-offline"

_DEFAULTS: dict[str, Any] = {  # arch:deterministic — engine fallbacks for a missing YAML; always_on.yaml is the strategy
    "enabled": True,
    "cadence_hours": 24,
    "window_days": 7,
    "min_missed": 1,
    "max_proposals": 5,
    "skip_if_pending": True,
}


def _human_gap(seconds: float) -> str:
    seconds = max(0.0, float(seconds))
    if seconds < 3600:
        return f"{int(seconds // 60)} min"
    if seconds < 86400:
        return f"{seconds / 3600:.1f} h"
    return f"{seconds / 86400:.1f} days"


def summarize_blocked(rows: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Group ledger rows by job: count, missed slots, first/last scheduled
    time, the schedule, and the largest gap. Pure."""
    out: dict[str, dict[str, Any]] = {}
    for row in rows:
        name = str(row.get("job_name") or "")
        if not name:
            continue
        entry = out.setdefault(name, {
            "job_name": name, "runs": 0, "missed_slots": 0, "first": "", "last": "",
            "schedule": str(row.get("schedule") or ""), "max_gap_seconds": 0.0, "kinds": set(),
        })
        entry["runs"] += 1
        entry["missed_slots"] += max(1, int(row.get("missed_slots") or 1))
        when = str(row.get("scheduled_for") or "")
        if when and (not entry["first"] or when < entry["first"]):
            entry["first"] = when
        if when and when > entry["last"]:
            entry["last"] = when
        entry["max_gap_seconds"] = max(float(entry["max_gap_seconds"]), float(row.get("gap_seconds") or 0))
        entry["kinds"].add(str(row.get("gap_kind") or ""))
    for entry in out.values():
        entry["kinds"] = sorted(k for k in entry["kinds"] if k)
    return out


class BlockedOfflineDetector:
    """Heartbeat-driven: reads the cron ledger, writes proposals."""

    def __init__(self, vault_dir: Path, *, cron: Any = None, config: dict | None = None) -> None:
        self._vault_dir = Path(vault_dir)
        self._cron = cron
        self._config = {**_DEFAULTS, **dict(config or {})}
        self._activity: Any = None

    @property
    def enabled(self) -> bool:
        return bool(self._config.get("enabled", True))

    @property
    def cadence_hours(self) -> float:
        return float(self._config.get("cadence_hours", 24) or 24)

    @property
    def window_days(self) -> float:
        return max(0.1, float(self._config.get("window_days", 7) or 7))

    @property
    def min_missed(self) -> int:
        return max(1, int(self._config.get("min_missed", 1) or 1))

    @property
    def max_proposals(self) -> int:
        return max(1, int(self._config.get("max_proposals", 5) or 5))

    @property
    def skip_if_pending(self) -> bool:
        return bool(self._config.get("skip_if_pending", True))

    async def detect_and_propose(self) -> dict[str, Any]:
        """One-shot scan. Structured report; never raises."""
        empty = {"findings": 0, "proposals_written": 0, "skipped_dedup": 0}
        if not self.enabled:
            return {**empty, "skipped": "disabled"}
        if self._cron is None or not hasattr(self._cron, "list_blocked_runs"):
            return {**empty, "skipped": "no_cron"}
        since = (datetime.now(UTC) - timedelta(days=self.window_days)).isoformat()
        try:
            rows = await self._cron.list_blocked_runs(since=since, unseen_only=True)
        except Exception:  # noqa: BLE001
            log.debug("routine-blocked-offline: ledger unreadable", exc_info=True)
            return {**empty, "skipped": "ledger_error"}
        groups = [g for g in summarize_blocked(rows).values() if g["runs"] >= self.min_missed]
        pending_ids = {p.proposal_id for p in list_pending(self._vault_dir, _KIND)} if self.skip_if_pending else set()
        written = skipped = 0
        for group in sorted(groups, key=lambda g: (-g["missed_slots"], g["job_name"]))[: self.max_proposals]:
            name = group["job_name"]
            if stable_proposal_id(_KIND, name) in pending_ids:
                skipped += 1
                continue
            plural = "s" if group["runs"] != 1 else ""
            how = " and ".join(k for k in group["kinds"]) or "off"
            how_text = {"suspend": "asleep", "off": "off", "suspend and off": "asleep or off"}.get(how, "asleep or off")
            proposal, err = write_proposal(
                self._vault_dir, _KIND,
                target=name,
                title=f"{name} could not run {group['runs']} time{plural} — this computer was {how_text}",
                description=(
                    f"{group['runs']} scheduled run{plural} of {name} ({group['schedule'] or 'schedule unknown'}) fell more than the "
                    f"catch-up window behind while this computer was {how_text} (last missed: {group['last'] or 'unknown'}; "
                    f"longest gap {_human_gap(group['max_gap_seconds'])}). They were skipped rather than run at the wrong hour."
                ),
                rationale=(
                    "A routine only runs while this computer is awake. Nothing here can run it later on its own; "
                    "the choice is yours: keep the machine awake at those hours, move the schedule to hours it is on, "
                    "or run it on a second machine."
                ),
                proposed_by="blocked_offline_detector",
                payload={
                    "job_name": name, "runs": group["runs"], "missed_slots": group["missed_slots"],
                    "first_missed": group["first"], "last_missed": group["last"], "schedule": group["schedule"],
                    "gap_kinds": group["kinds"], "max_gap_seconds": group["max_gap_seconds"],
                    "routines_link": "/routines", "settings_anchor": "settings-computer",
                },
            )
            if proposal is None:
                log.debug("routine-blocked-offline: proposal for %s not written: %s", name, err)
                continue
            written += 1
            if self._activity is not None:
                try:
                    self._activity.log(
                        "system", "routine_blocked_offline_proposed",
                        f"{name} missed {group['runs']} scheduled run{plural} while this computer was {how_text} — review at /proposals",
                        {"proposal_id": proposal.proposal_id, "job_name": name, "runs": group["runs"], "missed_slots": group["missed_slots"]},
                        importance="medium",
                    )
                except Exception:  # noqa: BLE001
                    log.debug("routine-blocked-offline: activity emit failed", exc_info=True)
        return {"findings": len(groups), "proposals_written": written, "skipped_dedup": skipped}


async def approve_blocked_offline_proposal(vault_dir: Path, proposal_id: str, *, cron: Any = None) -> tuple[bool, str, dict[str, Any]]:
    """Acknowledge: mark that routine's ledger rows seen and remove the
    card. Nothing is re-run — saying so is the whole point."""
    from agntspace.automation.capability_proposals import reject_proposal

    proposal = get_proposal(vault_dir, _KIND, proposal_id)
    if proposal is None:
        return False, "not_found", {}
    marked = 0
    if cron is not None and hasattr(cron, "mark_blocked_seen"):
        try:
            marked = int(await cron.mark_blocked_seen(proposal.target))
        except Exception:  # noqa: BLE001
            log.debug("routine-blocked-offline: mark seen failed", exc_info=True)
    reject_proposal(vault_dir, _KIND, proposal_id)  # the on-disk removal; the verb the user pressed is Acknowledge
    return True, "acknowledged", {"job_name": proposal.target, "ledger_rows_marked": marked}
