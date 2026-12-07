"""Where an admission pass resumes over messages held behind a `pre_agent_turn` Hook."""

from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace

from .active_turn import ActiveTurnCommandAdmission
from .commands import SessionCommand
from .intake import PendingSessionCommand
from .state import RuntimeSessionState


@dataclass(frozen=True, slots=True)
class _Mark:
    state: RuntimeSessionState
    held: int
    admission: ActiveTurnCommandAdmission
    starting: SessionCommand | None


class HeldBacklog:
    """The first pending commands the last admission pass held, answering and refusing none.

    They stay held while the committed state is the one that pass left, or one that only
    buffered commands after it, the intake is open, and Core still answers the same
    admission: a later pass then checks only the commands buffered since. Anything else
    forgets them, and the pass walks the whole intake.
    """

    def __init__(self) -> None:
        self._mark: _Mark | None = None

    def buffered(self, before: RuntimeSessionState, after: RuntimeSessionState) -> None:
        """Follow a commit that only buffered a command."""
        if self._mark is not None and self._mark.state is before:
            self._mark = replace(self._mark, state=after)

    def first_starting_command(
        self,
        entries: Sequence[PendingSessionCommand],
        state: RuntimeSessionState,
        *,
        intake_closed: bool,
        may_start_turn: Callable[[SessionCommand], bool],
    ) -> SessionCommand | None:
        return self._first_starting_command(
            entries, self._current(state, intake_closed=intake_closed), may_start_turn
        )

    def resume_at(
        self,
        state: RuntimeSessionState,
        admission: ActiveTurnCommandAdmission,
        *,
        intake_closed: bool,
    ) -> int:
        """How many pending commands a pass with this admission may skip."""
        mark = self._current(state, intake_closed=intake_closed)
        return mark.held if mark is not None and mark.admission == admission else 0

    def holds(self, state: RuntimeSessionState, *, intake_closed: bool) -> bool:
        return self._current(state, intake_closed=intake_closed) is not None

    def hold(
        self,
        state: RuntimeSessionState,
        entries: Sequence[PendingSessionCommand],
        admission: ActiveTurnCommandAdmission,
        *,
        resumed: bool,
        may_start_turn: Callable[[SessionCommand], bool],
    ) -> None:
        """Remember a pass that held every pending command; `resumed` if it skipped held ones."""
        starting = self._first_starting_command(
            entries, self._mark if resumed else None, may_start_turn
        )
        self._mark = _Mark(state=state, held=len(entries), admission=admission, starting=starting)

    def forget(self) -> None:
        self._mark = None

    def _current(self, state: RuntimeSessionState, *, intake_closed: bool) -> _Mark | None:
        mark = self._mark
        if mark is None or mark.state is not state or intake_closed:
            return None
        return mark

    @staticmethod
    def _first_starting_command(
        entries: Sequence[PendingSessionCommand],
        mark: _Mark | None,
        may_start_turn: Callable[[SessionCommand], bool],
    ) -> SessionCommand | None:
        if mark is not None and mark.starting is not None:
            return mark.starting
        return next(
            (
                entry.command
                for entry in entries[mark.held if mark is not None else 0 :]
                if may_start_turn(entry.command)
            ),
            None,
        )
