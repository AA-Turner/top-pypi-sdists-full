"""
Starting missions from signals: what is new and what is a repeat, safely, with the mission ledger as the hand-off.
Moved from Dhruv (its context/sutram_ignition.py), so that Dhruv and Sutram decide by the same code; starting.py runs it.

Sutram runs a whole LangGraph flow for each mission it is asked to start, so starting one is expensive and must
not happen twice by accident. Everything Dhruv and Sutram exchange about a child mission goes through that
mission's ledger record (session = <TEMPLATE>-<incident id>):

  upstream_context   the entity's context (written by Dhruv before ignition)
  mission_dna        lineage, DNA id/variant, verdict and family profile, and the blueprint (Dhruv)
  sutram_ignition    the ignition outcome: IN_FLIGHT, IGNITED, HIBERNATING, FAILED, TIMED_OUT, ... (Dhruv)
  recurrences        later sightings of the same fault on the same workload (Dhruv): the mission's "still
                     happening" record (count, first/last seen, rate, samples, fingerprints folded in)

Consolidation: one mission per (DNA lineage, workload), not per CNN fingerprint; see consolidation_base().
A sighting starts a new run only when the previous run is not holding it (see hold_decision()); log lines no newer
than the last one recorded are replays and are ignored.

Rules
  * Idempotent: a mission whose last ignition is live (IGNITED / HIBERNATING, or IN_FLIGHT / TIMED_OUT recently)
    and whose ledger status is not terminal is not started again; the sighting is added to `recurrences`.
  * Bounded: at most SUTRAM_IGNITION_CONCURRENCY at a time, each with its own timeout, heartbeating meanwhile.
  * Limited: the SDK's admission rule, shared by every sentinel (guardianhub.sentinels.admission), ranks the faults due
    in a round and holds back those over the tenant's limits until their next sighting. Signals that arrive once
    (mail, posts, requests) and a fault's first run always start, and take their places first.
  * Retries only what never reached the graph (connect errors, 502/503/504). A 500 from inside the graph, or a
    read timeout (the graph may still be running), is never retried.
  * Not for a rollout: a call cut off while the service at the other end was being replaced starts nothing; it is
    noted on the intake row (and on the fault's last run). It starts a mission when it is logged after the rollout.
  * Circuit breaker: after SUTRAM_BREAKER_FAILURES consecutive failures the rest are DEFERRED, not hammered.
  * Honest: every entity ends with one outcome; the caller reports counts, not "successfully initiated N".
"""
import asyncio
import datetime
import hashlib
import os
import re
from typing import Any, Awaitable, Callable, Dict, List, Optional

import httpx

from guardianhub import get_logger
from guardianhub.agents.mission_ledger import MissionLedgerClient
from guardianhub.agents.work import place
from guardianhub.sentinels.admission import Candidate, admission_of

try:   # the rollout lookup (SDK after 0.1.831); an older one starts missions as before
    from guardianhub.clients.rollouts import rollout_behind
except ImportError:
    rollout_behind = None

logger = get_logger(__name__)

IGNITION_STEP = "sutram_ignition"
DNA_STEP = "mission_dna"
RECURRENCE_STEP = "recurrences"
THREAD_STEP = "thread_turns"      # a thread mission's turns: the signal references already started (mode thread/none)

TERMINAL_STATUSES = {"COMPLETED", "PARTIAL", "FAILED", "HEALTHY_EQUILIBRIUM", "CANCELLED"}
WAITING = "WAITING"          # on Sutram's waiting list (ledger status and ignition outcome): it starts there by itself
# STOPPED: Sutram did not start it because it was stopped in the ledger meanwhile (nothing failed)
# STARTED: a run Sutram opened itself, an operator's or autopilot's follow-up (its mission_investigation.py). Not counted
# as live, each scan cancelled the follow-up and opened a new run, whose follow-up count began again: incident 7D33C0D3
# reached 145 runs on 24 Dec
LIVE_OUTCOMES = {"IGNITED", "HIBERNATING", "STARTED", WAITING, "STOPPED"}
# Correct outcomes that start nothing: a live mission already covers it, the sighting was recorded on a held
# mission, or the log line was seen before. They complete the ignition step (they are not failures).
HANDLED_OUTCOMES = LIVE_OUTCOMES | {"ALREADY_ACTIVE", "CONSOLIDATED", "REPLAYED_LINE", "DUPLICATE_SIGNAL",
                                    "DURING_ROLLOUT"}
UNCERTAIN_OUTCOMES = {"IN_FLIGHT", "TIMED_OUT"}      # the graph may be running: hold off for a while
TRANSIENT_HTTP = {502, 503, 504}


def _env_int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except ValueError:
        return default


CONCURRENCY = max(1, _env_int("SUTRAM_IGNITION_CONCURRENCY", 2))
MAX_ATTEMPTS = max(1, _env_int("SUTRAM_IGNITION_ATTEMPTS", 3))
BREAKER_FAILURES = max(1, _env_int("SUTRAM_BREAKER_FAILURES", 3))
UNCERTAIN_HOLD_MIN = _env_int("SUTRAM_UNCERTAIN_HOLD_MIN", 15)
LIVE_HOLD_HOURS = _env_int("SUTRAM_LIVE_HOLD_HOURS", 6)
# Consolidation (one mission per DNA lineage + workload)
DNA_HOLD_HOURS = _env_int("DNA_CONSOLIDATION_HOLD_HOURS", 24)    # an unresolved run absorbs sightings this long
REGRESSION_HOLD_MIN = _env_int("DNA_REGRESSION_HOLD_MIN", 60)     # a resolved run, before a recurrence re-opens it
RATE_JUMP = float(os.getenv("DNA_RATE_JUMP", "5") or 5)          # last-hour rate vs. the run's average: new run
RATE_JUMP_MIN = _env_int("DNA_RATE_JUMP_MIN_PER_HOUR", 10)        # ...and at least this many in the last hour
SAMPLES_KEPT = _env_int("DNA_SAMPLES_KEPT", 5)
# A diagnosed cause stays the answer until it is fixed: re-running the mission every DNA_HOLD_HOURS only produced
# the same diagnosis again (idle_session_timeout on postgres: 11 runs, 7 of them after the cause was FOUND).
KNOWN_CAUSE_HOLD_DAYS = _env_int("DNA_KNOWN_CAUSE_HOLD_DAYS", 7)
# Runs that keep finding nothing are not retried every day either (prompt_not_found: 11 runs, no cause found).
NO_DIAGNOSIS_RUNS = max(1, _env_int("DNA_NO_DIAGNOSIS_RUNS", 3))
NO_DIAGNOSIS_HOLD_DAYS = _env_int("DNA_NO_DIAGNOSIS_HOLD_DAYS", 3)
# An error shown to be a known lifecycle event of its component (aiops' BENIGN diagnosis, from the error's own
# timeline) is not re-investigated on every sighting: A63D5CE9 ran 10 times on Temporal unloading idle task queues.
BENIGN_HOLD_DAYS = _env_int("DNA_BENIGN_HOLD_DAYS", 14)
# A run whose investigation the model never answered (it timed out, or was unavailable) says nothing about the fault:
# it is retried after these hours (1st, 2nd, 3rd+ such run in a row), once the model is healthy and only a few per
# scan. 22 Dec: a slow model left 30 faults held for 1-3 days as "no cause found".
UNANSWERED = {"AGENT_UNAVAILABLE", "TIMED_OUT"}
UNANSWERED_HOLD_HOURS = (2, 4, 12)
UNANSWERED_RETRIES_PER_SCAN = max(1, _env_int("DNA_UNANSWERED_RETRIES_PER_SCAN", 2))
STALLED_PREFIX = "stalled at"                     # the ledger's reaper closed a run that made no progress
# The lineages whose sightings mean "the model is down" (Akshi's model health check), and for how long one counts
MODEL_OUTAGE_LINEAGES = [x.strip() for x in os.getenv(
    "DNA_MODEL_OUTAGE_LINEAGES", "lin:fam:alert_lite_llm_backend_outage").split(",") if x.strip()]
