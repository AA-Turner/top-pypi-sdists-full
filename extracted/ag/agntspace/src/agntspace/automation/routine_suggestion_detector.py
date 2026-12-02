"""Routine suggester (ARMS plan, Phase 4): a routine that suggests routines.

The heartbeat reads the user's manual actions from the activity log. When one
an agent could take over runs on a schedule-shaped cadence, it files a
``routine-suggestion`` proposal: most days at a steady time (daily), or the
same weekday in several different weeks (weekly). Approving one creates a
routine DRAFT (never a live schedule). Dismissing one remembers the action
and never suggests it again.

Strategy lives in ``_meta/routine-suggestion-detect/config/detect.yaml``: the
thresholds, the flood cap, the default agent and the only actions considered,
with the task each one's routine would carry. This module only counts.

The activity log keeps only its newest rows (about ten days on a busy
vault), so the detector keeps its own ledger: one entry per action per day
with the first time it happened, in
``agntspace/system/routine-suggestions/ledger.json``. Each scan adds to it,
so weekly evidence builds past the log's cutoff.
"""

from __future__ import annotations

import calendar
import json
import logging
import statistics
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

log = logging.getLogger(__name__)

_KIND = "routine-suggestion"


def store_dir(vault_dir: Path) -> Path:
    return Path(vault_dir) / "agntspace" / "system" / "routine-suggestions"


def _read_json(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=1, sort_keys=True), encoding="utf-8")
    tmp.replace(path)


def decided(vault_dir: Path) -> dict[str, str]:
    """Fingerprints the user has answered: ``drafted`` or ``dismissed``. A
    dismissal is the user's correction of a suggestion (Rule 27): the detector
    reads this back on every scan and never suggests that action again."""
    return {k: str(v) for k, v in _read_json(store_dir(vault_dir) / "decided.json").items()}


def record_decision(vault_dir: Path, fingerprint: str, verdict: str) -> None:
    data = decided(vault_dir)
    data[fingerprint] = verdict
    _write_json(store_dir(vault_dir) / "decided.json", data)


def fingerprint_of(action: str, path: str) -> tuple[str, str]:
    """``(fingerprint, target)``: the action plus the last path segment (a
    skill's name for skill_ran_manually), so two skills are two habits."""
    target = (path or "").rstrip("/").rsplit("/", 1)[-1] if path else ""
    return (f"{action}|{target}" if target else action), target


def find_cadence(days: dict[str, int], cfg: dict[str, Any], today: date) -> dict[str, Any] | None:
    """The schedule a habit follows, or None. ``days`` maps an ISO date to
    the minute of the day it first happened. Pure: everything it uses is in
    ``cfg`` (the YAML) and its arguments."""
    window = int(cfg.get("window_days", 56))
    seen = {date.fromisoformat(d): m for d, m in days.items() if today - date.fromisoformat(d) <= timedelta(days=window)}
    if not seen:
        return None
    tolerance = float(cfg.get("time_tolerance_minutes", 60))
    round_to = max(1, int(cfg.get("round_minutes", 15)))

    def steady(minutes: list[int]) -> int | None:
        middle = statistics.median(minutes)
        spread = statistics.median([abs(m - middle) for m in minutes])
        return None if spread > tolerance else int(middle) // round_to * round_to

    daily_window = int(cfg.get("daily_window_days", 14))
    recent = [m for d, m in seen.items() if today - d < timedelta(days=daily_window)]
    if len(recent) >= int(cfg.get("daily_min_days", 8)):
        at = steady(recent)
        if at is not None:
            hh, mm = divmod(at, 60)
            return {"cadence": "daily", "weekday": None, "time": f"{hh:02d}:{mm:02d}",
                    "schedule": f"{mm} {hh} * * *", "evidence_days": len(recent)}

    best = None
    for weekday in range(7):
        on = {d: m for d, m in seen.items() if d.weekday() == weekday}
        weeks = {d.isocalendar()[:2] for d in on}
        if len(weeks) >= int(cfg.get("weekly_min_weeks", 3)) and (best is None or len(on) > len(best[1])):
            best = (weekday, on)
    if best is None:
        return None
    weekday, on = best
    at = steady(list(on.values()))
    if at is None:
        return None
    hh, mm = divmod(at, 60)
    cron_weekday = (weekday + 1) % 7  # cron: Sunday = 0
    return {"cadence": "weekly", "weekday": weekday, "time": f"{hh:02d}:{mm:02d}",
            "schedule": f"{mm} {hh} * * {cron_weekday}", "evidence_days": len(on)}


def describe(cadence: dict[str, Any]) -> str:
    if cadence["cadence"] == "daily":
        return f"every day at about {cadence['time']}"
    return f"every {calendar.day_name[cadence['weekday']]} at about {cadence['time']}"


