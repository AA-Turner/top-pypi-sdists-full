"""Program execution limits and nested tool call id parsing."""

from dataclasses import dataclass, replace
from typing import Self


@dataclass(frozen=True, slots=True)
class ProgramExecutionPolicy:
    """Fix program time, replay, and sleep limits for one Runtime.

    ``elapsed_budget_ms`` bounds the wall-clock time one program runs, without
    the time spent waiting for approvals or hooks. ``max_sleep_ms`` bounds one
    sleep. ``max_effects`` and ``max_operations`` bound the tool calls and
    operations one program can make.
    """

    elapsed_budget_ms: int = 60_000
    max_sleep_ms: int = 30_000
    max_effects: int = 128
    max_operations: int = 1024

    def __post_init__(self) -> None:
        if (
            min(self.elapsed_budget_ms, self.max_sleep_ms, self.max_effects, self.max_operations)
            < 1
        ):
            raise ValueError("Program limits must be positive")
        if self.max_operations < self.max_effects:
            raise ValueError("Maximum program operations must be at least maximum effects")

    def with_timeout_seconds(self, seconds: float) -> Self:
        """Return these limits with a time budget of ``seconds``, at least one millisecond."""
        return replace(self, elapsed_budget_ms=max(1, round(seconds * 1000)))


DEFAULT_PROGRAM_EXECUTION_POLICY = ProgramExecutionPolicy()


@dataclass(frozen=True, slots=True)
class ProgrammaticToolCallId:
    """Components of a Core nested ``run_typescript`` tool call id.

    Matches Core's ``typescript_execution_id`` plus ``:tool:<operation>``:
    ``typescript:<message_count>:<parent_call_id>:<round>:tool:<operation>``.
    """

    message_count: int
    parent_call_id: str
    round: int
    operation: int


def parse_programmatic_tool_call_id(call_id: str) -> ProgrammaticToolCallId | None:
    """Parse a nested ``run_typescript`` tool call id, or return ``None`` for other ids."""
    execution, separator, operation = call_id.rpartition(":tool:")
    if not separator or not operation.isdecimal() or not execution.startswith("typescript:"):
        return None
    count, separator, parent_round = execution.removeprefix("typescript:").partition(":")
    parent, separator, round_id = parent_round.rpartition(":")
    if not (count.isdecimal() and separator and parent and round_id.isdecimal()):
        return None
    return ProgrammaticToolCallId(
        message_count=int(count),
        parent_call_id=parent,
        round=int(round_id),
        operation=int(operation),
    )