MODEL_OUTAGE_MIN = _env_int("DNA_MODEL_OUTAGE_MIN", 20)
# A fault held back by the tenant's limits (guardianhub.sentinels.admission) for this long goes ahead of its equals
OVERDUE_HOURS = _env_int("DNA_OVERDUE_HOURS", 24)
DIAGNOSIS_STEP = "diagnosis"                      # written by aiops (_record_investigation) on each run
FOUND_DIAGNOSES = {"FOUND", "CAUSE_STILL_CONFIGURED"}
RESOLVED_STATUSES = {"COMPLETED", "HEALTHY_EQUILIBRIUM"}
# The SDK closes a PARTIAL mission (diagnosed, nothing remediated) as COMPLETED with this error prefix
PARTIAL_CLOSE_PREFIX = "partial success"


def is_resolved(mission: Optional[Dict[str, Any]]) -> bool:
    """Ended healthy: COMPLETED / HEALTHY_EQUILIBRIUM, except a COMPLETED close that says only part was attained."""
    if not mission:
        return False
    status = str(mission.get("status") or "").upper()
    if status not in RESOLVED_STATUSES:
        return False
    error = str(mission.get("error") or "").strip().lower()
    return not error.startswith(PARTIAL_CLOSE_PREFIX)


def _now() -> datetime.datetime:
    return datetime.datetime.now(datetime.timezone.utc)


def _age_min(iso: Optional[str], now: Optional[datetime.datetime] = None) -> Optional[float]:
    try:
        then = datetime.datetime.fromisoformat(str(iso).replace("Z", "+00:00"))
        return ((now or _now()) - then).total_seconds() / 60.0
    except Exception:
        return None


async def _mission(client: MissionLedgerClient, session_id: str) -> Optional[Dict[str, Any]]:
    getter = getattr(client, "get_mission", None)
    if getter:
        return await getter(session_id)
    return await client._call("GET", f"/session/{session_id}", allow_404=True)


async def mission_record(client: MissionLedgerClient, session_id: str) -> Optional[Dict[str, Any]]:
    """The mission's ledger row, or None (missing / ledger down)."""
    try:
        return await _mission(client, session_id)
    except Exception:
        return None


async def ignition_record(client: MissionLedgerClient, session_id: str) -> Optional[Dict[str, Any]]:
    try:
        data = await client.get_step_data(session_id, IGNITION_STEP)
        return data if isinstance(data, dict) else None
    except Exception:
        return None


async def open_mission_state(client: MissionLedgerClient, session_id: str) -> Optional[Dict[str, Any]]:
    """The previous ignition if the mission is still open and that ignition is live; None if it may start."""
    try:
        mission = await _mission(client, session_id)
        if not mission or str(mission.get("status") or "").upper() in TERMINAL_STATUSES:
            return None
        if str(mission.get("status") or "").upper() == WAITING:      # however long: Sutram will start it
            return {"outcome": WAITING, "at": (await ignition_record(client, session_id) or {}).get("at")}
        last = await client.get_step_data(session_id, IGNITION_STEP)
    except Exception:
        return None                      # no ledger record / no ignition yet / ledger down: allowed to start
    if not isinstance(last, dict):
        return None
    outcome, age = last.get("outcome"), _age_min(last.get("at"))
    held = ((outcome in LIVE_OUTCOMES and (age is None or age < LIVE_HOLD_HOURS * 60))
            or (outcome in UNCERTAIN_OUTCOMES and (age is None or age < UNCERTAIN_HOLD_MIN)))
    if not held:
        return None
    # The ledger can say "open" for a mission Sutram has already finished (e.g. one run by a Sutram that did not
    # close its missions): ask Sutram before holding a new sighting back for hours.
    graph_status = await sutram_graph_status(client.tenant_id, session_id)
    if graph_status in SUTRAM_FINISHED:
        logger.info(f"🔓 [SUTRAM_FINISHED] {session_id} | ledger says open ({outcome}) but Sutram reports "
                    f"'{graph_status}': closing it in the ledger; this sighting starts a new mission")
        try:
            await client.set_status(session_id, "COMPLETED", current_step=None,
                                    error=f"closed by Dhruv: Sutram reported '{graph_status}' while the ledger was open")
        except Exception as e:
            logger.warning(f"⚠️ [SUTRAM_FINISHED] {session_id}: ledger not updated ({e}); starting anyway")
        return None
    return last


SUTRAM_FINISHED = {"completed", "failed", "fallback", "rejected"}


# ------------------------------------------------------------------------------------------ consolidation
# Lineages that say what the fault is (a fault family) or what the work is (a purpose). Any other lineage is a place
# where errors nobody has named yet end up (aiops_log_fault_remediation, unresolved:telemetry_<service>).
NAMED_LINEAGES = ("lin:fam:", "lin:purpose:")
_VARYING = re.compile(r"\btrace_id\s*[=:]?\s*\S*|\bat character\b.*$|\w+://\S+|\S*\d\S*|\[[^\]]*\]", re.I)


