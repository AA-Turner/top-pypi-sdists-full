"""Raise host-neutral failures as the errors an activity's host reads, where they leave an activity.

Each caller catches the ``ApplicationFailure`` in a plain ``except`` and raises what these
functions give it from that same frame: a context manager would add its ``__exit__`` frame to
every failure recorded in history.

Temporal and the Workflows SDK are read from ``sys.modules``, only when they are already loaded,
never imported: this module is on the in-process path, which a core-only install runs without
them. The carrier and the hybrid public class are built only where Temporal is loaded — an
activity, or an activity the Workflows SDK runs in-process.
"""

from __future__ import annotations

import sys
import threading
from collections.abc import Awaitable
from contextvars import ContextVar
from typing import TYPE_CHECKING, cast

from .errors import ApplicationFailure
from .sandbox_loss import sandbox_loss_details

if TYPE_CHECKING:
    from temporalio.exceptions import ApplicationError

    class _CarriedFailureError(ApplicationError):
        """The carrier, as type checking sees it: built at runtime by ``_carrier_class``."""

        def __init__(self, failure: ApplicationFailure) -> None: ...

        carried: ApplicationFailure


def _in_temporal_activity() -> bool:
    # An activity runs only once temporalio is loaded, so an unloaded module reads as "not in
    # one"; another thread may still be importing the module, so the attribute may not be there yet.
    activity = sys.modules.get("temporalio.activity")
    in_activity = getattr(activity, "in_activity", None)
    return in_activity is not None and in_activity()


def _application_error_type() -> type[ApplicationError]:
    """Temporal's ``ApplicationError`` class, read from the loaded ``temporalio.exceptions``.

    A Temporal error is built only where its module is loaded — in an activity, or in an
    in-process Workflows activity. This module never imports temporalio, so a core-only install
    runs it with the module absent: building a Temporal error there is a precondition error.
    Another thread may still be importing the module, in which case the class is not there yet.
    """

    exceptions = sys.modules.get("temporalio.exceptions")
    application_error_type = getattr(exceptions, "ApplicationError", None)
    if application_error_type is None:
        raise RuntimeError(
            "temporalio.exceptions must be loaded before building a Temporal ApplicationError"
        )
    return cast("type[ApplicationError]", application_error_type)


def activity_failure(failure: ApplicationFailure) -> ApplicationError | None:
    """What an activity that caught ``failure`` raises in its place, from the frame that caught it.

    In an activity, the ``ApplicationError`` of its type, message and retry flag: Temporal would
    otherwise retry it, as it retries any other error. In an activity the Workflows SDK runs
    in-process, a non-retryable failure is carried in a non-retryable ``ApplicationError``, the one
    error its local retry stops on, and ``uncarried`` gives the caller the failure itself again.
    ``None`` anywhere else, or for a retryable failure: raise it as is.
    """

    if _in_temporal_activity():
        return application_error(failure)
    if failure.retryable or not _in_local_activity():
        return None
    return _chained_as(_carrier_class()(failure), failure)


def application_error(failure: ApplicationFailure) -> ApplicationError:
    """The ``ApplicationError`` of ``failure``'s type, message and retry flag, to raise from the
    frame that caught ``failure``: out of an activity, or out of an Update handler, which it fails.

    It takes ``failure``'s cause, or the error it was raised while handling, and its traceback, so
    the failure recorded in history keeps the same chain and frames. A Sandbox loss that cannot
    start commands keeps that in the error's details, so the Workflow deletes that Sandbox.
    """

    mapped = _application_error_type()(
        failure.message,
        *sandbox_loss_details(failure),
        type=failure.type,
        non_retryable=not failure.retryable,
    )
    return _chained_as(mapped, failure)


def _chained_as[E: BaseException](mapped: E, failure: BaseException) -> E:
    """``mapped`` with ``failure``'s cause and its traceback below the frame that caught it."""

    mapped = _caused_as(mapped, failure)
    traceback = failure.__traceback__
    # The catching frame lists itself again when it raises ``mapped``, unless it raised ``failure``.
    if traceback is not None and traceback.tb_next is not None:
        traceback = traceback.tb_next
    return mapped.with_traceback(traceback)


def _caused_as[E: BaseException](mapped: E, failure: BaseException) -> E:
    """``mapped`` with ``failure``'s cause, or the error it was raised while handling."""

    # As Python chains it: the explicit cause, else the error it was raised while handling.
    cause = failure.__cause__
    if cause is None and not failure.__suppress_context__:
        cause = failure.__context__
    mapped.__cause__ = cause
    mapped.__suppress_context__ = True
    return mapped


_class_build_lock = threading.Lock()
_carrier_type: type[_CarriedFailureError] | None = None


def _carrier_class() -> type[_CarriedFailureError]:
    """The carrier class, built once and only while ``temporalio`` is in ``sys.modules``.

    A non-retryable ``ApplicationFailure`` on its way out of an activity called in-process: the
    one error the Workflows SDK's local retry stops on. Callers reach it only where Temporal is
    loaded — an activity, or an in-process Workflows activity — and the Workflows host re-exports
    it under its own name.
    """

    global _carrier_type
    if _carrier_type is None:
        with _class_build_lock:
            if _carrier_type is None:
                application_error_type = _application_error_type()

                class CarrierError(application_error_type):
                    def __init__(self, failure: ApplicationFailure) -> None:
                        super().__init__(failure.message, type=failure.type, non_retryable=True)
                        self.carried = failure

                CarrierError.__name__ = "_CarriedFailureError"
                CarrierError.__qualname__ = "_CarriedFailureError"
                _carrier_type = cast("type[_CarriedFailureError]", CarrierError)
    return _carrier_type


