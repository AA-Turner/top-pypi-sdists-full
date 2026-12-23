"""
Mission admission: which of the due missions start now, and which wait. One rule for every sentinel (Akshi's faults,
mailroom's mail, Kobra's posts, whatever comes next); docs/plans/active/mission-pricing-2026-12-23.md (guardianhub repo).

The caller is whoever starts missions. It describes each due mission as a Candidate and asks once for all of them:

    policy = Policy.from_env()
    running = await running_missions(ledger) if policy.max_running else set()
    today = await started_today(ledger, policy.timezone) if policy.max_per_day else 0
    for d in decide(candidates, policy, running, today):
        d.start, d.place, d.reason, d.candidate

Nothing here knows a mission kind. What differs between kinds is declared on the DNA (the sentinel spec's dna block):

    "metadata": {"admission": {"priority": "high", "when_full": "start"}}

    priority    critical | high | normal (default) | low
    when_full   wait    it may be held back: it will be seen again (default for recurrence mode sightings)
                start   it starts even when there is no room, because it arrives once and holding it would lose it
                        (default for modes thread and none: a mail, a post, a request)

A mission that starts although there was no room still takes a place, so the ones that can wait give way to it.
"""
import datetime
import logging
import os
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Mapping, Optional, Set, Tuple
from zoneinfo import ZoneInfo

from guardianhub.sentinels.dna import recurrence_of

logger = logging.getLogger(__name__)

PRIORITIES = ("critical", "high", "normal", "low")
WHEN_FULL = ("wait", "start")
SEVERITIES = ("CRITICAL", "HIGH", "MEDIUM", "LOW")
FIELDS = ("priority", "when_full")
# Sutram's phases that stop at a gate for a person; a run waiting there uses no model (as in the mission workbench)
GATE_PHASES = ("lifecycle.preflight_check", "lifecycle.plan_validation")
MISSION_AGENT = "sutram"       # the ledger's agent_name of a mission; helper runs and sentinel rounds have their own
STALE_HOURS = 6                # a RUNNING mission without progress this long is not under way
LIST_LIMIT = 500               # the ledger's own page limit
_SEVERITY_ALIASES = {"FATAL": "CRITICAL", "ERROR": "HIGH", "WARNING": "MEDIUM", "WARN": "MEDIUM", "INFO": "LOW"}


# ── what a DNA declares ──────────────────────────────────────────────────────────────────────────────
def validate_admission(block: Any, where: str = "metadata.admission") -> List[str]:
    if not isinstance(block, dict):
        return [f"{where} must be an object"]
    errors: List[str] = []
    unknown = sorted(set(block) - set(FIELDS))
    if unknown:
        errors.append(f"{where}: unknown field(s) {', '.join(unknown)} (allowed: {', '.join(FIELDS)})")
    if "priority" in block and block["priority"] not in PRIORITIES:
        errors.append(f"{where}.priority must be one of {', '.join(PRIORITIES)}")
    if "when_full" in block and block["when_full"] not in WHEN_FULL:
        errors.append(f"{where}.when_full must be one of {', '.join(WHEN_FULL)}")
    return errors


def admission_of(dna: Any) -> Dict[str, str]:
    """{priority, when_full} a (rendered) DNA or its metadata declares, with the defaults for what it does not."""
    if hasattr(dna, "model_dump"):
        dna = dna.model_dump()
    dna = dna if isinstance(dna, dict) else {}
    meta = dna["metadata"] if isinstance(dna.get("metadata"), dict) else dna
    block = meta.get("admission") if isinstance(meta.get("admission"), dict) else {}
    priority, when_full = block.get("priority"), block.get("when_full")
    return {"priority": priority if priority in PRIORITIES else "normal",
            "when_full": when_full if when_full in WHEN_FULL
            else "wait" if recurrence_of(dna)["mode"] == "sightings" else "start"}


# ── the tenant's limits ──────────────────────────────────────────────────────────────────────────────
def _int(value: Any, default: int = 0) -> int:
    try:
        return max(0, int(value))
    except (TypeError, ValueError):
        return default


@dataclass(frozen=True)
class Policy:
    """0 is no limit. critical_reserve: the last starts of the day, kept for priority critical."""
    max_running: int = 0
    max_per_day: int = 0
    critical_reserve: int = 0
    timezone: str = "UTC"

    @property
    def limited(self) -> bool:
        return bool(self.max_running or self.max_per_day)

    @classmethod
    def from_mapping(cls, m: Optional[Mapping[str, Any]]) -> "Policy":
        m = m or {}
        return cls(max_running=_int(m.get("max_running")), max_per_day=_int(m.get("max_per_day")),
                   critical_reserve=_int(m.get("critical_reserve")), timezone=str(m.get("timezone") or "UTC"))

    @classmethod
    def from_env(cls) -> "Policy":
        return cls.from_mapping({"max_running": os.getenv("MISSION_MAX_RUNNING"),
                                 "max_per_day": os.getenv("MISSION_MAX_PER_DAY"),
                                 "critical_reserve": os.getenv("MISSION_CRITICAL_RESERVE"),
                                 "timezone": os.getenv("MISSION_DAY_TIMEZONE")})


# ── ranking and deciding (pure) ──────────────────────────────────────────────────────────────────────
@dataclass(frozen=True)
class Candidate:
    """One due mission. Only `key` is required: what a sentinel does not know, it leaves out."""
    key: str
    priority: str = "normal"
    can_wait: bool = True                  # admission_of()["when_full"] == "wait", and there is a record to wait on
    severity: Optional[str] = None
    production: bool = False
    overdue: bool = False                  # it has been waiting for longer than its caller accepts
    is_new: bool = False                   # never worked on before
    rising: bool = False
    known_cause: bool = False
    occurrences: int = 0
    replaces: Optional[str] = None         # the running session this one would supersede: it gives up its place