def fault_text(error: Any) -> str:
    """
    What an error line says, without what changes each time it is logged (time, logger, address, ids, numbers), so the same
    fault reads the same however it was wrapped: 'Uncaught Exception in /x: database "db_a" does not exist trace_id=...'
    and 'FATAL: database "db_a" does not exist' are one text. Names stay: another missing column is another fault.
    """
    lines = str(error or "").strip().splitlines()
    parts = [" ".join(re.findall(r"[a-z_]+", _VARYING.sub(" ", p).lower()))
             for p in re.split(r":\s+", lines[0])] if lines else []
    said = [p for p in parts if len(p.split()) >= 3]
    return (said[-1] if said else " ".join(p for p in parts if p))[:200]


def consolidation_base(template_prefix: str, lineage_key: Optional[str], workload: Optional[str],
                       namespace: Optional[str], fallback: str, error: Any = None) -> str:
    """
    Session base for one fault family on one workload: <TEMPLATE>-DNA-<hash(lineage|namespace|workload)>.
    Missions used to be keyed by the CNN fingerprint (INC-CNN-...), so the same fault with slightly different log
    text opened parallel missions. Without a lineage or a workload the old per-incident base is kept.

    A lineage that names no fault (NAMED_LINEAGES) also takes the error's own text (fault_text). Without it every unnamed
    error of a workload was one fault: 24 Dec 2026, "column ... does not exist" on postgres was added to a mission about
    missing databases, whose known cause would have hidden it for 7 days.
    """
    if not lineage_key or not workload:
        return fallback
    key = f"{lineage_key}|{namespace or ''}|{workload}"
    text = "" if str(lineage_key).startswith(NAMED_LINEAGES) else fault_text(error)
    digest = hashlib.sha1((f"{key}|{text}" if text else key).encode()).hexdigest()[:8].upper()
    return f"{template_prefix}-DNA-{digest}"


_LINE_TS = re.compile(
    r"(\d{4}-\d{2}-\d{2})[T ](\d{2}:\d{2}:\d{2})(?:[.,](\d{1,9}))?\s*(Z|UTC|[+-]\d{2}:?\d{2})?")


def line_timestamp(text: Any) -> Optional[datetime.datetime]:
    """The first timestamp written in a log line ("[2026-11-21 09:20:30]", "ts=2026-11-21T12:58:24.9Z", ...), UTC."""
    m = _LINE_TS.search(str(text or ""))
    if not m:
        return None
    date, clock, frac, tz = m.groups()
    try:
        ts = datetime.datetime.fromisoformat(f"{date}T{clock}")
    except ValueError:
        return None
    if frac:
        ts = ts.replace(microsecond=int((frac + "000000")[:6]))
    if tz and tz not in ("Z", "UTC"):
        sign = 1 if tz[0] == "+" else -1
        hh, mm = int(tz[1:3]), int(tz[-2:])
        return (ts - sign * datetime.timedelta(hours=hh, minutes=mm)).replace(tzinfo=datetime.timezone.utc)
    return ts.replace(tzinfo=datetime.timezone.utc)


async def occurrence_state(client: MissionLedgerClient, session_id: str) -> Dict[str, Any]:
    """The mission's recurrence record ({} if none)."""
    try:
        data = await client.get_step_data(session_id, RECURRENCE_STEP)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def is_replay(occ: Dict[str, Any], line_ts: Optional[datetime.datetime]) -> bool:
    """A log line no newer than the last one recorded for this mission (re-read after rotation, overlapping scans)."""
    last = occ.get("last_line_ts")
    if not line_ts or not last:
        return False
    try:
        return line_ts <= datetime.datetime.fromisoformat(str(last).replace("Z", "+00:00"))
    except ValueError:
        return False


def _rate_jump(occ: Dict[str, Any], now: datetime.datetime) -> Optional[str]:
    """'N in the last hour vs M/h on average' when the fault got much more frequent; else None."""
    times = []
    for t in occ.get("recent") or []:
        try:
            times.append(datetime.datetime.fromisoformat(str(t).replace("Z", "+00:00")))
        except ValueError:
            pass
    if not times:
        return None
    last_hour = sum(1 for t in times if (now - t).total_seconds() <= 3600)
    older = [t for t in times if (now - t).total_seconds() > 3600]
    if not older or last_hour < RATE_JUMP_MIN:
        return None
    span_h = max((now - min(older)).total_seconds() / 3600 - 1, 1.0)
    average = len(older) / span_h
    if last_hour >= RATE_JUMP * max(average, 1.0):
        return f"{last_hour} in the last hour vs {average:.1f}/h before"
    return None


def intake_session_id(incident_ref: str) -> str:
    """Akshi's ledger row for an incident (akshi activities.intake_session_id): LOKI-<incident ref>."""
    return f"LOKI-{incident_ref}"


async def close_intake_rows(client: MissionLedgerClient, outcomes: Dict[str, Dict[str, Any]],
                            intake_refs: Dict[str, str]) -> int:
    """
    Close the intake row of every sighting this ignition handled (started, consolidated, replayed, already
    live), linking it to the mission that covers it. Best effort: a missing row (not a Loki intake) is skipped.
    """
    closed = 0
    for entity_key, o in outcomes.items():
        ref = intake_refs.get(entity_key)
        if not ref or o.get("outcome") not in HANDLED_OUTCOMES:
            continue
        note = (f"handled by Dhruv: no mission, {o.get('detail')}" if o["outcome"] == "DURING_ROLLOUT" else
                f"handled by Dhruv: {o['outcome'].lower()} -> {o.get('session_id')}")
        try:
            await client.set_status(intake_session_id(ref), "COMPLETED", current_step=None, error=note)
            closed += 1
        except Exception as e:
            logger.debug(f"[INTAKE] {intake_session_id(ref)} not closed: {type(e).__name__}")
    return closed


