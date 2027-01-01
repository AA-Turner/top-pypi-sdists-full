"""First-output latency and LLM call timing for one turn."""

from __future__ import annotations

from typing import List, Optional

from rasa.core.turn_latency import AgentResponseLatency


class TurnLatency:
    """Remember how long the turn took to produce its first agent message.

    The first message snapshot is taken once. When that message came from the
    LLM, the latest recorded LLM call is the one that produced it, so it is
    left out of the time spent before the first output.
    """

    def __init__(self) -> None:
        self._llm_call_latencies_ms: List[float] = []
        self._first_agent_response: Optional[AgentResponseLatency] = None
        self._llm_generation_before_first_output_ms: Optional[float] = None

    @property
    def first_agent_response(self) -> Optional[AgentResponseLatency]:
        """LLM timing of the turn's first agent message, ``None`` before it."""
        return self._first_agent_response

    @property
    def llm_generation_before_first_output_ms(self) -> Optional[float]:
        """Time spent in LLM calls that finished before the first agent message.

        Excludes the call that produced the first message when it came from
        the LLM, so its duration is not counted twice with its TTFT. ``None``
        when no such call ran or no agent message was sent yet.
        """
        return self._llm_generation_before_first_output_ms

    def record_llm_call(self, latency_ms: Optional[float]) -> None:
        """Remember the duration of an engine LLM call completed in this turn.

        Feeds :attr:`llm_generation_before_first_output_ms`; calls completed
        after the first agent message do not change it.

        Args:
            latency_ms: Provider call duration (``LLMResponse.latency_ms``).
        """
        if latency_ms is not None:
            self._llm_call_latencies_ms.append(latency_ms)

    def record_first_agent_response(
        self,
        llm_time_to_first_token_ms: Optional[float],
        llm_total_time_ms: Optional[float],
    ) -> None:
        """Snapshot the turn's first-output latency on its first agent message.

        Later messages leave the snapshot unchanged.
        """
        if self._first_agent_response is not None:
            return
        generated_by_llm = (
            llm_time_to_first_token_ms is not None or llm_total_time_ms is not None
        )
        self._first_agent_response = AgentResponseLatency(
            llm_time_to_first_token_ms=llm_time_to_first_token_ms,
            llm_total_generation_ms=llm_total_time_ms,
            generated_by_llm=generated_by_llm,
        )
        earlier_calls = (
            self._llm_call_latencies_ms[:-1]
            if generated_by_llm
            else self._llm_call_latencies_ms
        )
        self._llm_generation_before_first_output_ms = (
            sum(earlier_calls) if earlier_calls else None
        )
