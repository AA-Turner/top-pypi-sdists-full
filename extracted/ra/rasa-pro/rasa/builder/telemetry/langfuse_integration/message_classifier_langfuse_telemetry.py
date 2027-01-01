from functools import wraps
from typing import TYPE_CHECKING, Any, Callable, Coroutine

from rasa.builder import config
from rasa.builder.telemetry.langfuse_integration.langfuse_compat import (
    is_langfuse_available,
)
from rasa.builder.telemetry.langfuse_integration.shared import (
    update_generation_span_with_usage_statistics,
)
from rasa.tracing.langfuse_telemetry import langfuse_generation

if TYPE_CHECKING:
    from rasa.builder.copilot.message_classifier.message_classifier import (
        MessageClassifier,
    )
    from rasa.builder.copilot.message_classifier.models import (
        ClassificationRequest,
        MessageClassifierResult,
    )


class MessageClassifierLangfuseTelemetry:
    """Telemetry for MessageClassifier LLM classification with Langfuse."""

    @staticmethod
    def trace_classification(
        func: Callable[..., Coroutine[Any, Any, "MessageClassifierResult"]],
    ) -> Callable[..., Coroutine[Any, Any, "MessageClassifierResult"]]:
        """Decorator for tracing MessageClassifier.classify() LLM calls.

        This decorator handles Langfuse tracing for the classification LLM call
        by creating a generation observation within the current trace. Tracing is
        best-effort: if the generation cannot be recorded, classification still
        runs and returns its result.

        Args:
            func: The async classify method to wrap.

        Returns:
            Wrapped function with Langfuse telemetry.
        """
        if not is_langfuse_available():
            return func

        @wraps(func)
        async def wrapper(
            self: "MessageClassifier", request: "ClassificationRequest"
        ) -> "MessageClassifierResult":
            # The final turn is the user message being classified.
            user_message_text = request.turns[-1].content if request.turns else ""

            with langfuse_generation(
                name=f"{self.__class__.__name__}.{func.__name__}",
                generation_input={"user_message": user_message_text},
            ) as generation:
                # Call the original classification function
                result = await func(self, request)

                # Import here to avoid circular dependency
                from rasa.builder.copilot.message_classifier.message_classifier import (
                    MessageClassifier,
                )

                # Update the span with classification result and model parameters
                generation.update(
                    model_parameters={
                        "model": config.ORCHESTRATOR_MODEL,
                        "reasoning_effort": (
                            MessageClassifier.CLASSIFICATION_REASONING_EFFORT
                        ),
                        "max_completion_tokens": (
                            MessageClassifier.CLASSIFICATION_MAX_COMPLETION_TOKENS
                        ),
                    },
                    output={
                        "raw_response": result.raw_response,
                        "category": result.category.value,
                        "requires_full_copilot": result.requires_full_copilot,
                    },
                )

                # Update the span's usage statistics
                if result.classification_usage:
                    update_generation_span_with_usage_statistics(
                        generation, result.classification_usage
                    )

                return result

        return wrapper