def hold_decision(mission: Optional[Dict[str, Any]], ignition: Optional[Dict[str, Any]], occ: Dict[str, Any],
                  now: Optional[datetime.datetime] = None,
                  diagnoses: Optional[List[Optional[Dict[str, Any]]]] = None,
                  unanswered: Optional[List[bool]] = None, model_down: Optional[str] = None) -> Dict[str, Any]:
    """
    Whether a finished run keeps absorbing a new sighting ({"hold": True}) or a new run starts. Measured from the
    run's ignition (stable; the mission row's updated_at moves with every step written).

        the latest diagnosis is BENIGN                      hold DNA_BENIGN_HOLD_DAYS from it, unless the rate jumps
                                                            (checked first: a benign run closes COMPLETED)
        unresolved (PARTIAL, FAILED, CANCELLED, escalated,  hold
                    COMPLETED "Partial success: ...") DNA_CONSOLIDATION_HOLD_HOURS, unless the rate jumps;
                    and a recent run FOUND the cause    hold DNA_KNOWN_CAUSE_HOLD_DAYS from that diagnosis
                    the last DNA_NO_DIAGNOSIS_RUNS runs  hold DNA_NO_DIAGNOSIS_HOLD_DAYS
                    found no cause
        unresolved and the model never answered it          hold UNANSWERED_HOLD_HOURS, and while the model is down
                                                            (a known cause still holds); then {"retry": True}
        resolved (COMPLETED, HEALTHY_EQUILIBRIUM)           hold DNA_REGRESSION_HOLD_MIN, flagged as possible regression;
                                                            after that a recurrence is a regression: new run
    `diagnoses`: the newest runs' diagnosis step data, newest first (recent_diagnoses()).
    `unanswered`: for the same runs, whether the model never answered (unanswered_runs()).
    `model_down`: why the model counts as down now (model_outage()), or None.
    """
    now = now or _now()
    if not mission:
        return {"hold": False, "reason": "no previous mission"}
    status = str(mission.get("status") or "").upper()
    if status not in TERMINAL_STATUSES:
        return {"hold": False, "reason": f"previous run {status or 'unknown'} and not live"}
    age = _age_min((ignition or {}).get("at"), now) if ignition else None
    resolved = is_resolved(mission)
    if status == "COMPLETED" and not resolved:
        status = "PARTIAL"
    benign = _benign_hold(diagnoses or [], now)
    if benign:
        jump = _rate_jump(occ, now)
        if jump:
            return {"hold": False, "reason": f"benign before, but its rate jumped: {jump}"}
        return {"hold": True, "benign": True, "reason": benign}
    if age is None:
        return {"hold": False, "reason": f"previous run {status} has no ignition time", "regression": resolved}
    if resolved:
        if age < REGRESSION_HOLD_MIN:
            return {"hold": True, "regression": True,
                    "reason": f"run {status} {age:.0f} min ago; recorded as possible regression"}
        return {"hold": False, "regression": True, "reason": f"fault back {age:.0f} min after a {status} run"}
    jump = _rate_jump(occ, now)
    unanswered = unanswered or []
    if unanswered and unanswered[0]:
        known = _known_cause_hold(diagnoses or [], now)
        if known and not jump:
            return {"hold": True, "known_cause": True, "reason": known}
        if model_down:
            return {"hold": True, "reason": f"the model did not answer the last run and is still down: {model_down}"}
        streak = next((i for i, u in enumerate(unanswered) if not u), len(unanswered))
        hours = UNANSWERED_HOLD_HOURS[min(streak, len(UNANSWERED_HOLD_HOURS)) - 1]
        why = f"the model did not answer the last {streak} run(s), {status} {age / 60:.1f} h ago"
        if age < hours * 60 and not jump:
            return {"hold": True, "reason": f"{why} (retried after {hours} h)"}
        return {"hold": False, "retry": True, "reason": f"retry: {why}" + (f"; rate jump: {jump}" if jump else "")}
    if jump:
        return {"hold": False, "reason": f"rate jump: {jump}"}
    if age < DNA_HOLD_HOURS * 60:
        return {"hold": True, "reason": f"run {status} {age / 60:.1f} h ago (unresolved; held {DNA_HOLD_HOURS} h)"}
    diagnoses = diagnoses or []
    known = _known_cause_hold(diagnoses, now)
    if known:
        return {"hold": True, "known_cause": True, "reason": known}
    recent = diagnoses[:NO_DIAGNOSIS_RUNS]
    if (len(recent) >= NO_DIAGNOSIS_RUNS and not any(unanswered[:NO_DIAGNOSIS_RUNS]) and not any(d and str(d.get("status") or "").upper() in FOUND_DIAGNOSES
                                                     for d in recent)
            and age < NO_DIAGNOSIS_HOLD_DAYS * 24 * 60):
        return {"hold": True, "reason": f"last {len(recent)} runs found no cause; run {status} {age / 60:.1f} h ago "
                                        f"(held {NO_DIAGNOSIS_HOLD_DAYS} d)"}
    return {"hold": False, "reason": f"hold of {DNA_HOLD_HOURS} h over for the {status} run"}


async def rollout_near(error: Any, error_line: Any, line_ts: Optional[datetime.datetime], namespace: Optional[str],
                       workload: Optional[str]) -> Optional[Dict[str, Any]]:
    """The rollout a log error belongs to (guardianhub.clients.rollouts), or None. {"expected": True}: a call cut off
    while the other end was being replaced; it starts no mission. If it goes on after the rollout, its next line does."""
    text = str(error or "") if line_timestamp(error) else str(error_line or "")
    at = line_timestamp(text) or line_ts
    if rollout_behind is None or not at:
        return None
    return await rollout_behind(text, at.timestamp(), namespace, workload)


def began_with(rollout: Optional[Dict[str, Any]], occ: Dict[str, Any]) -> bool:
    """Whether the fault was first seen after that rollout began: an older fault did not come from it."""
    if not rollout or rollout.get("expected"):
        return False
    first = occ.get("first_seen")
    return not first or _age_min(first) is None or _age_min(first) <= (_age_min(rollout.get("began")) or 0)


def run_session_id(base: str, run: int) -> str:
    """Session of the n-th mission for an incident: <base>, <base>-R2, <base>-R3, ..."""
    return base if run <= 1 else f"{base}-R{run}"


async def latest_run_session(client: MissionLedgerClient, base: str) -> str:
    """
    The incident's most recent mission session (the plain id when none exists or the ledger is down). Runs are
    numbered without gaps, so the newest is found by doubling and then halving: a dozen reads for hundreds of runs.
    There is no cap on the number of runs: one at 50 made 7D33C0D3 re-ignite its finished R51 on every scan.
    """
    async def exists(run: int) -> bool:
        return bool(await _mission(client, run_session_id(base, run)))

    low = 0                              # the newest run known to exist
    try:
        high = 1
        while await exists(high):
            low, high = high, high * 2
        while high - low > 1:
            mid = (low + high) // 2
            if await exists(mid):
                low = mid
            else:
                high = mid
    except Exception as e:
        logger.warning(f"⚠️ [MISSION_RUN] {base}: newest run not certain, ledger failed after run {low} ({e})")
    return run_session_id(base, max(low, 1))


def _run_number(base: str, session_id: str) -> int:
    m = re.fullmatch(re.escape(base) + r"-R(\d+)", session_id or "")
    return int(m.group(1)) if m else 1


