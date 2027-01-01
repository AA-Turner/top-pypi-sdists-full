"""Per-run model settings, one branch per model family."""

from __future__ import annotations

from typing import Any, cast

from pydantic_ai.settings import ModelSettings

from rasa.builder.copilot.pydantic_ai.types import ThinkingPref
from rasa.builder.copilot.registry.schema import (
    ModelEntry,
    ModelFamily,
    ReasoningType,
)

# Anthropic requires an explicit max_tokens; this ceiling also bounds thinking.
_ANTHROPIC_MAX_TOKENS = 16384

# Left unset, pydantic-ai asks GPT-6.x to reason over every earlier turn
# (`all_turns`); `auto` keeps OpenAI's own per-model default.
_OPENAI_REASONING_CONTEXT = "auto"


def build_model_settings(
    entry: ModelEntry, thinking: ThinkingPref
) -> ModelSettings | None:
    """Build the settings for one run of an entry.

    With thinking off, models that cannot stop reasoning get their
    `off_effort` instead of the user's effort.
    """
    if entry.family is ModelFamily.ANTHROPIC:
        return _anthropic_settings(entry, thinking)
    if entry.reasoning is ReasoningType.OPENAI_EFFORT:
        return _openai_settings(entry, thinking)
    return None


def _openai_settings(entry: ModelEntry, thinking: ThinkingPref) -> ModelSettings | None:
    # ModelSettings is a TypedDict; keys are dynamic, so cast rather than **.
    if thinking.enabled:
        return cast(
            ModelSettings,
            {
                "openai_reasoning_effort": thinking.effort.value,
                "openai_reasoning_summary": "detailed",
                "openai_reasoning_context": _OPENAI_REASONING_CONTEXT,
                "openai_send_reasoning_ids": True,
            },
        )
    if entry.off_effort is None:
        return None
    return cast(
        ModelSettings,
        {
            "openai_reasoning_effort": entry.off_effort,
            "openai_reasoning_context": _OPENAI_REASONING_CONTEXT,
        },
    )


def _anthropic_settings(entry: ModelEntry, thinking: ThinkingPref) -> ModelSettings:
    """Claude 5.x always thinks; thinking off lowers the effort and hides the text."""
    settings: dict[str, Any] = {"max_tokens": _ANTHROPIC_MAX_TOKENS}
    if entry.reasoning is not ReasoningType.ANTHROPIC_ADAPTIVE:
        return cast(ModelSettings, settings)

    effort: str | None
    if thinking.enabled:
        settings["anthropic_thinking"] = {"type": "adaptive", "display": "summarized"}
        effort = thinking.effort.value
    else:
        settings["anthropic_thinking"] = {"type": "adaptive"}
        effort = entry.off_effort
    settings["extra_body"] = {"output_config": {"effort": effort}}
    return cast(ModelSettings, settings)
