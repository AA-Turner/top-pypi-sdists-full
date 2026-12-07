"""Log each Core warning, failed turn and refused command, so a run shows them without reading
its history.

A Core warning becomes a warning notice in the Session's history, and a failed turn only an
outcome there. Callers that only read a turn's output never see either, so the Runtime also logs
one line for each: a turn Core failed, and a turn whose driver raised before Core ended it. A
command the Runtime refuses or fails to answer is logged too, since its caller alone sees the
answer.
"""

import contextlib
from collections.abc import Sequence

from ...core import protocol as core_protocol
from ..logging import failure_error_type, get_logger
from ..observability import HarnessCommandApi

CORE_WARNING_EVENT = "harness.core_warning"
CORE_WARNING_LOG_FAILED_EVENT = "harness.core_warning_log_failed"
TURN_FAILED_EVENT = "harness.turn_failed"
COMMAND_REFUSED_EVENT = "harness.command_refused"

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
    "TURN_FAILED_EVENT",
    "log_command_refused",
    "log_core_warnings",
    "log_unended_turn_failure",
]
