"""Portable pending command contracts, distinct from already-admitted Turns."""

from collections.abc import Awaitable, Callable, Mapping, Sequence
from dataclasses import dataclass

from ..model import RuntimeModel
from .commands import SessionCommand, SessionCommandResult


class PendingSessionCommand(RuntimeModel):
    command_id: str
    command: SessionCommand


def pending_command_bytes(entry: PendingSessionCommand) -> int:
    """Return the size that the pending command byte limit counts for one entry."""
    return len(entry.model_dump_json().encode())


@dataclass(slots=True)
class PendingCommandIndex:
    """What the intake reads for every command, derived once per pending entry.

    Built from a commit's pending list, then kept current from the commands each later
    commit adds or removes, so a change costs only the commands it touches. A command id
    names one command, so its size never changes.
    """

    sizes: dict[str, int]
    total_bytes: int
    # How many pending commands trace each Turn they start.
    traced_turns: dict[str, int]

    def add(
        self,
        entries: Sequence[PendingSessionCommand],
        traced_turn_id: Callable[[SessionCommand], str | None],
    ) -> None:
        for entry in entries:
            size = pending_command_bytes(entry)
            self.sizes[entry.command_id] = size
            self.total_bytes += size
            if (turn_id := traced_turn_id(entry.command)) is not None:
                self.traced_turns[turn_id] = self.traced_turns.get(turn_id, 0) + 1

    def remove(
        self,
        entries: Sequence[PendingSessionCommand],
        traced_turn_id: Callable[[SessionCommand], str | None],
    ) -> None:
        for entry in entries:
            self.total_bytes -= self.sizes.pop(entry.command_id)
            if (turn_id := traced_turn_id(entry.command)) is not None:
                self.traced_turns[turn_id] -= 1
                if not self.traced_turns[turn_id]:
                    del self.traced_turns[turn_id]


def index_pending_commands(
    commands: Sequence[PendingSessionCommand],
    *,
    measured: Mapping[str, int],
    traced_turn_id: Callable[[SessionCommand], str | None],
) -> PendingCommandIndex:
    """Index every pending command, reusing the sizes already measured."""
    sizes: dict[str, int] = {}
    traced_turns: dict[str, int] = {}
    for entry in commands:
        size = measured.get(entry.command_id)
        sizes[entry.command_id] = pending_command_bytes(entry) if size is None else size
        if (turn_id := traced_turn_id(entry.command)) is not None:
            traced_turns[turn_id] = traced_turns.get(turn_id, 0) + 1
    return PendingCommandIndex(
        sizes=sizes, total_bytes=sum(sizes.values()), traced_turns=traced_turns
    )


@dataclass(frozen=True, slots=True)
class SessionIntakeLimits:
    pending_commands: int = 1000
    pending_bytes: int = 1024 * 1024
    recent_results: int = 1000

    def __post_init__(self) -> None:
        if min(self.pending_commands, self.pending_bytes, self.recent_results) < 1:
            raise ValueError("Session intake limits must be positive")


class SessionCommandQueueFullError(RuntimeError):
    """Intake overload; no command was inserted or evicted.

    Retryable unless the command alone exceeds the pending byte limit.
    """

    retryable = True


class SessionCommandTooLargeError(SessionCommandQueueFullError):
    """The command alone exceeds the pending byte limit, so it can never be buffered."""

    retryable = False


DEFAULT_SESSION_INTAKE_LIMITS = SessionIntakeLimits()


# Receives each pending command with the Runtime's answer. The command is the Runtime's own
# pending entry: read it, never change it.
type SessionCommandObserver = Callable[
    [PendingSessionCommand, SessionCommandResult], Awaitable[None]
]
