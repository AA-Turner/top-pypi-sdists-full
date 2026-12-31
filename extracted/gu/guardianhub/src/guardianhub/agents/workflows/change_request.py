"""
Runs a step that may need a person's approval first (inside an agent's intervention workflow; see agents/change_gate.py).
dispatch_temporal_step does this for every agent that uses it. An agent with a dispatcher of its own calls:

    result = await with_approval(lambda args: run_the_activity(args), request.session_id)

`run` takes the arguments to add to the step's tool_args ({} the first time, then {"approval": {...}}). A step that waits has
not run, so running it again repeats nothing.
"""
from __future__ import annotations

import asyncio
from datetime import timedelta
from typing import Any, Awaitable, Callable, Dict

from temporalio import workflow

from guardianhub.agents import change_gate

REQUEST_SIGNAL = "change_request_signal"
MAX_ASKS = 3                                    # an approved attempt that was cut off asks again, not for ever
ANSWER_WITHIN = timedelta(days=8)               # the mission gives up long before; this is for a mission that is gone


async def ask(asked: Dict[str, Any], session_id: str) -> Dict[str, Any]:
    """Asks the mission for a decision and waits for it: {approved, approval_id, by, why}."""
    from guardianhub.agents.workflows.utils import end_if_cancelled
    approval_id = str(workflow.uuid4())
    reply, got = f"change_decision:{approval_id}", {}

    def decided(answer: Dict[str, Any]) -> None:
        got.setdefault("answer", answer if isinstance(answer, dict) else {})
    workflow.set_signal_handler(reply, decided)
    try:
        await workflow.get_external_workflow_handle(f"mission-{session_id}").signal(
            REQUEST_SIGNAL, {"request": asked, "approval_id": approval_id, "reply_to": workflow.info().workflow_id, "reply": reply})
        await workflow.wait_condition(lambda: "answer" in got, timeout=ANSWER_WITHIN)
    except asyncio.TimeoutError:
        return {"approved": False, "why": "nobody approved it"}
    except Exception as e:
        end_if_cancelled(e)
        workflow.logger.warning(f"⚠️ [CHANGE] {session_id}: the mission could not be asked: {type(e).__name__}")
        return {"approved": False, "why": "it needs a person's approval, and the mission could not be asked for one"}
    finally:
        workflow.set_signal_handler(reply, None)
    return got["answer"]


async def with_approval(run: Callable[[Dict[str, Any]], Awaitable[Any]], session_id: str) -> Any:
    result = await run({})
    for _ in range(MAX_ASKS):
        asked = change_gate.waiting(result)
        if not asked:
            return result
        answer = await ask(asked, session_id)
        if answer.get("approved") is not True:
            return change_gate.refused(result, str(answer.get("why") or "nobody approved it"))
        result = await run({"approval": {"approval_id": answer.get("approval_id"), "approved_by": answer.get("by"),
                                         "action": asked.get("tool")}})
    return change_gate.refused(result, "it was approved but could not be carried out") if change_gate.waiting(result) else result
