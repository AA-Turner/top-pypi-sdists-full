"""Program execution limits: the Host sets them; an agent may set its own time budget."""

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
