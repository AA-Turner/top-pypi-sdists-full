"""Log each Core warning, failed turn and refused command, so a run shows them without reading
its history.

A Core warning becomes a warning notice in the Session's history, and a failed turn only an
outcome there. Callers that only read a turn's output never see either, so the Runtime also logs
one line for each: a turn Core failed, and a turn whose driver raised before Core ended it. A
command the Runtime refuses or fails to answer is logged too, since its caller alone sees the
answer. A Turn that ends with a large Session state is logged with what makes it large, so the
Sessions to fix can be found.
"""

import contextlib
from collections.abc import Callable, Sequence

import pydantic_core

from ...core import protocol as core_protocol
from ..logging import failure_error_type, get_logger, replaying
from ..observability import HarnessCommandApi, HarnessHost

CORE_WARNING_EVENT = "harness.core_warning"
CORE_WARNING_LOG_FAILED_EVENT = "harness.core_warning_log_failed"
TURN_FAILED_EVENT = "harness.turn_failed"
COMMAND_REFUSED_EVENT = "harness.command_refused"
SESSION_LARGE_EVENT = "harness.session.large"

logger = get_logger(__name__)


def log_core_warnings(
    transitions: Sequence[core_protocol.SessionTransition],
    *,
    session_id: str,
) -> None:
    """Log every warning and failed turn in committed ``transitions``.

    The Harness logger drops the lines while a Workflow replays, so each one is logged once. A
    failed turn's line names its code, never its message, which can echo the prompt or tool
    arguments.
    """

    try:
        for transition in transitions:
            for observation in transition.observations:
                # Each line on its own: one that cannot be logged never hides a later failed turn.
                try:
                    _log_observation(observation, session_id=session_id)
                except Exception as error:  # noqa: BLE001
                    _log_failure(error, session_id=session_id)
    except Exception as error:  # noqa: BLE001 - a diagnostic line never changes the Session.
        _log_failure(error, session_id=session_id)


def _log_observation(observation: core_protocol.Observation, *, session_id: str) -> None:
    if isinstance(observation, core_protocol.WarningObservation):
        logger.warning(
            CORE_WARNING_EVENT,
            session_id=session_id,
            turn_id=observation.turn_id,
            code=observation.code,
            message=observation.message,
            details=observation.details,
        )
    elif isinstance(observation, core_protocol.TurnFailedObservation):
        logger.warning(
            TURN_FAILED_EVENT,
            session_id=session_id,
            turn_id=observation.turn_id,
            code=observation.error.code,
            retryable=observation.error.retryable,
            error_type=failure_error_type(observation.error),
        )


def log_unended_turn_failure(*, session_id: str, turn_id: str, error: BaseException) -> None:
    """Log a turn whose driver raised before Core ended it, naming the error's type only.

    Such a turn has no failure code. The error's message is left out: it can echo the prompt or
    tool arguments.
    """

    with contextlib.suppress(Exception):
        logger.warning(
            TURN_FAILED_EVENT,
            session_id=session_id,
            turn_id=turn_id,
            code=None,
            error_type=type(error).__name__,
        )


def log_command_refused(
    *,
    session_id: str,
    api: HarnessCommandApi,
    code: str | None,
    turn_id: str | None,
) -> None:
    """Log a command the Runtime refused or failed to answer, with its code if it has one."""

    with contextlib.suppress(Exception):
        logger.warning(
            COMMAND_REFUSED_EVENT,
            session_id=session_id,
            api=api,
            code=code,
            turn_id=turn_id,
        )


def log_large_session(
    *,
    session_id: str,
    state_bytes: int,
    threshold_bytes: int,
    harness_host: HarnessHost,
    message_count: Callable[[], int],
    largest_tool_output_bytes: Callable[[], int],
) -> None:
    """Log a Turn end whose Session state holds ``threshold_bytes`` or more, with its message
    count and the size of its largest tool output.

    ``message_count`` and ``largest_tool_output_bytes`` are read only for such a Session, and
    not while a Workflow replays, whose line the Harness logger would drop. One that raises
    logs ``None`` in its field: the line still names the Session and its size.
    """

    if state_bytes < threshold_bytes or replaying():
        return
    with contextlib.suppress(Exception):
        logger.warning(
            SESSION_LARGE_EVENT,
            session_id=session_id,
            state_bytes=state_bytes,
            message_count=_read(message_count),
            largest_tool_output_bytes=_read(largest_tool_output_bytes),
            harness_host=harness_host,
        )


