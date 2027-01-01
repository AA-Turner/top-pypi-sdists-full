"""Which failures of a step's own code its retry policy retries.

A step's ``retry_policy`` retries every exception its own code raises, except
:class:`NonRetryableError`: the code says that asking again cannot help, and the step fails at
once, whatever its policy allows. Only the raised exception's type decides. An ordinary
exception raised from a ``NonRetryableError`` (its ``__cause__`` or ``__context__``) stays
retryable, and where the SDK runs the author's code and wraps what it raises, it lets a
``NonRetryableError`` through as it was raised.

The SegmentStream engine reads it where it records the step's outcome. On Dagster the SDK maps
it, where it runs the author's code (the compute function and the warehouse IO manager's
``handle_output``, which reads a row ingestion's rows), to Dagster's own way of failing a step
without its retries (:func:`non_retryable_on_dagster`).
"""

from collections.abc import Iterator
from contextlib import contextmanager

import dagster as dg


class NonRetryableError(Exception):
    """A failure that retrying cannot mend: the step fails at once, without its retries.

    Raise it, or a subclass, from a step's own code; any other exception stays retryable under
    the step's ``retry_policy``. It takes a message as any exception does and adds no
    constructor of its own, so a subclass may also derive from the workspace's own exception
    classes, whatever their constructors take::

        class RateLimited(ProviderRefused, s.NonRetryableError):
            \"\"\"The provider blocked us; asking again now would extend the block.\"\"\"

        raise s.NonRetryableError("The provider rejected the token.") from error

    Its message and causes are recorded as any other failure's are.
    """


@contextmanager
def non_retryable_on_dagster() -> Iterator[None]:
    """Around author code Dagster runs: a :class:`NonRetryableError` raised in the block becomes
    a Dagster ``Failure`` that disallows retries, which fails the step at once whatever its
    retry policy says. It is raised from the author's error, so the step's event log keeps that
    error, its traceback and its causes; its description is the error's class and message.
    Every other exception passes unchanged."""
    try:
        yield
    except NonRetryableError as error:
        raise dg.Failure(
            description=f"{type(error).__name__}: {error}", allow_retries=False
        ) from error


__all__ = ["NonRetryableError", "non_retryable_on_dagster"]
