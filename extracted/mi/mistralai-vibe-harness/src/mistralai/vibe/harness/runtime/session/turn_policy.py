"""Operator Turn policy: a model-call ceiling, a repeated-tool-failure ceiling, and
output-limit recovery.

Each is independent of the authored agent configuration.
"""

from dataclasses import dataclass

from ...core import protocol as core_protocol

MAX_OUTPUT_LIMIT_RETRIES = 2**32 - 1
"""Core counts output-limit retries in a u32."""

DEFAULT_OUTPUT_LIMIT_RETRIES = 6
"""Cut-off completions a Turn retries unless the operator sets otherwise, as in the Vibe CLI."""


@dataclass(frozen=True, slots=True)
class TurnExecutionPolicy:
    max_iterations: int | None = None
    max_identical_tool_failures: int | None = None
    """How many tool calls in a row, counting identical parallel calls one by one, may fail
    the same call the same way before Core stops the Turn with `repeated_tool_failure`. None
    sets no ceiling."""
    output_limit_retries: int = DEFAULT_OUTPUT_LIMIT_RETRIES
    """How many cut-off completions a Turn may discard and ask for again (ADR 0024).

    6 by default. 0 leaves output-limit recovery off, so a completion that stops at
    the output limit is accepted as it is. Each retry uses a Turn iteration, so the effective
    iteration limit also caps the retries. Every `length` finish is retried, including
    a context-window cut-off, because Core cannot tell the two apart.
    """

    def __post_init__(self) -> None:
        if self.max_iterations is not None and self.max_iterations < 1:
            raise ValueError("Maximum Turn iterations must be positive or None")
        if self.max_identical_tool_failures is not None and self.max_identical_tool_failures < 1:
            raise ValueError("Maximum identical tool failures must be positive or None")
        if not 0 <= self.output_limit_retries <= MAX_OUTPUT_LIMIT_RETRIES:
            raise ValueError(
                f"Output-limit retries must be between 0 and {MAX_OUTPUT_LIMIT_RETRIES}, "
                f"got {self.output_limit_retries}"
            )

    def resolve_turn_settings(
        self, authored: core_protocol.TurnSettings
    ) -> core_protocol.TurnSettings:
        """Resolve each ceiling to the smaller of the authored and operator values."""
        recovery: core_protocol.OutputLimitRecovery = (
            core_protocol.RetryOutputLimitRecovery(max_retries=self.output_limit_retries)
            if self.output_limit_retries
            else core_protocol.DisabledOutputLimitRecovery()
        )
        return core_protocol.TurnSettings(
            max_iterations=_smaller(authored.max_iterations, self.max_iterations),
            max_identical_tool_failures=_smaller(
                authored.max_identical_tool_failures, self.max_identical_tool_failures
            ),
            output_limit_recovery=recovery,
        )


def _smaller(authored: int | None, operator: int | None) -> int | None:
    limits = [value for value in (authored, operator) if value is not None]
    return min(limits) if limits else None


DEFAULT_TURN_EXECUTION_POLICY = TurnExecutionPolicy()
