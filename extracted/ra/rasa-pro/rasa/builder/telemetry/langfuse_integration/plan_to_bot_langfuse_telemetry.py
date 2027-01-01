from typing import Any, ContextManager, Dict, Optional

import structlog

from rasa.builder.copilot.subagents.agent_build_plan import AgentBuildPlan
from rasa.builder.telemetry.langfuse_integration.langfuse_compat import with_langfuse
from rasa.tracing.langfuse_telemetry import (
    langfuse_trace_attributes,
    update_current_trace_io,
)

structlogger = structlog.get_logger()


class PlanToBotLangfuseTelemetry:
    """Langfuse updates for the plan-to-bot job.

    Every method is best-effort: a Langfuse failure is logged and swallowed, so
    tracing can never change how the job reports its status.
    """

    @staticmethod
    def trace_attributes(
        plan_id: str,
        revision: Optional[int],
        job_id: str,
        thread_id: Optional[str] = None,
        user_id: Optional[str] = None,
    ) -> ContextManager[None]:
        """Group the plan-build trace by plan (as the session) and user.

        Wrap the whole job in it, so the LLM calls the build makes carry them
        too. *plan_id* as the session puts the build in the same Langfuse
        session as the plan's drafting and refinements. Best-effort: the wrapped
        job runs even if Langfuse fails.

        Args:
            plan_id: Id of the plan being built.
            revision: The approved plan revision the build is pinned to.
            job_id: Id of the job the build reports its status to.
            thread_id: The copilot v2 thread the build summary is persisted to.
            user_id: The caller's user id, when known.

        Returns:
            Context manager that applies the attributes while it is entered.
        """
        return langfuse_trace_attributes(
            session_id=plan_id,
            user_id=user_id,
            metadata={
                "plan_id": plan_id,
                "revision": revision,
                "job_id": job_id,
                "thread_id": thread_id,
            },
        )

    @staticmethod
    def setup_plan_to_bot_trace(
        plan_id: str,
        revision: int,
        prompt: Optional[str],
        plan: AgentBuildPlan,
        job_id: str,
        thread_id: Optional[str] = None,
    ) -> None:
        """Set the input of the Langfuse trace and job span for a plan build.

        The job is observed with input capture off, since its arguments are the
        Sanic app and the project generator; this records what the build was
        actually asked to do instead, with the build's ids as the job span's
        metadata.

        Args:
            plan_id: Id of the plan being built.
            revision: The approved plan revision the build is pinned to.
            prompt: The user's original prompt the plan was drafted from.
            plan: The approved plan the builder agent implements.
            job_id: Id of the job the build reports its status to.
            thread_id: The copilot v2 thread the build summary is persisted to.
        """
        with with_langfuse() as lf:
            if not lf:
                return
            try:
                trace_input: Dict[str, Any] = {
                    "prompt": prompt,
                    "plan": plan.model_dump(mode="json"),
                }
                metadata: Dict[str, Any] = {
                    "plan_id": plan_id,
                    "revision": revision,
                    "job_id": job_id,
                    "thread_id": thread_id,
                }
                update_current_trace_io(trace_input=trace_input)
                lf.get_client().update_current_span(
                    input=trace_input, metadata=metadata
                )
            except Exception as exc:
                PlanToBotLangfuseTelemetry._log_failure("setup", exc)

    @staticmethod
    def update_plan_to_bot_trace_output_success(summary: str) -> None:
        """Set the output of the Langfuse trace and job span for a passed build.

        Args:
            summary: The plain-text build summary shown in the copilot chat.
        """
        with with_langfuse() as lf:
            if not lf:
                return
            try:
                output: Dict[str, Any] = {"success": True, "summary": summary}
                update_current_trace_io(trace_output=output)
                lf.get_client().update_current_span(output=output)
            except Exception as exc:
                PlanToBotLangfuseTelemetry._log_failure("output_success", exc)

    @staticmethod
    def update_plan_to_bot_trace_output_failure(status: str, error: str) -> None:
        """Set the output of the Langfuse trace and job span for a failed build.

        The job span is marked ``ERROR`` so failed builds can be filtered for.

        Args:
            status: The job status the failure was reported with.
            error: The error message pushed to the frontend.
        """
        with with_langfuse() as lf:
            if not lf:
                return
            try:
                output: Dict[str, Any] = {
                    "success": False,
                    "status": status,
                    "error": error,
                }
                update_current_trace_io(trace_output=output)
                lf.get_client().update_current_span(
                    output=output, level="ERROR", status_message=status
                )
            except Exception as exc:
                PlanToBotLangfuseTelemetry._log_failure("output_failure", exc)

    @staticmethod
    def _log_failure(step: str, exc: Exception) -> None:
        """Log a swallowed telemetry failure without the build's content."""
        structlogger.warning(
            f"plan_to_bot_langfuse_telemetry.{step}.failed",
            error_type=type(exc).__name__,
        )