@dataclass(frozen=True)
class Decision:
    candidate: Candidate
    start: bool
    place: int                             # 1 = most important of this round
    reason: str


def _place(value: Any, order: Tuple[str, ...], default: str) -> int:
    return order.index(value) if value in order else order.index(default)


def severity_of(value: Any) -> str:
    text = str(value or "").strip().upper()
    text = _SEVERITY_ALIASES.get(text, text)
    return text if text in SEVERITIES else "MEDIUM"


def rank(candidates: Iterable[Candidate]) -> List[Candidate]:
    """Most important first. Compared one criterion at a time, so a place can always be explained: the DNA's priority,
    overdue, severity, production, new, rising, no known cause yet, how often. Equal ones keep the order they came in."""
    return sorted(candidates, key=lambda c: (
        _place(c.priority, PRIORITIES, "normal"), not c.overdue, SEVERITIES.index(severity_of(c.severity)),
        not c.production, not c.is_new, not c.rising, c.known_cause, -c.occurrences))


def decide(candidates: Iterable[Candidate], policy: Policy, running: Iterable[str] = (),
           started_today: int = 0) -> List[Decision]:
    """
    Start or wait for every candidate, most important first. `running`: sessions under way (running_missions());
    `started_today`: missions already started today (started_today()). Those that cannot wait get their places before
    the others are considered, whatever their rank.
    """
    ranked = rank(candidates)
    busy, today = set(running), started_today
    verdicts: Dict[int, Tuple[bool, str]] = {}

    def full(c: Candidate) -> Optional[str]:
        n = len(busy - {c.replaces})
        if policy.max_running and n >= policy.max_running:
            return f"{n} mission(s) running, the limit is {policy.max_running}"
        if policy.max_per_day:
            if today >= policy.max_per_day:
                return f"{today} mission(s) started today, the limit is {policy.max_per_day}"
            left_for_all = policy.max_per_day - policy.critical_reserve
            if today >= left_for_all and c.priority != "critical":
                return f"{today} mission(s) started today, the last {policy.critical_reserve} are kept for critical ones"
        return None

    for waits in (False, True):
        for i, c in enumerate(ranked):
            if c.can_wait is not waits:
                continue
            why = full(c)
            start = why is None or not c.can_wait
            verdicts[i] = (start, "there is room" if why is None else f"{why}; it cannot wait" if start else why)
            if start:
                busy.discard(c.replaces)
                busy.add(f"starting:{i}")
                today += 1
    return [Decision(c, verdicts[i][0], i + 1, verdicts[i][1]) for i, c in enumerate(ranked)]


# ── what is under way (the mission ledger) ───────────────────────────────────────────────────────────
def _when(iso: Any) -> Optional[datetime.datetime]:
    try:
        then = datetime.datetime.fromisoformat(str(iso).replace("Z", "+00:00"))
    except ValueError:
        return None
    return then if then.tzinfo else then.replace(tzinfo=datetime.timezone.utc)


def _now() -> datetime.datetime:
    return datetime.datetime.now(datetime.timezone.utc)


async def _at_a_gate(ledger: Any, session_id: str) -> bool:
    for step in await ledger.list_steps(session_id):
        if step.get("step_id") in GATE_PHASES and str(step.get("status") or "").upper() == "HIBERNATING":
            data = await ledger.get_step_data(session_id, step["step_id"])
            if isinstance(data, dict) and data.get("active_blocking_gate"):
                return True
    return False


async def running_missions(ledger: Any, now: Optional[datetime.datetime] = None) -> Set[str]:
    """
    The tenant's missions under way, of every kind: RUNNING, progress in the last STALE_HOURS, not waiting at a gate for
    a person. One whose steps cannot be read counts as running. When the ledger cannot list them: none, so nothing is
    held back because of our own outage. `ledger` is a guardianhub.agents.mission_ledger.MissionLedgerClient.
    """
    now = now or _now()
    try:
        rows = await ledger.list_missions(status="RUNNING", agent_name=MISSION_AGENT, limit=LIST_LIMIT)
    except Exception as e:
        logger.warning(f"⚠️ [ADMISSION] running missions not known ({type(e).__name__}); not limiting")
        return set()
    running: Set[str] = set()
    for m in rows:
        sid, at = m.get("session_id"), _when(m.get("updated_at"))
        if not sid or (at and (now - at) > datetime.timedelta(hours=STALE_HOURS)):
            continue
        try:
            if await _at_a_gate(ledger, sid):
                continue
        except Exception as e:
            logger.info(f"ℹ️ [ADMISSION] {sid}: steps not read ({type(e).__name__}); counted as running")
        running.add(sid)
    return running


async def started_today(ledger: Any, timezone: str = "UTC", now: Optional[datetime.datetime] = None) -> int:
    """Missions of every kind started since midnight in `timezone` (at most LIST_LIMIT); 0 when the ledger cannot say."""
    try:
        zone = ZoneInfo(timezone)
    except Exception:
        logger.warning(f"⚠️ [ADMISSION] unknown timezone {timezone!r}; the day is counted in UTC")
        zone = datetime.timezone.utc
    midnight = (now or _now()).astimezone(zone).replace(hour=0, minute=0, second=0, microsecond=0)
    try:
        rows = await ledger.list_missions(agent_name=MISSION_AGENT, limit=LIST_LIMIT)
    except Exception as e:
        logger.warning(f"⚠️ [ADMISSION] today's missions not known ({type(e).__name__}); no daily limit")
        return 0
    return sum(1 for m in rows if str(m.get("status") or "").upper() != "PENDING"
               and (at := _when(m.get("created_at"))) and at >= midnight)