class LargeSessionLog:
    """Log ``harness.session.large`` at each Turn end of one Session whose state holds
    ``threshold_bytes`` or more (see ``log_large_session``).

    The largest tool output costs an export of the whole conversation, which every Turn end
    of a large Session would otherwise pay, so it is measured again only after ``forget``,
    once the state shrank, or once it grew by the last measure or by a fifth of the
    threshold, whichever is more. A larger output adds at least its own size to the state,
    so one larger than the last measure is missed only while it is under that fifth.
    """

    def __init__(
        self,
        *,
        session_id: str,
        harness_host: HarnessHost,
        threshold_bytes: int,
        message_count: Callable[[], int],
        conversation_json: Callable[[], str],
    ) -> None:
        self._session_id = session_id
        self._harness_host: HarnessHost = harness_host
        self._threshold_bytes = threshold_bytes
        self._message_count = message_count
        self._conversation_json = conversation_json
        # The state size at which the largest tool output was last measured, and that size.
        self._measured: tuple[int, int] | None = None

    def forget(self) -> None:
        """Measure the largest tool output again at the next large Turn end: the
        conversation was rewritten (a compaction or a rewind), and it may be gone."""
        self._measured = None

    def turn_ended(self, state_bytes: int | None) -> None:
        """Log the Turn end if the state, None once the Runtime closed, is large."""
        if state_bytes is None:
            return
        if state_bytes < self._threshold_bytes:
            # Measured again once the Session is large again: what it held may be gone.
            self._measured = None
            return
        log_large_session(
            session_id=self._session_id,
            state_bytes=state_bytes,
            threshold_bytes=self._threshold_bytes,
            harness_host=self._harness_host,
            message_count=self._message_count,
            largest_tool_output_bytes=lambda: self._largest_tool_output_bytes(state_bytes),
        )

    def _largest_tool_output_bytes(self, state_bytes: int) -> int:
        if self._measured is not None:
            measured_state, largest = self._measured
            remeasure_growth = max(largest, self._threshold_bytes // 5)
            if measured_state <= state_bytes < measured_state + remeasure_growth:
                return largest
        largest = largest_tool_output_bytes(self._conversation_json())
        self._measured = (state_bytes, largest)
        return largest


def largest_tool_output_bytes(conversation_json: str) -> int:
    """The compact JSON length of the largest tool result content in the conversation Core
    exported as ``conversation_json``, in characters as ``state_bytes`` counts them, so the
    two compare; 0 without one.

    Read with pydantic-core's JSON parser and serializer, not the protocol models: on a
    Session of 150 MB made of 1 kB tool outputs, validating the conversation takes 1.2 s of
    the Workflow thread, against 0.3 s for this.
    """

    conversation = pydantic_core.from_json(conversation_json)
    return max(
        (
            len(pydantic_core.to_json(message["content"]).decode())
            for entry in conversation["messages"]
            if (message := entry["message"])["role"] == "tool"
        ),
        default=0,
    )


def _read(read: Callable[[], int]) -> int | None:
    try:
        return read()
    except Exception:  # noqa: BLE001 - a diagnostic field never fails its line.
        return None


def _log_failure(error: Exception, *, session_id: str) -> None:
    with contextlib.suppress(Exception):
        logger.warning(
            CORE_WARNING_LOG_FAILED_EVENT,
            session_id=session_id,
            error_type=type(error).__name__,
        )


__all__ = [
    "COMMAND_REFUSED_EVENT",
    "CORE_WARNING_EVENT",
    "CORE_WARNING_LOG_FAILED_EVENT",
    "SESSION_LARGE_EVENT",
    "TURN_FAILED_EVENT",
    "LargeSessionLog",
    "log_command_refused",
    "log_core_warnings",
    "largest_tool_output_bytes",
    "log_large_session",
    "log_unended_turn_failure",
]
