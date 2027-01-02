import asyncio
import json
from datetime import timedelta
from typing import Any, Awaitable, Callable, Dict, List, Optional
from temporalio.common import RetryPolicy
from temporalio.exceptions import ActivityError, ApplicationError, ChildWorkflowError, is_cancelled_exception

from guardianhub.models.template.agent_plan import MissionRequest, MacroPlan, SovereignStep
from temporalio import workflow

# Keep infrastructure logs uniform across your cluster lanes
logger = workflow.logger
from functools import wraps
from typing import Callable, Dict, Any


def ashtadhyayi_tool(
        dhatu_root: str,
        karaka_role: str,
        asset_domain: str,
        governance_tier: str,
        action_directive: str,
        subsequent_root: str = None,
        default_args: Dict[str, Any] = None
):
    """Decorator to annotate Python MCP tools with native Pāṇinian grammar metadata."""
    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            return await func(*args, **kwargs)

        wrapper._ashtadhyayi_meta = {
            "tool_id": func.__name__,
            "dhatu_root": dhatu_root,
            "karaka_role": karaka_role,
            "asset_domain": asset_domain,
            "governance_tier": governance_tier,
            "action_directive": action_directive,
            "subsequent_root": subsequent_root,
            "default_args": default_args or {}
        }
        return wrapper
    return decorator


DEFAULT_NON_RETRYABLE = ["HTTPStatusError", "ValidationError", "ValueError"]


# Child-workflow statuses that mean the child did not do its job (see dispatch_temporal_step)
CHILD_FAILED_STATUSES = ("FAILED", "PARTIAL", "ERROR")


# An intervention that ends with one of these stopped before its plan did (see with_unfinished_steps)
INTERVENTION_STOPPED_STATUSES = ("FAILED", "ERROR")

# How an activity fails when its worker stops under it: Temporal's own notice, or the CancelledError the activity
# raised as the worker cancelled it. A cancelled mission is different: its cause is not an ApplicationError.
WORKER_STOPPED_TYPES = ("WorkerShutdown", "CancelledError")


def _causes(error: BaseException) -> List[BaseException]:
    out: List[BaseException] = []
    while error is not None and error not in out and len(out) < 10:
        out.append(error)
        error = getattr(error, "cause", None) or error.__cause__
    return out


def worker_stopped(error: BaseException) -> bool:
    """The step was cut off because its worker stopped (a rebuild, a restart), not because it went wrong."""
    return isinstance(error, ActivityError) and any(
        isinstance(c, ApplicationError) and c.type in WORKER_STOPPED_TYPES for c in _causes(error))


def _cancel_requested() -> bool:
    try:
        return workflow.cancellation_reason() is not None
    except Exception:                                  # not in a workflow, or a client without it
        return False


def end_if_cancelled(error: Optional[BaseException] = None) -> None:
    """
    Call first in an `except Exception` around an activity or a child workflow, and after a child workflow returned
    (one that caught its own cancellation returns a report): ends the workflow when it was cancelled.
    A cancelled workflow that waits for an activity or a child does not see a CancelledError but an ActivityError or a
    ChildWorkflowError, which `except Exception` catches like any failure: the workflow went on to its next step, its
    debrief and its callback. A worker that stopped under the activity is not a cancellation (see worker_stopped).
    """
    if (error is not None and is_cancelled_exception(error)) or _cancel_requested():
        raise asyncio.CancelledError("the workflow was cancelled") from error


def failure_reason(error: BaseException) -> str:
    """Why a step failed, in words. str(ActivityError) is only "Activity task failed"; the reason is its cause."""
    if worker_stopped(error):
        why = "its worker stopped (restart or rebuild) before it finished"
    else:
        last = _causes(error)[-1]
        why = str(last) or getattr(last, "type", None) or type(last).__name__
    step = getattr(error, "activity_type", None)
    return f"{step}: {why}" if step else why


