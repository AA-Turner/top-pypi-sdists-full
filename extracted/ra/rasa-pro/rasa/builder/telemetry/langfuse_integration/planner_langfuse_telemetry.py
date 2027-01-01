from typing import Any, ContextManager, Dict, Optional

import structlog

from rasa.builder.copilot.subagents.agent_build_plan import AgentBuildPlan
from rasa.builder.telemetry.langfuse_integration.langfuse_compat import with_langfuse
from rasa.tracing.langfuse_telemetry import (
    langfuse_trace_attributes,
    update_current_trace_io,
)

structlogger = structlog.get_logger()


class PlannerLangfuseTelemetry:
    """Langfuse updates for the agent-plan planner.

    Every method is best-effort: a Langfuse failure is logged and swallowed, so
    tracing can never fail drafting or refining a plan.
    """

    @staticmethod
    def trace_attributes(
        plan_id: str, user_id: Optional[str] = None
    ) -> ContextManager[None]:
        """Group the planner trace by plan (as the session) and user.

        Wrap the whole planner run in it, so the LLM calls it makes carry them
        too. Best-effort: the wrapped run goes ahead even if Langfuse fails.

        Args:
            plan_id: Id the plan is persisted under, used as the trace's session
                so the plan's drafting, refinements and build are one session.
            user_id: The caller's user id, when known.

        Returns:
            Context manager that applies the attributes while it is entered.
        """
        return langfuse_trace_attributes(session_id=plan_id, user_id=user_id)

    @staticmethod
    def update_create_plan_input(prompt: str) -> None:
        """Set the input of the Langfuse trace and span for drafting a plan.

        Args:
            prompt: The user's description of the agent to plan.
        """
        PlannerLangfuseTelemetry._update_input({"prompt": prompt})

    @staticmethod
    def update_refine_plan_input(feedback: str, current_plan: AgentBuildPlan) -> None:
        """Set the input of the Langfuse trace and span for refining a plan.

        Args:
            feedback: The user's feedback on the plan.
            current_plan: The plan being refined, including direct user edits.
        """
        PlannerLangfuseTelemetry._update_input(
            {
                "feedback": feedback,
                "current_plan": current_plan.model_dump(mode="json"),
            }
        )

    @staticmethod
    def update_plan_output(plan: AgentBuildPlan) -> None:
        """Set the output of the Langfuse trace and span to the drafted plan.

        Args:
            plan: The plan the planner produced.
        """
        with with_langfuse() as lf:
            if not lf:
                return
            try:
                output = plan.model_dump(mode="json")
                update_current_trace_io(trace_output=output)
                lf.get_client().update_current_span(output=output)
            except Exception as exc:
                PlannerLangfuseTelemetry._log_failure("output", exc)

    @staticmethod
    def _update_input(trace_input: Dict[str, Any]) -> None:
        """Set *trace_input* on the current trace and span."""
        with with_langfuse() as lf:
            if not lf:
                return
            try:
                update_current_trace_io(trace_input=trace_input)
                lf.get_client().update_current_span(input=trace_input)
            except Exception as exc:
                PlannerLangfuseTelemetry._log_failure("input", exc)

    @staticmethod
    def _log_failure(step: str, exc: Exception) -> None:
        """Log a swallowed telemetry failure without the plan's content."""
        structlogger.warning(
            f"planner_langfuse_telemetry.{step}.failed",
            error_type=type(exc).__name__,
        )
