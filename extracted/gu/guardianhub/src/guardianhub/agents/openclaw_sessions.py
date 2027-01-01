"""
The OpenClaw sessions a mission opened, kept in its ledger, so that none goes on working for nobody.

An OpenClaw session runs on by itself: when the worker that opened it restarted, gave up or was cancelled, the session
kept its commands and its model calls (aiops, 23 Dec: 4086CC48-R2's old session worked next to the rerun's for 90 s).
run_agent_task (guardianhub.clients.gateway_interrogator_spark) uses this module, so every agent has it:

    before a task is sent    its key is written to the mission's ledger (the step lifecycle.openclaw.<step>), and the
                             sessions an earlier attempt at the same step left working are aborted
    when the task ends       answered: noted as answered; no answer, an error, a cancelled activity: aborted
    when a mission stops     stop_sessions aborts all it left (POST /v1/mission/stop, specialist_base.py)

"Ended" is only said when OpenClaw answers that nothing runs in the session. The ledger is asked, never relied on: a
task is sent also when its key cannot be written.
"""
import asyncio
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable, Dict, List, Optional

from guardianhub import get_logger
from guardianhub.agents.mission_stop import Work

logger = get_logger(__name__)

STEP_PREFIX = "lifecycle.openclaw."
WORKING, ANSWERED, ENDED, UNCONFIRMED = "working", "answered", "ended", "unconfirmed"     # unconfirmed: aborted, but
DONE = (ANSWERED, ENDED)                                                                 # OpenClaw did not confirm
ABORT_ASKS = 4
ABORT_PAUSE_S = 0.5
ABORT_LIMIT_S = 20.0
KEPT = 20                                   # sessions remembered for one step

_live: set = set()                          # the sessions this process is waiting for: never an earlier attempt's
Call = Callable[..., Awaitable[Dict[str, Any]]]


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _ledger(tenant: str) -> Any:
    from guardianhub.agents.mission_ledger import MissionLedgerClient
    return MissionLedgerClient(tenant, timeout=5.0)


def step_of(work: Work) -> str:
    return f"{STEP_PREFIX}{work.step}"[:255]


async def abort(call: Call, key: str) -> str:
    """Abort what runs in a session, and its queued messages: ENDED once OpenClaw says that nothing runs in it."""
    async def ask() -> str:
        for n in range(ABORT_ASKS):
            answer = await call("sessions.abort", {"key": key, "clearQueued": True})
            status = ((answer or {}).get("payload") or {}).get("status")
            if (answer or {}).get("ok") and status == "no-active-run":
                return ENDED
            if n + 1 < ABORT_ASKS:
                await asyncio.sleep(ABORT_PAUSE_S)
        logger.warning(f"⚠️ [OPENCLAW_ABORT] {key}: not confirmed: {str((answer or {}).get('error') or status)[:200]}")
        return UNCONFIRMED
    try:
        return await asyncio.wait_for(ask(), ABORT_LIMIT_S)
    except Exception as e:
        logger.warning(f"⚠️ [OPENCLAW_ABORT] {key}: not confirmed: {type(e).__name__}: {str(e)[:200]}")
        return UNCONFIRMED


async def _read(ledger: Any, session: str, step: str) -> List[Dict[str, Any]]:
    row = await ledger.find_step(session, step)
    data = (row or {}).get("data")
    found = data.get("sessions") if isinstance(data, dict) else None
    return [dict(s) for s in found or [] if isinstance(s, dict) and s.get("key")]


async def _write(ledger: Any, session: str, step: str, sessions: List[Dict[str, Any]]) -> None:
    sessions = [s for s in sessions if s.get("state") in DONE][-KEPT:] + [s for s in sessions if s.get("state") not in DONE]
    open_ = sum(1 for s in sessions if s.get("state") not in DONE)
    await ledger.put_step(session, step, status="COMPLETED", step_name="OpenClaw sessions",
                          summary=f"{len(sessions)} session(s), {open_} working or not confirmed as ended", data={"sessions": sessions})


async def begin(call: Call, work: Optional[Work], key: str) -> None:
    """Before a task is sent: abort what an earlier attempt at this step left, and note the new session."""
    _live.add(key)
    if work is None:
        return
    try:
        ledger, step = _ledger(work.tenant), step_of(work)
        sessions = await _read(ledger, work.session, step)
        for s in sessions:
            if s.get("state") not in DONE and s["key"] not in _live:
                s.update(state=await abort(call, s["key"]), at=_now(), why="the step was run again")
                logger.info(f"🧹 [OPENCLAW_LEFTOVER] {work.session}: {s['key']} of an earlier attempt: {s['state']}")
        await _write(ledger, work.session, step, [s for s in sessions if s["key"] != key]
                     + [{"key": key, "state": WORKING, "at": _now()}])
    except Exception as e:
        logger.warning(f"⚠️ [OPENCLAW_SESSIONS] {work.session}: {key} not noted: {type(e).__name__}: {str(e)[:200]}")


async def finish(call: Call, work: Optional[Work], key: str, why: Optional[str]) -> None:
    """When a task ended. `why`: it ended without its answer, so whatever still runs in the session is aborted."""
    try:
        state = ANSWERED
        if why is not None:
            state = await abort(call, key)
            logger.info(f"🧹 [OPENCLAW_ABORT] {key}: {state} ({why})")
        if work is None:
            return
        ledger, step = _ledger(work.tenant), step_of(work)
        sessions = [s for s in await _read(ledger, work.session, step) if s["key"] != key]
        await _write(ledger, work.session, step, sessions + [
            {"key": key, "state": state, "at": _now(), **({"why": why[:300]} if why else {})}])
    except Exception as e:
        logger.warning(f"⚠️ [OPENCLAW_SESSIONS] {key}: its end not noted: {type(e).__name__}: {str(e)[:200]}")
    finally:
        _live.discard(key)


async def stop_sessions(tenant: str, session: str, why: str, client: Any = None) -> List[Dict[str, Any]]:
    """Abort every OpenClaw session this mission has not ended: [{"key", "state"}]. Raises when the ledger or OpenClaw
    cannot be reached: then nothing is known, and the caller asks again."""
    ledger = _ledger(tenant)
    steps = [str(r.get("step_id")) for r in await ledger.list_steps(session)
             if str(r.get("step_id") or "").startswith(STEP_PREFIX)]
    found = {step: await _read(ledger, session, step) for step in steps}
    if not any(s.get("state") not in DONE for sessions in found.values() for s in sessions):
        return [{"key": s["key"], "state": s["state"]} for sessions in found.values() for s in sessions]
    if client is None:
        from guardianhub.clients.gateway_interrogator_spark import GatewayInterrogatorSpark
        client = GatewayInterrogatorSpark(tenant)
    try:
        registered = await client.register_self_with_gateway()
        if not (registered or {}).get("ok"):
            raise ConnectionError(f"OpenClaw handshake failed: {str((registered or {}).get('error'))[:200]}")
        for step, sessions in found.items():
            left = [s for s in sessions if s.get("state") not in DONE]
            for s in left:
                s.update(state=await abort(client._call, s["key"]), at=_now(), why=why[:300])
            if left:
                await _write(ledger, session, step, sessions)
    finally:
        try:
            await client.disconnect()
        except Exception:
            pass
    return [{"key": s["key"], "state": s["state"]} for sessions in found.values() for s in sessions]