def with_unfinished_steps(step_reports: Any, plan_steps: Any, status: Any, error: Any = None) -> List[Any]:
    """
    The reports of an intervention that stopped early, plus one "not attained, not performed" report for each planned
    step that never reported. Without them only the finished steps were counted: a run whose investigation was cut
    off closed as COMPLETED (22 Dec). An intervention that did not stop early keeps its reports as they are.
    """
    reports = list(step_reports or [])
    if str(status or "").upper() not in INTERVENTION_STOPPED_STATUSES:
        return reports

    def get(obj, key):
        return obj.get(key) if isinstance(obj, dict) else getattr(obj, key, None)

    reported = {get(r, "step_id") for r in reports}
    missing = [get(s, "step_id") for s in plan_steps or [] if get(s, "step_id") not in reported]
    if not missing and all(get(r, "attained") for r in reports):
        missing = ["intervention"]          # every step reported and it still failed: something must say so
    reason = f"no result: the intervention stopped early ({error or 'no reason given'})"
    return reports + [{"step_id": sid, "attained": False,
                       "data": {"status": "NOT_FINISHED", "performed": False, "reason": reason}} for sid in missing]


def left_unfinished(step_reports: Any) -> tuple:
    """
    (the reports, why the work is not finished or None).

    A step says that its work is not finished with `unfinished: "<why>"` in its data: a client did not answer, a
    hold could not be confirmed. Any agent may; the SDK reads it once, here. Such a step is not attained, whatever
    its `attained` says: an unanswered GST return counted as done and its mission closed as COMPLETED.
    """
    reports, why = [], []
    for r in step_reports or []:
        data = r.get("data") if isinstance(r, dict) else getattr(r, "data", None)
        said = data.get("unfinished") if isinstance(data, dict) else None
        if isinstance(said, str) and said.strip():
            r = {**(r if isinstance(r, dict) else r.model_dump()), "attained": False}
            why.append(str(said).strip().rstrip("."))
        reports.append(r)
    return reports, ("; ".join(dict.fromkeys(why))[:400] or None)


def outcome_status(attained: List[bool], nothing_changed: bool = False, unfinished: Optional[str] = None) -> str:
    """A mission's own final status, from whether each step was attained. Open work is not a failure: part of it is
    ready, or nobody answered yet. `nothing_changed`: every step passed, and the fault it was asked to repair is as
    it was."""
    if all(attained):
        return "PARTIAL" if nothing_changed else "COMPLETED"
    return "PARTIAL" if unfinished or any(attained) else "FAILED"


def closing(result: Any) -> tuple:
    """(ledger status, note) of a mission that ran to its end, from its result. Partly done work closes as PARTIAL:
    it used to close as COMPLETED with a note, and only readers that looked at the note knew."""
    result = result or {}
    status = str(result.get("status") or "COMPLETED").upper()
    if status == "PARTIAL":
        return status, (f"Not finished: {result['unfinished']}" if result.get("unfinished")
                        else "Partial success: not every plan step attained its objective")
    if status == "HALTED":
        by = "the planner" if result.get("halted_by") == "planner" else "tactical audit"
        return "FAILED", f"Halted by {by}: {result.get('reason', '')}"
    return status, None