async def recent_diagnoses(client: MissionLedgerClient, base: str, latest_session: str,
                           depth: Optional[int] = None) -> List[Optional[Dict[str, Any]]]:
    """
    The `diagnosis` step data of the newest runs of this incident, newest first; None for a run that has none.
    At most max(NO_DIAGNOSIS_RUNS, 3) runs are read. Ledger errors count as "no diagnosis".
    """
    depth = depth or max(NO_DIAGNOSIS_RUNS, 3)
    newest = _run_number(base, latest_session)
    out: List[Optional[Dict[str, Any]]] = []
    for run in range(newest, max(newest - depth, 0), -1):
        try:
            data = await client.get_step_data(run_session_id(base, run), DIAGNOSIS_STEP)
        except Exception:
            data = None
        out.append(data if isinstance(data, dict) else None)
    return out


async def unanswered_runs(client: MissionLedgerClient, base: str, latest_session: str,
                          diagnoses: List[Optional[Dict[str, Any]]]) -> List[bool]:
    """
    For the runs of recent_diagnoses() (same order): True when the model never answered the run, i.e. it has no
    diagnosis and either a step that ended UNANSWERED or was closed as stalled. Ledger errors count as answered,
    which keeps the ordinary holds.
    """
    newest = _run_number(base, latest_session)
    out: List[bool] = []
    for i, diagnosis in enumerate(diagnoses):
        sid, missed = run_session_id(base, newest - i), False
        if not diagnosis:
            try:
                mission = await _mission(client, sid) or {}
                missed = str(mission.get("error") or "").strip().lower().startswith(STALLED_PREFIX)
                for step in [] if missed else await client.list_steps(sid):
                    if str(step.get("status") or "").upper() != "NOT_ATTAINED":
                        continue
                    data = await client.get_step_data(sid, step.get("step_id"))
                    if isinstance(data, dict) and str(data.get("status") or "").upper() in UNANSWERED:
                        missed = True
                        break
            except Exception as e:
                logger.info(f"ℹ️ [UNANSWERED] {sid}: steps not read ({e}); treated as answered")
        out.append(missed)
    return out


async def model_outage(client: MissionLedgerClient, now: Optional[datetime.datetime] = None) -> Optional[str]:
    """Why the model counts as down now: an outage lineage seen in the last MODEL_OUTAGE_MIN, else None. When the
    ledger cannot say, it counts as down: a retry can wait for the next scan."""
    try:
        for lineage in MODEL_OUTAGE_LINEAGES:
            for m in await client.list_missions(lineage_key=lineage, limit=5):
                sid = m.get("session_id")
                age = _age_min((await occurrence_state(client, sid)).get("last_seen"), now) if sid else None
                if age is not None and age < MODEL_OUTAGE_MIN:
                    return f"{sid} seen {age:.0f} min ago"
    except Exception as e:
        return f"its health is not known ({type(e).__name__})"
    return None


def waiting_since(occ: Dict[str, Any], ignition: Optional[Dict[str, Any]]) -> Optional[str]:
    """When the limits first held this fault back since its last run, among the sightings kept; None if they did not."""
    last_run = str((ignition or {}).get("at") or "")
    return min((str(x["at"]) for x in occ.get("sightings") or []
                if x.get("waiting") and str(x.get("at") or "") > last_run), default=None)


def declared_admission(record: Dict[str, Any], mode: str) -> Dict[str, str]:
    """{priority, when_full} of one due record: what its DNA declares (the sentinel spec's metadata.admission), over what
    the record says of itself (a mail: someone waits for the answer), over the defaults of its recurrence mode."""
    payload = record.get("content_payload") if isinstance(record.get("content_payload"), dict) else record
    dna = (record.get("dna_blueprint") or {}).get("metadata") or {}
    block: Dict[str, Any] = {}
    for said in (payload.get("admission"), dna.get("admission"), record.get("admission")):
        block.update(said if isinstance(said, dict) else {})
    return admission_of({"admission": block, "recurrence": {"mode": mode}})


def admission_facts(record: Dict[str, Any], mode: str, candidate: Optional[Candidate] = None) -> Dict[str, Any]:
    """What Sutram's waiting list needs to place this mission (envelope `admission`)."""
    declared = declared_admission(record, mode)
    if candidate is None:
        return declared
    return {**declared, "severity": candidate.severity, "is_new": candidate.is_new, "rising": candidate.rising,
            "known_cause": candidate.known_cause, "occurrences": candidate.occurrences}


def candidate_of(base: str, record: Dict[str, Any], mode: str, session_id: str, mission: Optional[Dict[str, Any]],
                 occ: Dict[str, Any], diagnoses: List[Optional[Dict[str, Any]]],
                 ignition: Optional[Dict[str, Any]], now: Optional[datetime.datetime] = None) -> Candidate:
    """A due fault as the shared admission rule sees it. One never worked on before cannot wait: there is no earlier
    run to record it on."""
    now = now or _now()
    declared = declared_admission(record, mode)
    payload = record.get("content_payload") if isinstance(record.get("content_payload"), dict) else record
    verdict = payload.get("verdict") if isinstance(payload.get("verdict"), dict) else {}
    waited = _age_min(waiting_since(occ, ignition), now)
    return Candidate(
        key=base, priority=declared["priority"], can_wait=bool(mission) and declared["when_full"] == "wait",
        severity=payload.get("severity") or verdict.get("severity"),
        overdue=waited is not None and waited >= OVERDUE_HOURS * 60, is_new=not mission,
        rising=bool(_rate_jump(occ, now)), known_cause=any(
            d and str(d.get("status") or "").upper() in FOUND_DIAGNOSES for d in diagnoses),
        occurrences=int(occ.get("count") or 0), replaces=session_id)


