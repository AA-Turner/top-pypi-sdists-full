"""
A stopped mission does no more work.

Whoever stops one (a person withdrawing their consent, an operator) marks it CANCELLED in the mission ledger with an
error that starts with "Stopped". Until 23 Dec that was only a label: no worker read it, and a run still going finished
its work and wrote its own ending over it. Now every worker (MuscleFactory) asks the ledger before each activity of a
mission, and a stopped mission's activity fails at once, without retries. The activity already running when the mission
is stopped ends by itself.

The check fails open: if the ledger can't be read, the work goes on. What a withdrawal protects is also refused where
it is kept: tool-registry gives agents no files without consent, and mailroom sends no mail for a stopped mission.
"""
import time
from typing import Any, Dict, List, Mapping, Optional, Tuple

from guardianhub import get_logger

logger = get_logger(__name__)

CANCELLED = "CANCELLED"
STOPPED = "Stopped"                 # how the ledger's error starts when a mission was stopped, not merely tidied away
MISSION_STOPPED = "MissionStopped"  # the activity failure's type
TTL_S = 5.0
READ_TIMEOUT_S = 3.0
# Bookkeeping that may still run: the ledger keeps the stop whatever they say
ALWAYS = frozenset({"mission_ledger_open", "mission_ledger_close", "post_mission_events", "record_mission_scores",
                    "check_mission_budget", "collect_mission_evaluations"})

_seen: Dict[Tuple[str, str], Tuple[float, Optional[Mapping]]] = {}      # the mission as the ledger last gave it


def stopped_reason(mission: Any) -> Optional[str]:
    """Why a mission (a ledger row, or its dict) was stopped; None when it was not."""
    get = mission.get if isinstance(mission, Mapping) else lambda k: getattr(mission, k, None)
    if mission is None or str(get("status") or "").upper() != CANCELLED:
        return None
    error = str(get("error") or "")
    return error if error.startswith(STOPPED) else None


async def read_mission(tenant_id: str, session_id: str) -> Optional[Mapping]:
    """The mission from the ledger, kept for a few seconds; None when the ledger does not know it. Raises when the
    ledger can't be read."""
    key, now = (str(tenant_id), str(session_id)), time.monotonic()
    hit = _seen.get(key)
    if hit and now - hit[0] < TTL_S:
        return hit[1]
    from guardianhub.agents.mission_ledger import MissionLedgerClient
    row = await MissionLedgerClient(key[0], timeout=READ_TIMEOUT_S).get_mission(key[1])
    mission = {k: row.get(k) for k in ("status", "error", "masking")} if row else None
    if len(_seen) > 2000:
        _seen.clear()
    _seen[key] = (now, mission)
    return mission


async def why_stopped(tenant_id: Optional[str], session_id: Optional[str]) -> Optional[str]:
    """Why this mission was stopped, from the ledger; None when it was not, or not known."""
    if not (tenant_id and session_id):
        return None
    try:
        return stopped_reason(await read_mission(tenant_id, session_id))
    except Exception as e:
        logger.debug(f"[MISSION_STOP] {session_id}: not checked: {type(e).__name__}")
        return None


def _plain(value: Any) -> Dict[str, Any]:
    if isinstance(value, dict):
        return value
    return {k: getattr(value, k, None) for k in ("session_id", "correlation_id", "tenant_id", "metadata",
                                                 "mission_request", "mission_board",
                                                 "mission_request_id")} if hasattr(value, "__dict__") else {}


def mission_of(args: Any) -> Tuple[Optional[str], List[str]]:
    """(tenant, the missions) an activity's input names: its own session and the mission it works for. Never the parent
    session: a rerun's parent is the run it replaced, which was itself stopped."""
    first = _plain(args[0]) if isinstance(args, (list, tuple)) and args else {}
    parts = [first] + [_plain(first.get(k)) for k in ("mission_request", "mission_board", "metadata")]
    parts += [_plain(p.get("metadata")) for p in parts[1:3]]
    sessions = [str(p[k]) for p in parts for k in ("session_id", "mission_request_id", "correlation_id") if p.get(k)]
    tenant = next((str(p["tenant_id"]) for p in parts if p.get("tenant_id")), None)
    if tenant is None and sessions:
        try:
            from guardianhub.agents.workflows.temporal_interceptors import X_TENANT_ID
            tenant = X_TENANT_ID.get()
        except Exception:
            tenant = None
    return tenant, list(dict.fromkeys(sessions))[:3]


try:
    from temporalio import activity as _activity
    from temporalio import worker as _worker
    from temporalio.exceptions import ApplicationError

    class MissionStopInterceptor(_worker.Interceptor):
        """Refuses the activities of a stopped mission (see the module doc)."""

        def intercept_activity(self, next: _worker.ActivityInboundInterceptor) -> _worker.ActivityInboundInterceptor:
            return _MissionStopActivity(next)

    class _MissionStopActivity(_worker.ActivityInboundInterceptor):
        async def execute_activity(self, input: _worker.ExecuteActivityInput) -> Any:
            try:
                name = _activity.info().activity_type
            except Exception:
                name = getattr(input.fn, "__name__", "")
            tenant, sessions = mission_of(input.args)
            if name not in ALWAYS:
                for session in sessions:
                    reason = await why_stopped(tenant, session)
                    if reason:
                        logger.info(f"🛑 [MISSION_STOP] {session}: '{name}' not run ({reason})")
                        raise ApplicationError(reason, type=MISSION_STOPPED, non_retryable=True)
            # The model calls made inside are masked as this mission's purpose says (guardianhub.privacy)
            from guardianhub.privacy import masking_for
            with masking_for(tenant, *sessions):
                return await super().execute_activity(input)
except ImportError:                                   # temporalio not installed: the helpers above still work
    MissionStopInterceptor = None  # type: ignore