async def dispatch_temporal_step(step: SovereignStep, mission_board: Dict[str, Any], request: MissionRequest, *,
                                 default_timeout_seconds: int = 300, default_retry_attempts: int = 3,
                                 heartbeat_seconds: Optional[int] = 60,
                                 non_retryable_error_types: Optional[List[str]] = None,
                                 include_mission_request: bool = False,
                                 activity: Optional[str] = None) -> Any:
    """
    Unified Dispatch Engine: runs one plan step - a child workflow (intervention_workflow_name) or an activity
    (tool_name) - from an isolated step definition and board snapshot.

    Per step (tool_args): timeout_seconds, retry_attempts, task_queue (child workflow), and
        rerun_on_restart    true: run the activity once more if its worker stopped under it. Only for steps that are
                            safe to repeat (read-only); the default is to fail, as the step may have changed something.
        remote_task_queue   run the activity on another agent's task queue (same Temporal namespace), e.g.
                            aiops-service asking Akshi's fault_recurrence_check on prod-akshi-task-queue. Bounded:
                            if that agent's worker does not pick it up within 2 min the step fails instead of waiting.
    Per agent (keyword defaults, or step_dispatcher(...)): default_timeout_seconds, default_retry_attempts,
        heartbeat_seconds (None: no heartbeat timeout, for activities that do not heartbeat),
        non_retryable_error_types (default: HTTPStatusError, ValidationError, ValueError),
        include_mission_request (activities that read payload["mission_request"], e.g. Dhruv's),
        activity (an agent that runs every step through one activity, e.g. LexGuard's execute_mcp_step: the step's own
        tool_name and workflow name then only say what it is).
    """
    # 🎯 No more payload unboxing needed! Convert step to dict cleanly if it's a Pydantic object
    step_dict = step.model_dump() if hasattr(step, "model_dump") else step

    workflow_name = step_dict.get("intervention_workflow_name")
    step_id = step_dict.get("step_id")


    if workflow_name and not activity:
        logger.info(f"Initiating Workflow Orchestration in Akshi: {workflow_name}")

        # Resolve inputs safely from our clean board copy
        inputs = resolve_inputs(step_dict, mission_board)

        action_input = step_dict.get("action_input") or step_dict.get("tool_args", {})
        macro_plan = action_input.get("macro_plan")
        timeout_secs = action_input.get("timeout_seconds", 300)
        task_queue = action_input.get("task_queue", "prod-dhruv-task-queue")

        # 2. Extract custom retry attempts (default to 3)
        max_attempts = action_input.get("retry_attempts", 3)

        try:
            macro_plan_obj = MacroPlan.model_validate(json.loads(macro_plan))
        except Exception as e:
            logger.error(f"⚠️ Error parsing Macro Plan: {str(e)}")
            raise e

        scout_sub_objective = "Scout Objective: Resolve Mission DNA for verified signals"

        child_request = MissionRequest(
            session_id=request.session_id,
            trace_id=request.trace_id,
            agent_name=request.agent_name,
            template_id=request.template_id,
            sub_objective=request.sub_objective,
            macro_plan=macro_plan_obj,
            # 🎯 INJECT DYNAMIC CONTEXT DIRECTIVES STRAIGHT TO THE SPARK FRAMEWORK PROPS:
            global_context_frame=getattr(request, "global_context_frame", "GENERIC_AUDIT"),
            dna_expectation_contract=getattr(request, "dna_expectation_contract", None),
            metadata={
                **request.metadata,
                "mission_board": inputs
            }
        )
        logger.info(f"⚙️ [Child Workflow] Dispatching '{step_id}' to: {workflow_name}")

        custom_retry_policy = RetryPolicy(
            initial_interval=timedelta(seconds=2),
            backoff_coefficient=2.0,
            maximum_interval=timedelta(seconds=60),
            maximum_attempts=max_attempts,
            non_retryable_error_types=[
                "HTTPStatusError",  # If you want to catch all, but be careful with 5xx
                "ValidationError",
                "ValueError"
            ]
        )

        # 🟢 FIX: Capture the actual result returned by the child workflow
        try:
            child_result = await workflow.execute_child_workflow(
                workflow_name,
                arg=child_request,
                id=f"{request.session_id}-{step_id}",
                retry_policy=custom_retry_policy,
                task_queue=task_queue
            )
        except ChildWorkflowError as e:
            end_if_cancelled(e)
            raise
        end_if_cancelled()

        # 🟢 NORMALIZE CHILD WORKFLOW OUTPUT FOR AKSHI BOARD LEDGER
        if isinstance(child_result, dict):
            # If the result contains step_reports (like cnn_intelligence_step),
            # flatten them so Akshi can anchor each inner step natively.
            if "step_reports" in child_result:
                flattened_data = {}
                for report in child_result.get("step_reports", []):
                    rep_step_id = report.get("step_id")
                    if rep_step_id:
                        flattened_data[rep_step_id] = report.get("data", {})

                # A child that says it FAILED (or only PARTly ran) is not an attained step. It used to be marked
                # attained whatever its status, so Akshi closed a run whose crawl had died as COMPLETED (29 Nov).
                # Patched: a parent replaying history from before this change keeps its old decision.
                child_status = str(child_result.get("status") or "").upper()
                if child_status in CHILD_FAILED_STATUSES and workflow.patched("child-status-v1"):
                    return {
                        "attained": False,
                        "step_id": step_id,
                        "status": child_status,
                        "error": child_result.get("error"),
                        "failed_steps": child_result.get("failed_steps") or [],
                        "data": {**flattened_data, "status": child_status,
                                 "reason": f"child workflow {child_status}: {child_result.get('error') or 'see its step reports'}"},
                    }

                return {
                    "attained": True,
                    "step_id": step_id,
                    "data": flattened_data
                }

            if "step_id" not in child_result:
                child_result["step_id"] = step_id
            return child_result

        return {
            "attained": True,
            "step_id": step_id,
            "data": child_result
        }

    else:
        target_activity = activity or step_dict.get("tool_name")
        action_name = step_dict.get("action_name")
        # 1. Extract custom timeout (default to 5 mins if not provided)
        tool_args = step_dict.get("tool_args") or step_dict.get("action_input") or {}
        timeout_secs = int(tool_args.get("timeout_seconds") or default_timeout_seconds)

        # 2. Extract custom retry attempts (agent default unless the step says)
        max_attempts = tool_args.get("retry_attempts", default_retry_attempts)
        remote_queue = tool_args.get("remote_task_queue")

        # 3. Build Temporal Retry Policy
        custom_retry_policy = RetryPolicy(
            initial_interval=timedelta(seconds=2),
            backoff_coefficient=2.0,
            maximum_interval=timedelta(seconds=60),
            maximum_attempts=max_attempts,
            non_retryable_error_types=list(non_retryable_error_types or DEFAULT_NON_RETRYABLE),
        )

        # 🟢 ENHANCED LOGGING: Display exact timeout and retry specs for long-running tracking
        logger.info(
            f"⚙️ [ACTIVITY] Dispatching '{step_id}' to: {target_activity} "
            f"(Timeout: {timeout_secs}s / {timeout_secs // 60}m, Max Retries: {max_attempts})"
            + (f" on {remote_queue}" if remote_queue else "")
        )


        # Re-pack the clean parameters right at the edge specifically for the Activity wire envelope
        activity_payload = {
            "step": step_dict,
            "mission_board": mission_board,
            "session_id": request.session_id
        }
        if include_mission_request:
            activity_payload["mission_request"] = request

        options: Dict[str, Any] = {
            "start_to_close_timeout": timedelta(seconds=timeout_secs),
            "retry_policy": custom_retry_policy,
        }
        if heartbeat_seconds:
            # Activity fails if the worker does not heartbeat at least this often
            options["heartbeat_timeout"] = timedelta(seconds=heartbeat_seconds)
        if remote_queue:
            options["task_queue"] = remote_queue
            options["schedule_to_start_timeout"] = timedelta(minutes=2)   # that agent's worker is down: fail

        async def run(more_args: Dict[str, Any]) -> Any:
            payload = activity_payload if not more_args else {
                **activity_payload, "step": {**step_dict, "tool_args": {**tool_args, **more_args}}}
            try:
                return await workflow.execute_activity(target_activity, arg=payload, **options)
            except ActivityError as e:
                end_if_cancelled(e)
                if not (tool_args.get("rerun_on_restart") is True and worker_stopped(e)
                        and workflow.patched("rerun-on-restart-v1")):
                    raise
                logger.warning(f"🔁 [RERUN] '{step_id}': {failure_reason(e)}; running it once more")
                return await workflow.execute_activity(target_activity, arg=payload, **options)

        # A step whose ability needs a person's approval waits for it here, then runs (agents/change_gate.py)
        from guardianhub.agents.workflows.change_request import with_approval
        return await with_approval(run, request.session_id)