def _benign_hold(diagnoses: List[Optional[Dict[str, Any]]], now: datetime.datetime) -> Optional[str]:
    """Reason to hold because the newest diagnosed run found the error benign, or None."""
    d = next((d for d in diagnoses if d), None)
    if not d or str(d.get("status") or "").upper() != "BENIGN":
        return None
    try:
        at = datetime.datetime.fromisoformat(str(d.get("at")).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    age = (now - at).total_seconds() / 60.0
    if age >= BENIGN_HOLD_DAYS * 24 * 60:
        return None
    pattern = ((d.get("benign") or {}).get("pattern") if isinstance(d.get("benign"), dict) else None) or "benign"
    return f"benign ({pattern}, {age / 60:.1f} h ago, held {BENIGN_HOLD_DAYS} d)"


def _known_cause_hold(diagnoses: List[Optional[Dict[str, Any]]], now: datetime.datetime) -> Optional[str]:
    """Reason to hold because a recent run already found the cause, or None. A rollout is not such a cause: it is over,
    so the same error later is something else and only the daily hold applies."""
    for d in diagnoses:
        if d and d.get("during_rollout"):
            continue
        if d and str(d.get("status") or "").upper() in FOUND_DIAGNOSES:
            try:
                at = datetime.datetime.fromisoformat(str(d.get("at")).replace("Z", "+00:00"))
                age = (now - at).total_seconds() / 60.0
            except (TypeError, ValueError):
                return None
            if age >= KNOWN_CAUSE_HOLD_DAYS * 24 * 60:
                return None
            cause = re.sub(r"\s+", " ", str(d.get("root_cause") or "")).strip()[:120]
            return (f"known cause ({d.get('status')} {age / 60:.1f} h ago, held {KNOWN_CAUSE_HOLD_DAYS} d until "
                    f"fixed): {cause or 'see the diagnosis'}")
    return None


async def fresh_run_session(client: MissionLedgerClient, session_id: str, base: str,
                            supersede: bool = True) -> str:
    """
    The session a *new* mission should use. Sutram's graph thread is the session id, and its state merges
    observations and the plan, so a new run on a thread that already ran inherits the old mission (its
    tactical-planning step makes it hibernate without handing over: the 80743B4A deadlock). A session whose
    thread was already ignited is therefore never reused: the next run gets <base>-R<n>, and an unfinished
    predecessor is marked superseded.
    """
    try:
        await client.get_step_data(session_id, IGNITION_STEP)      # raises when the thread was never ignited
    except Exception:
        return session_id
    new_sid = run_session_id(base, _run_number(base, session_id) + 1)
    if await mission_record(client, new_sid):      # session_id was not the newest run after all
        new_sid = run_session_id(base, _run_number(base, await latest_run_session(client, base)) + 1)
    if not supersede:      # a thread's next turn: the previous turn keeps running and closes on its own result
        logger.info(f"🆕 [MISSION_RUN] {base}: next turn {new_sid} (previous {session_id} left as it is)")
        return new_sid
    try:
        mission = await _mission(client, session_id)
        if mission and str(mission.get("status") or "").upper() not in TERMINAL_STATUSES:
            await client.set_status(session_id, "CANCELLED", current_step=None,
                                    error=f"superseded by {new_sid}: a new mission was started for this incident")
    except Exception as e:
        logger.warning(f"⚠️ [MISSION_RUN] {session_id}: could not mark superseded ({e})")
    logger.info(f"🆕 [MISSION_RUN] {base}: {session_id} already ran in Sutram → new mission {new_sid}")
    return new_sid


async def sutram_graph_status(tenant_id: str, session_id: str) -> Optional[str]:
    """Sutram's own view of a mission (graph status, lower-case), or None if it cannot be asked."""
    from config import settings  # Dhruv's settings; imported here so this module stays importable in tests
    base = str(settings.endpoints.get("SUTRAM_BASE_URL", "http://sutram.guardianhub.com")).rstrip("/")
    try:
        async with httpx.AsyncClient(timeout=5.0) as http:
            resp = await http.get(f"{base}/api/v1/mission/{session_id}/state", headers={"X-Tenant-ID": tenant_id})
        if resp.status_code != 200:
            return None
        body = resp.json() or {}
        values = body.get("values") if isinstance(body.get("values"), dict) else body
        status = values.get("status")
        return str(status).lower() if status else None
    except Exception as e:
        logger.info(f"ℹ️ [SUTRAM_STATUS] {session_id}: Sutram not asked ({e}); keeping the ledger's view")
        return None


async def record_ignition(client: MissionLedgerClient, session_id: str, outcome: str, **detail) -> None:
    data = {"outcome": outcome, "at": _now().isoformat(), **detail}
    status = "FAILED" if outcome in ("FAILED", "DEFERRED") else ("RUNNING" if outcome == "IN_FLIGHT" else "COMPLETED")
    try:
        await client.put_step(session_id, IGNITION_STEP, status=status, attained=outcome in LIVE_OUTCOMES,
                              step_name="Sutram ignition (Dhruv)", agent_name="dhruv-service",
                              summary=f"{outcome} {detail.get('detail') or ''}"[:500], data=data)
        if outcome == "IN_FLIGHT":
            # Re-opens a mission that finished earlier (same incident seen again later): it is live again.
            await client.set_status(session_id, "RUNNING", current_step=IGNITION_STEP)
        elif outcome == "FAILED":
            await client.set_status(session_id, "FAILED", current_step=IGNITION_STEP,
                                    error=str(detail.get("detail") or "")[:1000])
    except Exception as e:
        logger.warning(f"⚠️ [IGNITION_LEDGER] {session_id}: outcome {outcome} not recorded ({e})")


def is_alert_lineage(lineage_key: Any) -> bool:
    """A Prometheus alert's family (Akshi names it alert_<rule>): lin:fam:alert_..."""
    return str(lineage_key or "").startswith("lin:fam:alert_")


async def record_still_firing(client: MissionLedgerClient, session_id: str) -> bool:
    """
    An alert re-sent while it keeps firing (Alertmanager repeat_interval) carries its old startsAt, so it is a
    replay, not a new sighting: it is not counted. It is still proof the fault is there now, so the record's
    last_seen moves on (and still_firing_at says why). Without this a fault firing for days read as "last seen
    3.3 d ago" (E86BEC30, 15 Dec). Only a run that already has a record is touched.
    """
    try:
        occ = await occurrence_state(client, session_id)
        if not occ:
            return False
        now = _now().isoformat()
        data = {**occ, "last_seen": now, "still_firing_at": now}
        await client.put_step(session_id, RECURRENCE_STEP, status="COMPLETED", attained=True,
                              step_name="Still happening (Dhruv)", agent_name="dhruv-service",
                              summary=f"{occ.get('count') or 1} occurrence(s) since {str(occ.get('first_seen'))[:16]}, "
                                      f"still firing at {now[:16]}",
                              data=data)
        return True
    except Exception as e:
        logger.warning(f"⚠️ [RECURRENCE_LEDGER] {session_id}: {e}")
        return False


async def record_recurrence(client: MissionLedgerClient, session_id: str, sighting: Dict[str, Any],
                            line_ts: Optional[datetime.datetime] = None, kind: str = "open",
                            regression: bool = False, seed: Optional[Dict[str, Any]] = None) -> int:
    """
    Add a sighting to the mission's "still happening" record and return the total count. kind: open (the run is
    live) | held (a finished run absorbing it, see hold_decision) | new_run (the sighting that starts a run: `seed`
    is the previous run's record, so a new run carries the mission's history instead of starting empty). Kept: count, first/last seen, the newest log-line
    time (replay guard), the last 200 sighting times (rate), the last SAMPLES_KEPT errors, fingerprints and
    incident ids folded in, regression flags, and the last 50 sightings as before.
    """
    try:
        occ = await occurrence_state(client, session_id) or dict(seed or {})
        now = _now().isoformat()
        items = list(occ.get("sightings") or [])
        entry = {"at": now, "kind": kind, **({"line_at": line_ts.isoformat()} if line_ts else {}),
                 **({"regression": True} if regression else {}), **sighting}
        items = (items + [entry])[-50:]
        count = int(occ.get("count") or len(occ.get("sightings") or [])) + 1
        samples = [x for x in (occ.get("samples") or []) if x != sighting.get("error")]
        if sighting.get("error"):
            samples = (samples + [sighting["error"]])[-SAMPLES_KEPT:]

        def _add(key: str, value: Any, cap: int = 20) -> List[Any]:
            vals = list(occ.get(key) or [])
            if value and value not in vals:
                vals = (vals + [value])[-cap:]
            return vals

        last_line = occ.get("last_line_ts")
        if line_ts and (not last_line or line_ts.isoformat() > str(last_line)):
            last_line = line_ts.isoformat()
        data = {
            "count": count,
            "first_seen": occ.get("first_seen") or now,
            "last_seen": now,
            "last_line_ts": last_line,
            "recent": ((occ.get("recent") or []) + [now])[-200:],
            "samples": samples,
            "fingerprints": _add("fingerprints", sighting.get("fingerprint")),
            "incident_ids": _add("incident_ids", sighting.get("incident_id")),
            "regressions": int(occ.get("regressions") or 0) + (1 if regression else 0),
            "sightings": items,
        }
        await client.put_step(session_id, RECURRENCE_STEP, status="COMPLETED", attained=True,
                              step_name="Still happening (Dhruv)", agent_name="dhruv-service",
                              summary=f"{count} occurrence(s) since {data['first_seen'][:16]}, last {now[:16]}"
                                      + (f", {data['regressions']} after a resolved run" if data["regressions"] else ""),
                              data=data)
        return count
    except Exception as e:
        logger.warning(f"⚠️ [RECURRENCE_LEDGER] {session_id}: {e}")
        return 0


async def purpose_record(tenant_id: str, purpose_code: str) -> Dict[str, Any]:
    """The tenant's purpose (title, description), {} when it cannot be read."""
    from guardianhub.agents.result_views import _headers, _registry_url
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            r = await client.get(f"{_registry_url(None)}/dpdp/purposes/{purpose_code}", headers=_headers(tenant_id))
        body = r.json() if r.status_code == 200 else {}
        return body if isinstance(body, dict) else {}
    except (httpx.HTTPError, ValueError) as e:
        logger.info(f"🧬 [PURPOSE] {purpose_code}: not read ({type(e).__name__})")
        return {}


async def record_mission_dna(client: MissionLedgerClient, session_id: str, record: Dict[str, Any],
                             purpose: Optional[str] = None) -> None:
    """The mission's DNA as a first-class ledger step: what Sutram (and anyone reading the mission) works from.
    `purpose`: the code the mission is sent to Sutram with."""
    lineage = record.get("lineage") or {}
    dna = record.get("dna_blueprint") or {}
    meta = dna.get("metadata") or {} if isinstance(dna, dict) else {}
    lex = record.get("ashtadhyayi_lexicon") or {}
    verdict = lex.get("verdict") or {}
    consensus = verdict.get("consensus") or {}
    purpose = str(lineage.get("purpose_code") or purpose or "").strip().upper()
    known = {purpose: await purpose_record(client.tenant_id, purpose)} if purpose else {}
    data = {
        # what the mission is for, its kind of work and its DNA, in words: every screen reads these
        "place": place(lineage.get("lineage_key") or record.get("pure_lineage_key"),
                       dna.get("template_id") if isinstance(dna, dict) else None,
                       dna.get("title") if isinstance(dna, dict) else None, purpose, known,
                       (lineage.get("display") or {}).get("en")),
        "evolution": meta.get("evolution"),
        "lineage_key": lineage.get("lineage_key") or record.get("pure_lineage_key"),
        "lineage_title": (lineage.get("display") or {}).get("en"),
        "lineage_source": lineage.get("resolution_source"),
        "family": lineage.get("family"),
        "template_id": dna.get("template_id") if isinstance(dna, dict) else None,
        "dna_variant": meta.get("dna_variant"),
        "dna_revision": meta.get("dna_revision"),
        "chosen_by": meta.get("chosen_by"),        # the person who chose this DNA (dna_choice.py)
        "reused": bool(meta.get("hydrated_at")),
        "fault_pattern": record.get("fault_pattern"),
        "verdict": {k: consensus.get(k) for k in ("resolved", "decided_by", "fault_class", "confidence",
                                                   "governance_tier", "severity", "reason")},
        "incident_id": verdict.get("incident_id"),
        "fingerprint": verdict.get("fingerprint"),
        "family_profile": lex.get("family_profile"),
        "blueprint": dna,
    }
    try:
        await client.put_step(session_id, DNA_STEP, status="COMPLETED", attained=True,
                              step_name="Mission DNA (Dhruv)", agent_name="dhruv-service",
                              summary=f"{data['lineage_key']} | {data['template_id']} | "
                                      f"{'reused' if data['reused'] else 'new'}"[:500],
                              data=data)
    except Exception as e:
        logger.warning(f"⚠️ [MISSION_DNA_LEDGER] {session_id}: not stored ({e})")


def classify(response: Dict[str, Any]) -> str:
    """Sutram's answer → IGNITED / HIBERNATING / WAITING / STOPPED (anything else that came back 2xx counts as IGNITED)."""
    body = (response or {}).get("sutram_response") or {}
    said = body.get("mission") if isinstance(body, dict) else None
    outcome = {"MISSION_WAITING": WAITING, "MISSION_STOPPED": "STOPPED"}.get((said or {}).get("status"))
    if outcome:
        return outcome
    text = str(body)[:4000].upper()
    if "MISSION_HIBERNATING" in text or "HIBERNATING" in text:
        return "HIBERNATING"
    return "IGNITED"


async def ignite_all(items: List[Dict[str, Any]], ignite: Callable[[Dict[str, Any]], Awaitable[Dict[str, Any]]],
                     heartbeat: Callable[[str], None]) -> Dict[str, Dict[str, Any]]:
    """
    items: [{"entity_key", "session_id", "envelope", "client"}]. Returns {entity_key: {"outcome", "session_id", ...}}.
    """
    sem = asyncio.Semaphore(CONCURRENCY)
    breaker = {"consecutive": 0}
    outcomes: Dict[str, Dict[str, Any]] = {}

    async def _one(item: Dict[str, Any]) -> None:
        key, sid, client = item["entity_key"], item["session_id"], item["client"]
        async with sem:
            if breaker["consecutive"] >= BREAKER_FAILURES:
                outcomes[key] = {"outcome": "DEFERRED", "session_id": sid,
                                 "detail": f"circuit open after {breaker['consecutive']} consecutive failures"}
                await record_ignition(client, sid, "DEFERRED", detail=outcomes[key]["detail"])
                return
            await record_ignition(client, sid, "IN_FLIGHT")
            detail, outcome = None, "FAILED"
            for attempt in range(1, MAX_ATTEMPTS + 1):
                heartbeat(f"Igniting Sutram {sid} (attempt {attempt})")
                try:
                    resp = await ignite(item["envelope"])
                    outcome, detail = classify(resp), None
                    break
                except httpx.HTTPStatusError as e:
                    code = e.response.status_code
                    detail = f"HTTP {code}: {e.response.text[:400]}"
                    if code in TRANSIENT_HTTP and attempt < MAX_ATTEMPTS:
                        await asyncio.sleep(2 ** attempt)
                        continue
                    outcome = "FAILED"
                    break
                except httpx.ReadTimeout as e:
                    # The request reached Sutram and its graph may still be running: never start it again now.
                    outcome, detail = "TIMED_OUT", f"read timeout: {e}"
                    break
                except (httpx.ConnectError, httpx.ConnectTimeout, httpx.RemoteProtocolError, httpx.PoolTimeout) as e:
                    detail = f"{type(e).__name__}: {e}"
                    if attempt < MAX_ATTEMPTS:
                        await asyncio.sleep(2 ** attempt)
                        continue
                    outcome = "FAILED"
                    break
                except Exception as e:
                    outcome, detail = "FAILED", f"{type(e).__name__}: {e}"
                    break
            breaker["consecutive"] = 0 if outcome in LIVE_OUTCOMES else breaker["consecutive"] + 1
            outcomes[key] = {"outcome": outcome, "session_id": sid, "detail": detail}
            await record_ignition(client, sid, outcome, detail=detail)
            log = logger.info if outcome in LIVE_OUTCOMES else logger.warning
            log(f"{'✅' if outcome in LIVE_OUTCOMES else '💥'} [SUTRAM_IGNITION_OUTCOME] {sid} | {outcome}"
                + (f" | {detail[:200]}" if detail else ""))

    async def _beat() -> None:
        while True:
            await asyncio.sleep(10.0)
            try:
                heartbeat(f"Igniting Sutram missions: {len(outcomes)}/{len(items)} done")
            except Exception:
                return

    beat = asyncio.create_task(_beat())
    try:
        await asyncio.gather(*[_one(i) for i in items])
    finally:
        beat.cancel()
    return outcomes


# ------------------------------------------------------------------------------------------ recurrence modes
# What a repeat signal means is the DNA's call (metadata.recurrence, docs/plans/active/mission-views-from-dna-2026-12-20.md
# step 6), never the mission kind's:
#   sightings  one mission per (lineage, workload); repeats are sightings; after a resolved run, a regression (above)
#   thread     one mission per (lineage, thread key); each new signal is a new turn (run), never a regression; the
#              same signal again (its reference already a turn) is a duplicate
#   none       one mission per signal (its reference); the same signal again is a duplicate
try:
    from guardianhub.sentinels.dna import recurrence_of as _sdk_recurrence_of
except ImportError:  # SDK older than 0.1.814
    _sdk_recurrence_of = None


def recurrence_of(record: Dict[str, Any]) -> Dict[str, Any]:
    """{mode, key} for one resolved record: what the analyze step rendered from the declared DNA for this record
    (record['recurrence']), else what its blueprint declares, else sightings."""
    rec = record.get("recurrence") if isinstance(record, dict) else None
    if isinstance(rec, dict) and rec.get("mode") in ("sightings", "thread", "none"):
        key = rec.get("key") if isinstance(rec.get("key"), str) and rec.get("key", "").strip() else None
        if rec["mode"] == "thread" and not key:
            return {"mode": "none", "key": None}
        return {"mode": rec["mode"], "key": key}
    blueprint = record.get("dna_blueprint") if isinstance(record, dict) else None
    if _sdk_recurrence_of and isinstance(blueprint, dict):
        return _sdk_recurrence_of(blueprint)
    return {"mode": "sightings", "key": None}


def thread_base(template_prefix: str, lineage_key: Optional[str], thread_key: str) -> str:
    """Session base of one thread: <TEMPLATE>-DNA-<hash(lineage|thread|key)>, apart from any workload's base."""
    digest = hashlib.sha1(f"{lineage_key or ''}|thread|{thread_key}".encode()).hexdigest()[:8].upper()
    return f"{template_prefix}-DNA-{digest}"


async def thread_turns(client: MissionLedgerClient, session_id: str) -> Dict[str, Any]:
    """The turns record of a thread's latest run ({} if none)."""
    try:
        data = await client.get_step_data(session_id, THREAD_STEP)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


async def record_turn(client: MissionLedgerClient, session_id: str, mode: str, thread_key: Optional[str],
                      reference: Optional[str], seed: Optional[Dict[str, Any]] = None) -> int:
    """Write the new run's turns record, carrying the thread's earlier references; returns the turn number."""
    try:
        prev = dict(seed or {})
        refs = [r for r in (prev.get("refs") or []) if r != reference]
        refs = (refs + ([reference] if reference else []))[-200:]
        now = _now().isoformat()
        n = int(prev.get("turns") or 0) + 1
        data = {"mode": mode, "thread_key": thread_key, "turns": n, "refs": refs,
                "first_at": prev.get("first_at") or now, "last_at": now, "reference": reference}
        await client.put_step(session_id, THREAD_STEP, status="COMPLETED", attained=True,
                              step_name="Thread turns (Dhruv)", agent_name="dhruv-service",
                              summary=(f"turn {n} of thread {thread_key}" if mode == "thread"
                                       else f"one-off signal {reference}"), data=data)
        return n
    except Exception as e:
        logger.warning(f"⚠️ [THREAD_LEDGER] {session_id}: {e}")
        return 0
