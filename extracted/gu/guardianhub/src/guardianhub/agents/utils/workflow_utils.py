import json
from datetime import timedelta
from typing import Any, Dict, List
from temporalio.common import RetryPolicy

from guardianhub.models.template.agent_plan import MissionRequest, MacroPlan, SovereignStep
from temporalio import workflow

# Keep infrastructure logs uniform across your cluster lanes
logger = workflow.logger


async def dispatch_agent_step(step: SovereignStep, mission_board: Dict[str, Any], request: MissionRequest) -> Any:
    """
    Unified Dispatch Engine: Receives isolated step definitions and data snapshots
    without payload parameter layering redundancies.
    """
    # 🎯 No more payload unboxing needed! Convert step to dict cleanly if it's a Pydantic object
    step_dict = step.model_dump() if hasattr(step, "model_dump") else step

    workflow_name = step_dict.get("intervention_workflow_name")
    step_id = step_dict.get("step_id")


    if workflow_name:
        logger.info(f"Initiating Workflow Orchestration in Akshi: {workflow_name}")

        # Resolve inputs safely from our clean board copy
        inputs = resolve_inputs(step_dict, mission_board)

        action_input = step_dict.get("action_input") or step_dict.get("tool_args", {})
        macro_plan = action_input.get("macro_plan")
        timeout_secs = action_input.get("timeout_seconds", 300)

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


        handle = await workflow.execute_child_workflow(
            workflow_name,
            arg=child_request,
            id=f"{request.session_id}-{step_id}",
            retry_policy=custom_retry_policy,
            task_queue="prod-scout-agent-task-queue"
        )

        return {"attained": True, "data": {"status": "IGNITED"}, "step_id": step_id}

    else:
        target_activity = step_dict.get("tool_name")
        action_name = step_dict.get("action_name")
        # 1. Extract custom timeout (default to 5 mins if not provided)
        tool_args = step_dict.get("action_input", {})
        timeout_secs = tool_args.get("timeout_seconds", 300)

        # 2. Extract custom retry attempts (default to 3)
        max_attempts = tool_args.get("retry_attempts", 3)

        # 3. Build Temporal Retry Policy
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

        logger.info(f"⚙️ [ACTIVITY] Dispatching '{step_id}' to: {target_activity}")

        # Re-pack the clean parameters right at the edge specifically for the Activity wire envelope
        activity_payload = {
            "step": step_dict,
            "mission_board": mission_board,
            "session_id": request.session_id
        }

        return await workflow.execute_activity(
            target_activity,
            arg=activity_payload,
            start_to_close_timeout=timedelta(seconds=timeout_secs),
            retry_policy=custom_retry_policy
        )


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
    status = "✅ SUCCESS" if attained else "❌ FAILED"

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
    """
    Decorator to annotate Python MCP tools with native Pāṇinian grammar metadata.
    """

    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            return await func(*args, **kwargs)

        # Attach Ashtadhyayi context as function attributes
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


from opentelemetry import trace
import json
from functools import wraps
def trace_with_langfuse_io(span_name: str):
    """Decorator to automatically bind input/output payloads to OTel spans for Langfuse."""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            tracer = trace.get_tracer(__name__)
            with tracer.start_as_current_span(span_name) as span:
                # Capture and serialize input parameters safely
                input_payload = {"args": args, "kwargs": kwargs}
                try:
                    span.set_attribute("langfuse.observation.input", json.dumps(input_payload, default=str))
                except Exception:
                    span.set_attribute("langfuse.observation.input", str(input_payload))

                # Execute core business logic
                result = await func(*args, **kwargs)

                # Capture and serialize output safely
                try:
                    span.set_attribute("langfuse.observation.output", json.dumps(result, default=str))
                except Exception:
                    span.set_attribute("langfuse.observation.output", str(result))

                return result

        return wrapper

    return decorator