def step_dispatcher(*, default_timeout_seconds: int = 300, default_retry_attempts: int = 3,
                    heartbeat_seconds: Optional[int] = 60, non_retryable_error_types: Optional[List[str]] = None,
                    include_mission_request: bool = False, activity: Optional[str] = None) -> Callable[..., Awaitable[Any]]:
    """
    dispatch_temporal_step with an agent's own defaults, for run_step_with_support / gather:
        dispatch_step = step_dispatcher(default_timeout_seconds=900, heartbeat_seconds=None)
        tasks.append(run_step_with_support(dispatch_step, step, isolated_board, request))
    """
    async def _dispatch(step: SovereignStep, mission_board: Dict[str, Any], request: MissionRequest) -> Any:
        return await dispatch_temporal_step(step, mission_board, request,
                                            default_timeout_seconds=default_timeout_seconds,
                                            default_retry_attempts=default_retry_attempts,
                                            heartbeat_seconds=heartbeat_seconds,
                                            non_retryable_error_types=non_retryable_error_types,
                                            include_mission_request=include_mission_request, activity=activity)
    return _dispatch


def resolve_inputs(step: Dict[str, Any], mission_board: Dict[str, Any]) -> Dict[str, Any]:
    """
    Dynamically pulls inputs from the mission board's anchored_data ledger.
    """
    resolved_inputs = {}
    dependencies = step.get("dependencies", [])

    # 🎯 Retrieve our active intelligence registry
    anchored_ledger = mission_board.get("anchored_data", {})

    for dep_id in dependencies:
        # Check the ledger first, then fall back to root for structural keys
        data = anchored_ledger.get(dep_id) or mission_board.get(dep_id)

        if data:
            resolved_inputs[dep_id] = data
        else:
            logger.warning(
                f"⚠️ [DEPENDENCY_MISSING] Step '{step.get('step_id')}' requires '{dep_id}' but it is missing from the board ledger."
            )

    return resolved_inputs

