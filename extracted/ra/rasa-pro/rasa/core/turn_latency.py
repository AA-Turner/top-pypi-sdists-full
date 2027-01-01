"""Build per-turn latency breakdowns.

The engine records the breakdown on the ``rasa.turn`` span as
``rasa.turn.latency.*`` attributes, which the Inspector reads. Missing values
are omitted when the model is serialized.
"""

from typing import Optional

from pydantic import BaseModel, ConfigDict


class AgentResponseLatency(BaseModel):
    """LLM timing for the first agent message of a turn."""

    model_config = ConfigDict(frozen=True)

    llm_time_to_first_token_ms: Optional[float] = None
    llm_total_generation_ms: Optional[float] = None
    generated_by_llm: bool


class VoiceResponseLatency(BaseModel):
    """TTS timing for the message that produced a turn's first audio."""

    model_config = ConfigDict(frozen=True)

    tts_time_to_first_byte_ms: float


class LatencyBreakdown(BaseModel):
    """Consolidated per-turn latency shown in the Inspector.

    Serialize with ``model_dump(exclude_none=True)`` to omit unset fields.
    """

    model_config = ConfigDict(frozen=True)

    user_perceived_latency_ms: Optional[float] = None
    llm_generation_before_first_output_ms: Optional[float] = None
    first_agent_response: Optional[AgentResponseLatency] = None
    first_voice_response: Optional[VoiceResponseLatency] = None


def build_mantle_latency_breakdown(
    user_perceived_latency_ms: Optional[float],
    first_agent_response: Optional[AgentResponseLatency],
    llm_generation_before_first_output_ms: Optional[float],
    first_voice_response: Optional[VoiceResponseLatency],
) -> LatencyBreakdown:
    """Assemble the engine's first-response latency breakdown.

    The engine records its LLM timing on the turn context while the turn
    runs (see ``MessageTurnContext.first_agent_response``). The voice channel
    records the TTS timing of the turn's first audio on the turn's
    observability context.

    Args:
        user_perceived_latency_ms: ``None`` for turns without audio output.
        first_agent_response: LLM timing of the turn's first agent message.
        llm_generation_before_first_output_ms: Time spent in LLM calls that
            finished before the first agent message.
        first_voice_response: TTS timing of the message that produced the
            turn's first audio; ``None`` for turns without audio output.

    Returns:
        The breakdown; serialize with ``model_dump(exclude_none=True)``.
    """
    return LatencyBreakdown(
        user_perceived_latency_ms=user_perceived_latency_ms,
        llm_generation_before_first_output_ms=llm_generation_before_first_output_ms,
        first_agent_response=first_agent_response,
        first_voice_response=first_voice_response,
    )
