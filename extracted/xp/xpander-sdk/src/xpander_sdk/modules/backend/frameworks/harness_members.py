"""Harness sub-agents of an agno team run as platform tasks on the fleet, never in-process."""

import asyncio
import threading
from typing import Any, Dict, Optional

from loguru import logger

from xpander_sdk.models.frameworks import is_harness_framework
from xpander_sdk.modules.tasks.models.task import AgentExecutionStatus
from xpander_sdk.utils.event_loop import run_sync

HARNESS_MEMBER_TOOL_NAME = "send_request"
HARNESS_MEMBER_POLL_SECONDS = 2.0
HARNESS_MEMBER_WAIT_SECONDS = 60 * 60
HARNESS_MEMBER_MAX_RELOAD_FAILURES = 5
# every Nth poll re-reads the leader's run, so a stopped leader stops its harness child
HARNESS_MEMBER_LEADER_CHECK_EVERY = 5

_TERMINAL_STATUSES = {
    AgentExecutionStatus.Completed,
    AgentExecutionStatus.Error,
    AgentExecutionStatus.Failed,
    AgentExecutionStatus.Stopped,
}


def is_harness_member(sub_agent: Any) -> bool:
    """True when a team's sub-agent runs on the harness fleet instead of the leader's agno process."""
    return is_harness_framework(getattr(sub_agent, "framework", None))


def _member_description(sub_agent: Any) -> str:
    description = getattr(sub_agent, "description", None)
    if description:
        return description
    instructions = getattr(sub_agent, "instructions", None)
    return getattr(instructions, "description", None) or ""


def _status(task: Any) -> Optional[AgentExecutionStatus]:
    status = getattr(task, "status", None)
    try:
        return AgentExecutionStatus(status) if status is not None else None
    except ValueError:
        return None


async def _leader_has_ended(task: Optional[Any]) -> bool:
    """True when the leader's run has reached a terminal status, read from a fresh copy so the run's own object is untouched."""
    task_id = getattr(task, "id", None)
    configuration = getattr(task, "configuration", None)
    if not task_id or configuration is None:
        return False
    try:
        from xpander_sdk.core.state import State
        from xpander_sdk.modules.tasks.tasks_module import Tasks

        # a Task built on a configuration becomes its state.task; a private state keeps the run's own task in place
        isolated = configuration.model_copy(update={"state": State()})
        leader = await Tasks(configuration=isolated).aget(task_id=task_id)
    except Exception as e:
        logger.debug(f"harness member: leader status check of {task_id} failed: {e}")
        return False
    return _status(leader) in _TERMINAL_STATUSES


async def _wait_for_task(
    child: Any, wait_seconds: float, poll_seconds: float, leader_task: Optional[Any] = None
) -> str:
    """'done' at a terminal status, 'paused' when the task waits for a person, 'lost' when it cannot be read, 'leader_ended' when the leader's run ended, 'running' past the wait."""
    loop = asyncio.get_running_loop()
    deadline = loop.time() + wait_seconds
    failures = 0
    polls = 0
    while True:
        status = _status(child)
        if status in _TERMINAL_STATUSES:
            return "done"
        # a harness turn held on an approval, a question or a wait stays executing and says so in internal_status
        if status == AgentExecutionStatus.Paused or getattr(child, "internal_status", None) == "awaiting_input":
            return "paused"
        if loop.time() >= deadline:
            return "running"
        polls += 1
        if polls % HARNESS_MEMBER_LEADER_CHECK_EVERY == 0 and await _leader_has_ended(leader_task):
            return "leader_ended"
        await asyncio.sleep(poll_seconds)
        try:
            await child.areload()
            failures = 0
        except Exception as e:
            failures += 1
            logger.warning(f"harness member: status check of task {getattr(child, 'id', None)} failed ({failures}): {e}")
            if failures >= HARNESS_MEMBER_MAX_RELOAD_FAILURES:
                return "lost"


async def _stop_child(child: Any) -> None:
    try:
        await child.astop()
    except Exception as e:
        logger.warning(f"harness member: stopping task {getattr(child, 'id', None)} failed: {e}")


def build_harness_member_args(
    sub_agent: Any,
    task: Optional[Any],
    leader_name: Optional[str] = None,
    is_async: bool = True,
    wait_seconds: float = HARNESS_MEMBER_WAIT_SECONDS,
    poll_seconds: float = HARNESS_MEMBER_POLL_SECONDS,
) -> Dict[str, Any]:
    """Member args for a harness sub-agent: one tool that runs each request as a task on that agent and returns its answer."""
    name = sub_agent.name
    # one conversation per member per run, so a follow-up request keeps the agent's context
    conversation: Dict[str, Optional[str]] = {"task_id": None}
    run_input = getattr(task, "input", None) if task is not None else None

    async def _send(request: str) -> str:
        try:
            child = await sub_agent.acreate_task(
                prompt=request,
                existing_task_id=conversation["task_id"],
                user_details=getattr(run_input, "user", None),
                principal=getattr(run_input, "principal", None),
                user_oidc_token=getattr(task, "user_oidc_token", None),
                title=f"Request from {leader_name}" if leader_name else None,
            )
        except Exception as e:
            logger.warning(f"harness member: creating a task on {getattr(sub_agent, 'id', None)} failed: {e}")
            reason = " ".join(str(e).split())[:200]
            return f"{name} could not take this request right now ({reason}). Answer with what you have."
        conversation["task_id"] = child.id
        try:
            outcome = await _wait_for_task(child, wait_seconds, poll_seconds, leader_task=task)
        except asyncio.CancelledError:
            await _stop_child(child)
            raise
        if outcome == "leader_ended":
            await _stop_child(child)
            conversation["task_id"] = None
            return f"The team's run ended, so {name} stopped task {child.id}."
        if outcome != "done":
            # the conversation is still busy, so the next request opens a new one
            conversation["task_id"] = None
        if outcome == "running":
            return (
                f"{name} is still working on this in task {child.id}. "
                "Answer with what you have now and say that the rest arrives in that task."
            )
        if outcome == "paused":
            return (
                f"{name} is waiting for a person to answer in task {child.id}. "
                "Answer with what you have now and point to that task."
            )
        if outcome == "lost":
            return f"{name} took the request in task {child.id}. Answer with what you have now and point to that task."
        result = getattr(child, "result", None) or ""
        if _status(child) == AgentExecutionStatus.Completed:
            return result or f"{name} finished the request with no text to return."
        reason = result or _status(child).value
        return f"{name} ended this request without an answer ({reason}). Answer with this outcome."

    doc = (
        f"Send a request to {name} and return its answer.\n\n"
        "Args:\n"
        f"    request: the full request, with every detail {name} needs to do the work."
    )

    # one request at a time per member: overlapping calls would share one conversation and cross answers
    if is_async:
        lock = asyncio.Lock()

        async def send_request(request: str) -> str:
            async with lock:
                return await _send(request)

    else:
        sync_lock = threading.Lock()

        def send_request(request: str) -> str:
            with sync_lock:
                return run_sync(_send(request))

    send_request.__doc__ = doc

    from agno.tools import tool

    return {
        "id": sub_agent.id,
        "name": name,
        "description": _member_description(sub_agent),
        "instructions": (
            f"You connect the team to {name}, an agent that does its work in its own environment. "
            f"For each request, call {HARNESS_MEMBER_TOOL_NAME} once with the full request, "
            "then answer with what it returns, unchanged."
        ),
        "tools": [tool(name=HARNESS_MEMBER_TOOL_NAME)(send_request)],
        "markdown": True,
    }
