# Copyright 2021-2026 Cardiff University
#
# This file is part of GWpy.
#
# GWpy is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# GWpy is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with GWpy.  If not, see <http://www.gnu.org/licenses/>.

"""Error handling for the GWpy test suite."""

from __future__ import annotations

from functools import wraps
from typing import TYPE_CHECKING

import pytest
import requests.exceptions
from igwn_segments import segment

from ..io.remote import NETWORK_ERROR

if TYPE_CHECKING:
    from collections.abc import Callable
    from typing import (
        ParamSpec,
        TypeVar,
    )

    from tenacity import RetryError

    P = ParamSpec("P")
    R = TypeVar("R")

# -- Network/HTTP --------------------

SERVER_ERROR = segment(500, 600)

#: HTTP status codes (other than `SERVER_ERROR`) that indicate a problem
#: no user or developer can fix, e.g. being rate-limited by a busy server
SKIPPABLE_HTTP_STATUS: frozenset[int] = frozenset({
    429,  # Too Many Requests
})

# tenacity is used (indirectly) by some clients (e.g. gwosc) to retry
# transient HTTP errors, but isn't a hard requirement for GWpy
TENACITY_RETRY_ERROR: tuple[type[RetryError], ...]
try:
    from tenacity import RetryError
except ModuleNotFoundError:  # pragma: no cover
    TENACITY_RETRY_ERROR = ()
else:
    TENACITY_RETRY_ERROR = (RetryError,)

# attempt to also catch errors from pytest_socket,
# this should enable the test suite to run on machines that
# don't allow network access, e.g. debian build machines
try:
    from pytest_socket import (
        SocketBlockedError,
        SocketConnectBlockedError,
    )
except ModuleNotFoundError:  # pragma: no cover
    # pytest-socket not installed
    pass
except ImportError as exc:  # pragma: no cover
    # pytest-socket installed but errors not found,
    # print a warning to tell the devs to update this module
    import warnings
    warnings.warn(
        f"failed to import exception types from pytest_socket: {exc}",
        stacklevel=2,
    )
else:
    NETWORK_ERROR = (
        *NETWORK_ERROR,
        SocketBlockedError,
        SocketConnectBlockedError,
    )


pytest_rerun_flaky_httperror = pytest.mark.flaky(
    reruns=2,
    reruns_delay=5,
    only_rerun=["HTTPError"],
)


# exception types raised by pytest when an exception doesn't match
# expectations, these are followed back to the original exception
_ASSERTION_ERRORS = (AssertionError, pytest.fail.Exception)


def _is_skippable_response(response: object) -> bool:
    """Return `True` if ``response`` has a status no developer can fix."""
    if not isinstance(response, requests.Response):
        return False
    # client (4xx) errors usually indicate a bug in the request,
    # so only server errors (and rate limiting) are out of our control
    return (
        response.status_code in SERVER_ERROR
        or response.status_code in SKIPPABLE_HTTP_STATUS
    )


def _is_skippable_network_error(exc: BaseException) -> bool:
    """Return `True` if ``exc`` is a network error that no developer can fix.

    Exception groups are searched recursively, so that a single network
    error anywhere in the tree is enough to skip.
    """
    if isinstance(exc, BaseExceptionGroup):
        return any(map(_is_skippable_network_error, exc.exceptions))
    if isinstance(exc, TENACITY_RETRY_ERROR):
        # tenacity gave up; the final attempt may have raised (e.g. a
        # connection error), or just returned a bad response, which
        # is never raised so isn't linked as the cause of the RetryError
        last = exc.last_attempt
        if (inner := last.exception()) is not None:
            return _is_skippable_network_error(inner)
        return _is_skippable_response(last.result())
    if isinstance(exc, requests.exceptions.HTTPError):
        return _is_skippable_response(exc.response)
    return isinstance(exc, NETWORK_ERROR)


def _find_network_error(exc: BaseException) -> BaseException | None:
    """Find a skippable network error that caused ``exc``.

    `pytest.raises` and `pytest.RaisesGroup` convert an unexpected
    exception into a `pytest.fail.Exception` (``Failed``), or an
    `AssertionError` if a ``check`` callable rejects it, with the original
    exception only available as the context. So, follow the chain back
    through those types to find what was really raised.
    The chain is not followed through other exception types, to avoid
    masking genuine bugs in code that handles a network error and then
    fails for some unrelated reason.
    """
    seen: set[int] = set()
    current: BaseException | None = exc
    while (
        isinstance(current, _ASSERTION_ERRORS)
        and id(current) not in seen
    ):
        seen.add(id(current))
        current = current.__cause__ or current.__context__
    if current is not None and _is_skippable_network_error(current):
        return current
    return None


def _skip_reason(error: BaseException) -> str:
    """Format a skip reason for ``error``."""
    # unwrap trivial groups to give a more useful skip reason
    while isinstance(error, BaseExceptionGroup) and len(error.exceptions) == 1:
        error = error.exceptions[0]
    if isinstance(error, TENACITY_RETRY_ERROR):
        # the default RetryError message just shows the Future's repr,
        # so describe what the final attempt actually did
        last = error.last_attempt
        attempts = f"after {last.attempt_number} attempts"
        if (inner := last.exception()) is not None:
            return f"{_skip_reason(inner)} ({attempts})"
        response = last.result()
        return (
            f"HTTP {response.status_code} ({response.reason}) "
            f"from {response.url} {attempts}"
        )
    return f"{type(error).__name__}: {error}"


def pytest_skip_network_error(
    func: Callable[P, R],
) -> Callable[P, R]:
    """Execute `func` but skip if it raises one of the network exceptions.

    This includes network errors wrapped in an exception group, and
    network errors that caused a `pytest.raises` (or similar) check to fail.
    """
    @wraps(func)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        try:
            return func(*args, **kwargs)
        except (Exception, pytest.fail.Exception) as exc:
            if (error := _find_network_error(exc)) is None:
                raise
            pytest.skip(_skip_reason(error))

    return wrapper


def pytest_skip_flaky_network(
    func: Callable,
) -> Callable:
    """Decorate test ``func`` with all necessary network decorators.

    A test decorated with this decorator will attempt behave as follows

    - if an `HTTPError` is encountered, retry a couple of times with
      a 5-second delay, then 'skip' if the response is a 5xx code,
      otherwise fail,
    - if any non-HTTP network-related error is encountered, skip
      the test.
    """
    for dec in (
        pytest_skip_network_error,
        pytest_rerun_flaky_httperror,
    ):
        func = dec(func)
    return func
