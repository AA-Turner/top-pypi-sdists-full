"""Operator Turn policy: a model-call ceiling, a repeated-tool-failure ceiling,
an automatic-Turn budget, output-limit recovery, and the Session size from which
a Turn end is logged as large.

Each is independent of the authored agent configuration.
"""

from dataclasses import dataclass

from ...core import protocol as core_protocol

MAX_OUTPUT_LIMIT_RETRIES = 2**32 - 1
"""Core counts output-limit retries in a u32."""

DEFAULT_OUTPUT_LIMIT_RETRIES = 6
"""Cut-off completions a Turn retries unless the operator sets otherwise, as in the Vibe CLI."""

DEFAULT_LARGE_SESSION_LOG_BYTES = 5_000_000
"""The Session state size from which a Turn end logs ``harness.session.large``, unless the
operator sets otherwise."""


@dataclass(frozen=True, slots=True)
class TurnExecutionPolicy:
    max_iterations: int | None = None
    max_identical_tool_failures: int | None = None
    """How many tool calls in a row, counting identical parallel calls one by one, may fail
    the same call the same way before Core stops the Turn with `repeated_tool_failure`. None
    sets no ceiling."""
    max_automatic_turns: int | None = None
    """How many Turns an agent may start on its own (from a child's input or a background
    process's end) between two inputs of its controller (the user or its parent agent).
    None sets no budget."""
    output_limit_retries: int = DEFAULT_OUTPUT_LIMIT_RETRIES
    """How many cut-off completions a Turn may discard and ask for again (ADR 0024).

    6 by default. 0 leaves output-limit recovery off, so a completion that stops at
    the output limit is accepted as it is. Each retry uses a Turn iteration, so the effective
    iteration limit also caps the retries. Every `length` finish is retried, including
    a context-window cut-off, because Core cannot tell the two apart.
    """
    large_session_log_bytes: int = DEFAULT_LARGE_SESSION_LOG_BYTES
    """The Session state size (`SessionRuntime.held_state_bytes`), in characters of its
    committed checkpoint JSON, from which each Turn end logs `harness.session.large`: the
    UTF-8 size for ASCII text, up to 3 times less for CJK text. A diagnostic threshold: it
    limits nothing."""

    post_compaction_context_percent: int = 25
    """Percentage of remaining input room shared by all post-compaction hooks.
    Zero disables additions without disabling the hooks."""

    def __post_init__(self) -> None:
        if (
            type(self.post_compaction_context_percent) is not int
            or not 0 <= self.post_compaction_context_percent <= 100
        ):
            raise ValueError("Post-compaction context percent must be an integer between 0 and 100")
        if self.max_iterations is not None and self.max_iterations < 1:
            raise ValueError("Maximum Turn iterations must be positive or None")
        if self.max_identical_tool_failures is not None and self.max_identical_tool_failures < 1:
            raise ValueError("Maximum identical tool failures must be positive or None")
        if self.max_automatic_turns is not None and self.max_automatic_turns < 1:
            raise ValueError("Maximum automatic Turns must be positive or None")
        if not 0 <= self.output_limit_retries <= MAX_OUTPUT_LIMIT_RETRIES:
            raise ValueError(
                f"Output-limit retries must be between 0 and {MAX_OUTPUT_LIMIT_RETRIES}, "
                f"got {self.output_limit_retries}"
            )
        if self.large_session_log_bytes < 1:
            raise ValueError("The large Session log threshold must be positive")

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
            post_compaction_context_percent=self.post_compaction_context_percent,
        )


def _smaller(authored: int | None, operator: int | None) -> int | None:
    limits = [value for value in (authored, operator) if value is not None]
    return min(limits) if limits else None


DEFAULT_TURN_EXECUTION_POLICY = TurnExecutionPolicy()