def _format_value(val: Any, max_len: int = 200) -> str:
    """Format a value for story logging - truncate if too long."""
    if val is None:
        return "∅ (none)"
    if isinstance(val, dict):
        keys = list(val.keys())[:5]
        more = len(val) - 5 if len(val) > 5 else 0
        return "{" + ", ".join(keys) + (f" ... +{more} more" if more else "") + "}"
    if isinstance(val, list):
        if len(val) == 0:
            return "[] (empty)"
        return f"[{len(val)} items]"
    text = str(val)
    if len(text) > max_len:
        return text[:max_len] + f"... [truncated {len(text) - max_len} chars]"
    return text


def _step_story_header(mission_id: str, step_id: str, step_name: str, tool: str) -> str:
    """Generate a story-style step header."""
    return f"""
╔══════════════════════════════════════════════════════════════════════════════╗
║  📍 STEP {step_id}: {step_name[:45]:<45} ║
╠══════════════════════════════════════════════════════════════════════════════╣
║  🔧 Tool: {tool:<66} ║
╚══════════════════════════════════════════════════════════════════════════════╝"""


def _step_story_output(result: Dict) -> str:
    """Format step outputs as story narrative."""
    attained = result.get("attained", False)
    data = result.get("data", {})
    status = "✅ SUCCESS" if attained else "SKIPPED/FAILED"

    lines = [f"┏─ 📤 STEP EXECUTION SUMMARY  [{status}]"]
    if isinstance(data, dict):
        # Extract metadata metrics from our index-polling consolidation engine
        lines.append(f"┃  ├─ Execution Status: {data.get('status', 'COMPLETED')}")
    else:
        lines.append(f"┃  └─ Output Payload:   {_format_value(data, 200)}")
    lines.append("┗─ END STEP REPORT")
    return "\n".join(lines)

def _resolve_fan_out(self, step: Any, board: Dict) -> List[Any]:
    """Detects if we need to fan out based on parent results."""
    if not step.dependencies:
        return []

    parent_id = list(step.dependencies)[0]
    parent_result = board.get(parent_id, {})

    if isinstance(parent_result, dict):
        return (parent_result.get('items') or
                parent_result.get('companies') or
                parent_result.get('entities') or [])
    return []

def _anchor_story(store_key: str, res: Dict) -> str:
    """Format the intelligence anchoring as story."""
    inner_data = res.get("data", {})
    sub_steps_count = len(inner_data.get("step_reports", [])) if isinstance(inner_data, dict) else 0
    return f"""
┏─ 🏛️  ANCHORING INTELLIGENCE TO BOARD
┃  ├─ Board Target Slot: {store_key}
┃  ├─ Objective Met:    {res.get("attained", False)}
┗─ ✅ ANCHOR COMPLETE ──────────────────────────────────────────────"""


async def get_live_agent_state(
    session_id: str,
    tenant_id: str,
    max_retries: int = 3,
    timeout_sec: float = 30.0,
) -> Dict[str, Any]:
    """
    Activity helper: rehydrate the live AgentState dict from Sutram.
    Kept here for existing imports; the network code lives in guardianhub.agents.state_client and is
    imported lazily so this workflow-safe module never pulls httpx into the Temporal sandbox.
    """
    from guardianhub.agents.state_client import fetch_live_agent_state

    return await fetch_live_agent_state(session_id, tenant_id, max_retries=max_retries, timeout_sec=timeout_sec)