class RoutineSuggestionDetector:
    def __init__(self, vault_dir: Path, *, config: dict | None = None) -> None:
        self._vault_dir = Path(vault_dir)
        self._config = config or {}
        self._activity: Any = None  # set by main.py wiring

    @property
    def enabled(self) -> bool:
        return bool(self._config.get("enabled", True))

    @property
    def cadence_hours(self) -> float:
        return float(self._config.get("cadence_hours", 24))

    @property
    def actions(self) -> dict[str, str]:
        raw = self._config.get("actions") or {}
        return {str(k): str(v) for k, v in raw.items() if str(v).strip()} if isinstance(raw, dict) else {}

    async def detect_and_propose(self, *, today: date | None = None) -> dict[str, Any]:
        """Never raises: the report names what happened."""
        from agntspace.automation.capability_proposals import (
            list_pending,
            stable_proposal_id,
            write_proposal,
        )

        if not self.enabled:
            return {"skipped": "disabled", "proposals_written": 0, "skipped_dedup": 0}
        if self._activity is None or not self.actions:
            return {"skipped": "not_wired", "proposals_written": 0, "skipped_dedup": 0}
        from agntspace.infra.timezone import now_local

        now = now_local()
        today = today or now.date()
        ledger_path = store_dir(self._vault_dir) / "ledger.json"
        ledger = _read_json(ledger_path)
        since = (now - timedelta(days=int(self._config.get("window_days", 56)))).isoformat()
        try:
            events = await self._activity.query_events(since_iso=since, actions=list(self.actions))
        except Exception:
            log.warning("routine suggester: activity log unreadable", exc_info=True)
            return {"skipped": "activity_unreadable", "proposals_written": 0, "skipped_dedup": 0}

        for event in events:
            try:
                when = datetime.fromisoformat(event["ts"])
            except (KeyError, ValueError):
                continue
            fp, target = fingerprint_of(event["action"], str(event.get("details", {}).get("path") or ""))
            entry = ledger.setdefault(fp, {"action": event["action"], "target": target, "days": {}})
            day, minute = when.date().isoformat(), when.hour * 60 + when.minute
            if day not in entry["days"] or minute < entry["days"][day]:
                entry["days"][day] = minute
        keep_after = today - timedelta(days=int(self._config.get("ledger_days", 120)))
        for entry in ledger.values():
            entry["days"] = {d: m for d, m in entry.get("days", {}).items() if date.fromisoformat(d) > keep_after}
        try:
            _write_json(ledger_path, ledger)
        except OSError:
            log.warning("routine suggester: ledger could not be written", exc_info=True)

        answered = decided(self._vault_dir)
        pending = {p.proposal_id for p in list_pending(self._vault_dir, _KIND)}
        found = []
        for fp, entry in ledger.items():
            if fp in answered or entry.get("action") not in self.actions:
                continue
            cadence = find_cadence(entry.get("days", {}), self._config, today)
            if cadence:
                found.append((fp, entry, cadence))
        found.sort(key=lambda f: -f[2]["evidence_days"])

        written = skipped = 0
        cap = int(self._config.get("max_proposals_per_cycle", 2))
        for fp, entry, cadence in found:
            if bool(self._config.get("skip_if_pending", True)) and stable_proposal_id(_KIND, fp) in pending:
                skipped += 1
                continue
            if written >= cap:
                break
            task = self.actions[entry["action"]].replace("{target}", entry.get("target") or "")
            when_text = describe(cadence)
            proposal, err = write_proposal(
                self._vault_dir, _KIND, target=fp,
                title=f"Make a routine: {task} ({when_text})",
                description=(
                    f"You did this by hand on {cadence['evidence_days']} days, {when_text}. "
                    "Approve to get a routine draft you can edit and save; nothing is scheduled until you do."
                ),
                rationale=f"Repeated manual action '{entry['action']}' on a {cadence['cadence']} cadence",
                payload={"action": entry["action"], "target": entry.get("target") or "", "task": task, **cadence},
            )
            if proposal is None:
                log.warning("routine suggester: proposal not written: %s", err)
                continue
            written += 1
            self._log(task, when_text, fp)
        return {"proposals_written": written, "skipped_dedup": skipped, "found": len(found), "events_read": len(events)}

    def _log(self, task: str, when_text: str, fingerprint: str) -> None:
        if self._activity is None:
            return
        try:
            self._activity.log(
                category="agent", action="routine_suggestion_proposal",
                summary=f"Suggested a routine: {task} ({when_text})",
                details={"fingerprint": fingerprint}, importance="medium",
            )
        except Exception:
            log.debug("routine suggestion event failed", exc_info=True)


def approve_routine_suggestion(vault_dir: Path, proposal_id: str, *, drafts: Any, orchestrator: Any = None,
                               default_agent: str = "planner") -> tuple[bool, str, dict]:
    """Create a routine DRAFT from the suggestion; the proposal is consumed and
    the action remembered only once the draft exists (Rule 16)."""
    from agntspace.automation.capability_proposals import get_proposal, reject_proposal
    from agntspace.automation.routines import resolve_goal_agent, validate_schedule

    proposal = get_proposal(vault_dir, _KIND, proposal_id)
    if proposal is None:
        return False, "proposal_not_found", {}
    if drafts is None:
        return False, "Routine drafts are not available, so no draft was made.", {}
    payload = proposal.payload or {}
    schedule = str(payload.get("schedule") or "")
    problem = validate_schedule(schedule) if schedule else "no schedule"
    if problem:
        return False, f"The suggested schedule {schedule!r} is not valid ({problem}); no draft was made.", {}
    agent_key, note = resolve_goal_agent(orchestrator, default_agent, default=default_agent)
    draft = drafts.create(
        agent_key=agent_key, name=str(payload.get("task") or "")[:60], task=str(payload.get("task") or ""),
        schedule=schedule, proposed_by="routine-suggester",
    )
    record_decision(vault_dir, proposal.target, "drafted")
    reject_proposal(vault_dir, _KIND, proposal_id)  # consume on success
    return True, str(payload.get("task") or ""), {"draft_id": draft["id"], "agent_key": agent_key, "schedule": schedule, "note": note}


def dismiss_routine_suggestion(vault_dir: Path, proposal_id: str) -> tuple[bool, dict]:
    """Remember that this action is not a routine, and drop the proposal."""
    from agntspace.automation.capability_proposals import get_proposal, reject_proposal

    proposal = get_proposal(vault_dir, _KIND, proposal_id)
    if proposal is None:
        return False, {}
    record_decision(vault_dir, proposal.target, "dismissed")
    reject_proposal(vault_dir, _KIND, proposal_id)
    return True, {"fingerprint": proposal.target, "task": (proposal.payload or {}).get("task", "")}
