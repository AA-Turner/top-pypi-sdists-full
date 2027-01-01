from typing import TYPE_CHECKING, Any, ContextManager, Dict, Optional

import structlog

from rasa.builder.models import BotFiles
from rasa.builder.telemetry.langfuse_integration.langfuse_compat import with_langfuse
from rasa.tracing.langfuse_telemetry import (
    langfuse_trace_attributes,
    mark_current_observation_failed,
    set_current_trace_attributes,
    update_current_span_metadata,
    update_current_trace_io,
)

if TYPE_CHECKING:
    from rasa.builder.copilot.models import UsageStatistics

structlogger = structlog.get_logger()


class PromptToBotLangfuseTelemetry:
    @staticmethod
    def trace_attributes(
        user_id: Optional[str] = None,
        job_id: Optional[str] = None,
    ) -> ContextManager[None]:
        """Group the prompt-to-bot trace by job (as the session) and user.

        Wrap the whole job in it, so the observations it opens carry them too.
        Best-effort: the wrapped job runs even if Langfuse fails.

        Args:
            user_id: Optional user ID for the trace.
            job_id: Optional job ID, used as the trace's session.

        Returns:
            Context manager that applies the attributes while it is entered.
        """
        return langfuse_trace_attributes(
            session_id=job_id,
            user_id=user_id,
            metadata={"job_id": job_id, "user_id": user_id},
        )

    @staticmethod
    def setup_prompt_to_bot_trace(
        prompt: str,
        user_id: Optional[str] = None,
        job_id: Optional[str] = None,
    ) -> None:
        """Record the prompt as the input of the trace and of the job's span.

        Best-effort: Langfuse failures are logged and never raised.

        Args:
            prompt: The user's prompt for bot generation.
            user_id: Optional user ID, recorded in the span metadata.
            job_id: Optional job ID, recorded in the span metadata.
        """
        update_current_trace_io(trace_input={"prompt": prompt})
        update_current_span_metadata(
            span_input={"prompt": prompt},
            metadata={"job_id": job_id, "user_id": user_id},
        )

    @staticmethod
    def update_prompt_to_bot_trace_output_success(
        bot_files: BotFiles,
        attempts: int,
        max_attempts: int,
    ) -> None:
        """Update the Langfuse trace with the final output.

        Best-effort: Langfuse failures are logged and never raised.

        Args:
            bot_files: Generated bot files if successful.
            attempts: Number of attempts made.
            max_attempts: Maximum number of attempts allowed.
        """
        output: Dict[str, Any] = {
            "success": True,
            "file_count": len(bot_files),
            "files": bot_files,
        }
        metadata: Dict[str, Any] = {
            "max_attempts": max_attempts,
            "attempts": attempts,
        }
        update_current_trace_io(trace_output=output)
        set_current_trace_attributes(metadata=metadata)
        update_current_span_metadata(span_output=output, metadata=metadata)

    @staticmethod
    def update_prompt_to_bot_trace_output_failure(
        error: Exception,
        attempts: int,
        max_attempts: int,
    ) -> None:
        """Record the failure on the trace and on the job's span, marked ERROR.

        The job's span is the trace's root, where Langfuse v4 reads a trace's
        output, and the job reports the failure instead of raising it, so the
        span would not fail on its own. Its status message is the exception's
        class: the exception's text can hold validation logs or LLM output.

        Best-effort: Langfuse failures are logged and never raised.

        Args:
            error: The exception that caused the failure.
            attempts: Number of attempts made.
            max_attempts: Maximum number of attempts allowed.
        """
        output: Dict[str, Any] = {
            "success": False,
            "error": str(error),
        }
        metadata: Dict[str, Any] = {
            "max_attempts": max_attempts,
            "attempts": attempts,
        }
        update_current_trace_io(trace_output=output)
        set_current_trace_attributes(metadata=metadata)
        update_current_span_metadata(span_output=output, metadata=metadata)
        mark_current_observation_failed(type(error).__name__)

    @staticmethod
    def update_current_span_with_usage_statistics(
        usage_statistics: "UsageStatistics",
    ) -> None:
        """Update the current Langfuse span with usage statistics.

        Args:
            usage_statistics: The usage statistics to add to the span.
        """
        with with_langfuse() as lf:
            if not lf:
                return
            langfuse_client = lf.get_client()
            # Update the span with usage statistics in Langfuse format
            langfuse_client.update_current_generation(
                usage_details={
                    "input_non_cached_usage": (
                        usage_statistics.non_cached_prompt_tokens or 0
                    ),
                    "input_cached_usage": usage_statistics.cached_prompt_tokens or 0,
                    "output_usage": usage_statistics.completion_tokens or 0,
                    "total": usage_statistics.total_tokens or 0,
                },
                cost_details={
                    "input_non_cached_cost": usage_statistics.non_cached_cost or 0,
                    "input_cached_cost": usage_statistics.cached_cost or 0,
                    "output_cost": usage_statistics.output_cost or 0,
                    "total": usage_statistics.total_cost or 0,
                },
                model=usage_statistics.model,
            )
