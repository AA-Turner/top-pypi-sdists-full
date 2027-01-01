"""Provenance labels and metadata keys stamped on agent responses.

A leaf module: it imports nothing from the engine, so prompts, tools and
orchestration can read these keys without loading the turn context.
"""

from __future__ import annotations

from enum import Enum
from typing import Optional

# ``agent_message_type`` value tagging a filler agent utterance.
FILLER_MESSAGE_TYPE = "filler_message"
# Metadata key recording where a v2 agent response came from — a verbatim
# response template, free LLM text, or a filler. Read by the Inspector to
# label responses; namespaced to avoid colliding with the v1
# ``agent_message_type`` vocabulary.
RESPONSE_SOURCE_METADATA_KEY = "mantle_response_source"
# v1-compatible key carrying the response template name (``utter_*``).
UTTER_ACTION_METADATA_KEY = "utter_action"


class ResponseSource(str, Enum):
    """Origin of an agent response emitted during an engine turn."""

    VERBATIM = "verbatim"
    REPHRASED = "rephrased"
    LLM = "llm"
    FILLER = "filler"


def resolve_response_source(
    is_filler: bool,
    response_name: Optional[str],
    response_source: Optional[ResponseSource],
) -> ResponseSource:
    """Classify a response as filler, verbatim, rephrased, or LLM text."""
    if response_source is not None:
        return response_source
    if is_filler:
        return ResponseSource.FILLER
    if response_name is not None:
        return ResponseSource.VERBATIM
    return ResponseSource.LLM
