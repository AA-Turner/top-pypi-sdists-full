"""Compile one completion route into the model facts the Core reads.

The profile package owns every rule; this module only feeds it a parsed completion
config and turns its facts into the Core protocol shape.
"""

from typing import cast

from ...core import protocol as core_protocol
from ..logging import get_logger
from .config import CompletionConfig, MistralCompletionConfig, is_public_mistral_api
from .profile import (
    CatalogueEntry,
    CompiledProfile,
    CompletionWarning,
    ExplicitFacts,
    ModelFacts,
    compile_profile,
)

logger = get_logger(__name__)


def compile_completion_profile(
    config: CompletionConfig,
    *,
    compaction_threshold: int | None,
    catalogue: CatalogueEntry | None = None,
) -> CompiledProfile:
    """Compile the profile of `config`'s route, or raise `ProfileError`.

    `catalogue` is what the provider's catalogue said about the model, if anything.
    """
    return compile_profile(
        config.model,
        type(config).adapter_capabilities,
        ExplicitFacts(
            context_window=config.context_window,
            max_output_tokens=config.max_output_tokens,
            input_modalities=(
                tuple(config.input_modalities) if config.input_modalities is not None else None
            ),
            compaction_threshold=compaction_threshold,
            reasoning=config.configured_reasoning(),
            max_tokens=config.pinned_max_tokens(),
            max_images=config.max_images,
            sampling=isinstance(config, MistralCompletionConfig)
            and (config.temperature is not None or config.top_p is not None),
        ),
        catalogue,
        mistral_public_api=(
            isinstance(config, MistralCompletionConfig) and is_public_mistral_api(config.base_url)
        ),
    )


def core_model_facts(facts: ModelFacts) -> core_protocol.ModelFacts:
    """The Core protocol form of compiled model facts."""
    return core_protocol.ModelFacts(
        context_window=facts.context_window,
        compaction_threshold=facts.compaction_threshold,
        compaction_threshold_max=facts.compaction_threshold_max,
        # Each InputModality value is the Core literal of the same name.
        input_modalities=cast("list[core_protocol.InputModality]", list(facts.input_modalities)),
        image_cost=core_protocol.FixedImageCostRule(tokens=facts.image_cost.tokens),
        max_images=facts.max_images,
    )


def log_completion_warning(warning: CompletionWarning) -> None:
    """Log one profile warning; a host's `RuntimeWarningSink` calls this once per warning."""
    logger.warning(
        "Completion profile warning",
        code=str(warning.code),
        subject=warning.subject,
        message=warning.message,
    )


__all__ = ["compile_completion_profile", "core_model_facts", "log_completion_warning"]