def _carried_failure(error: BaseException) -> ApplicationFailure | None:
    """The failure ``error`` carries out of an in-process activity, or None for any other error."""

    # Read the built class instead of building it to check the error: no carrier was ever built,
    # no error carries one — and the class is built only where Temporal is loaded, never just
    # to check an error another thread may still be importing Temporal for.
    carrier_type = _carrier_type
    if carrier_type is None or not isinstance(error, carrier_type):
        return None
    return error.carried


async def uncarried[R](awaitable: Awaitable[R]) -> R:
    """``awaitable``'s result, or the ``ApplicationFailure`` a carrier brought out of it.

    Awaited in an activity the Workflows SDK runs in-process, it lets the carrier on, so that
    activity's local retry stops on it too.
    """

    try:
        return await awaitable
    except BaseException as error:
        failure = _carried_failure(error)
        if failure is None or _in_local_activity():
            raise
    raise failure


def _in_local_activity() -> bool:
    # The Workflows SDK marks an activity it runs in-process, under its local retry, in this context
    # var, in its activity module. Read by name, so a Workflows release that renames it reads as
    # "not in an activity" instead of breaking this module's import.
    activity = sys.modules.get("mistralai.workflows.core.activity")
    marker_name = "_context_var_is_inside_activity"
    marker = cast("ContextVar[bool] | None", getattr(activity, marker_name, None))
    return marker is not None and marker.get()


def _with_carrier_notes(carrier: BaseException, error: BaseException) -> BaseException:
    """``error`` with the carrier's notes, so unwrapping the carrier loses none."""
    for note in getattr(carrier, "__notes__", ()):
        error.add_note(note)
    return error


def as_public_error(error: BaseException) -> BaseException:
    """``error`` itself, or the ``ApplicationFailure`` a carrier brought out, as a public error.

    In an in-process activity, the carried failure comes back as an error of its own class — an
    ``except`` clause catches it as the failure — that is also the ``ApplicationError`` of its
    type and retry flag, the one error the Workflows SDK's local retry stops on: a public boundary
    (a Session start) raises that there, so the failure is presented as itself and is not
    retried, as the carrier was not. Outside any in-process activity, the failure comes back as
    itself: no local retry is there to stop.
    """

    failure = _carried_failure(error)
    if failure is None:
        return error
    public = _as_public(failure) if _in_local_activity() else failure
    return _with_carrier_notes(error, public)


_public_types: dict[type[ApplicationFailure], type[ApplicationFailure]] = {}


def _public_type_of(failure_type: type[ApplicationFailure]) -> type[ApplicationFailure]:
    """The public error class ``as_public_error`` builds for a failure of ``failure_type``.

    It subclasses both the failure's class and ``ApplicationError``, so a user's ``except`` on
    either catches the error and the Workflows SDK's local retry stops on it. The failure's own
    module and name, so the traceback and error trackers name the failure class; ``__reduce__``
    pickles it as that class, rebuilt by ``rebuild_public_error``; ``_failure_type`` names the
    failure class for the SDK's error wrapper.
    """

    public_type = _public_types.get(failure_type)
    if public_type is None:
        with _class_build_lock:
            public_type = _public_types.get(failure_type)
            if public_type is None:
                # The failure's class first, so ``except`` clauses catch the error as the failure;
                # ``ApplicationError`` next, so the Workflows SDK's local retry stops on it.
                def reduce(error: ApplicationFailure) -> tuple[object, ...]:
                    return (rebuild_public_error, (failure_type, error.__dict__, error.args))

                public_type = cast(
                    "type[ApplicationFailure]",
                    type(
                        failure_type.__name__,
                        (failure_type, _application_error_type()),
                        {
                            "__reduce__": reduce,
                            "__module__": failure_type.__module__,
                            "__qualname__": failure_type.__qualname__,
                            "_failure_type": failure_type,
                        },
                    ),
                )
                _public_types[failure_type] = public_type
    return public_type


def _as_public(failure: ApplicationFailure) -> ApplicationFailure:
    """``failure`` as an instance of its public error class (see ``_public_type_of``)."""

    public_type = _public_type_of(type(failure))
    public = public_type.__new__(public_type)
    _application_error_type().__init__(
        cast("ApplicationError", public),
        failure.message,
        type=failure.type,
        non_retryable=not failure.retryable,
    )
    public.__dict__.update(failure.__dict__)
    # ``ApplicationError.__init__`` prepends the type to ``args``; the failure's own args are what
    # ``str()`` showed before.
    public.args = tuple(failure.args)
    # The whole traceback: the public error is raised later, from the boundary that unwraps the
    # carrier, so no frame of the failure's traceback lists itself again — the raising frame stays.
    return _caused_as(public, failure).with_traceback(failure.__traceback__)


def rebuild_public_error(
    failure_type: type[ApplicationFailure], state: dict[str, object], args: tuple[object, ...]
) -> ApplicationFailure:
    """Rebuild a pickled public error: ``_as_public`` of the failure it carried, rebuilt from
    ``state`` and ``args`` without calling its ``__init__``."""

    failure = failure_type.__new__(failure_type)
    failure.__dict__.update(state)
    BaseException.__init__(failure, *args)
    return _as_public(failure)


__all__ = [
    "activity_failure",
    "application_error",
    "as_public_error",
    "rebuild_public_error",
    "uncarried",
]
