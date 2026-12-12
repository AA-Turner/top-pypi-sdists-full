"""Raise host-neutral failures as the errors Temporal reads, where they leave an activity.

Each caller catches the ``ApplicationFailure`` in a plain ``except`` and raises what these
functions give it from that same frame: a context manager would add its ``__exit__`` frame to
every failure recorded in history.
"""

from collections.abc import Awaitable
from typing import cast

from mistralai.workflows.core import activity as _workflows_activity
from temporalio import activity
from temporalio.exceptions import ApplicationError

from ...errors import ApplicationFailure


def activity_failure(failure: ApplicationFailure) -> ApplicationError | None:
    """What an activity that caught ``failure`` raises in its place, from the frame that caught it.

    In an activity, the ``ApplicationError`` of its type, message and retry flag: Temporal would
    otherwise retry it, as it retries any other error. In an activity the Workflows SDK runs
    in-process, a non-retryable failure is carried in a non-retryable ``ApplicationError``, the one
    error its local retry stops on, and ``uncarried`` gives the caller the failure itself again.
    ``None`` anywhere else, or for a retryable failure: raise it as is.
    """

    if activity.in_activity():
        return application_error(failure)
    if failure.retryable or not _in_local_activity():
        return None
    return _chained_as(_CarriedFailureError(failure), failure)


def application_error(failure: ApplicationFailure) -> ApplicationError:
    """The ``ApplicationError`` of ``failure``'s type, message and retry flag, to raise from the
    frame that caught ``failure``: out of an activity, or out of an Update handler, which it fails.

    It takes ``failure``'s cause, or the error it was raised while handling, and its traceback, so
    the failure recorded in history keeps the same chain and frames.
    """

    mapped = ApplicationError(
        failure.message, type=failure.type, non_retryable=not failure.retryable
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


class _CarriedFailureError(ApplicationError):
    """A non-retryable ``ApplicationFailure`` on its way out of an activity called in-process."""

    def __init__(self, failure: ApplicationFailure) -> None:
        super().__init__(failure.message, type=failure.type, non_retryable=True)
        self.carried = failure


async def uncarried[R](awaitable: Awaitable[R]) -> R:
    """``awaitable``'s result, or the ``ApplicationFailure`` a carrier brought out of it.

    Awaited in an activity the Workflows SDK runs in-process, it lets the carrier on, so that
    activity's local retry stops on it too.
    """

    try:
        return await awaitable
    except _CarriedFailureError as carrier:
        if _in_local_activity():
            raise
        failure = carrier.carried
    raise failure


def _in_local_activity() -> bool:
    # The Workflows SDK marks an activity it runs in-process, under its local retry, here. Read by
    # name, so a Workflows release that renames it reads as "not in an activity" instead of
    # breaking this module's import.
    context_var = getattr(_workflows_activity, "_context_var_is_inside_activity", None)
    return context_var is not None and context_var.get()


def _with_carrier_notes(carrier: _CarriedFailureError, error: BaseException) -> BaseException:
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

    if not isinstance(error, _CarriedFailureError):
        return error
    public = _as_public(error.carried) if _in_local_activity() else error.carried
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
        # The failure's class first, so ``except`` clauses catch the error as the failure;
        # ``ApplicationError`` next, so the Workflows SDK's local retry stops on it.
        def reduce(error: ApplicationFailure) -> tuple[object, ...]:
            return (rebuild_public_error, (failure_type, error.__dict__, error.args))

        public_type = cast(
            "type[ApplicationFailure]",
            type(
                failure_type.__name__,
                (failure_type, ApplicationError),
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
    ApplicationError.__init__(
        cast(ApplicationError, public),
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
