"""Unit tests for the stress-lane reliability primitives.

Pure logic — no staging stack, no real providers — so unlike the stress
tests themselves (which carry a ``PLATFORM_*`` ``skipif`` and only run on the
merge-queue gate) these run in the fast SDK lane (``pytest tests/ -k "not
e2e"``). They pin the classification ``tolerate_external_outage`` makes:
which failures are "outside our control" (skip) versus a real cmpnd
regression (hard fail). The 504 case is the one CMP-431's staging flake
exposed — a gateway timeout on a slow-but-working ReAct execute.
"""

from __future__ import annotations

import httpx
import pytest

from cmpnd.deployment_runs import RunSubmissionUncertain, RunWaitTimeout
from tests.real_models._reliability import is_external_outage, tolerate_external_outage


def _status_error(status_code: int) -> httpx.HTTPStatusError:
    """A realistic httpx.HTTPStatusError as raise_for_status() would build it."""
    request = httpx.Request("POST", "https://staging.example/api/v1/deployments/d_x/runs")
    response = httpx.Response(status_code, request=request)
    return httpx.HTTPStatusError(f"{status_code}", request=request, response=response)


def test_504_gateway_timeout_is_tolerated() -> None:
    # The gateway gave up waiting on a slow-but-working upstream ReAct loop —
    # upstream latency, not a cmpnd regression, so skip rather than fail.
    with pytest.raises(pytest.skip.Exception):
        with tolerate_external_outage("staging execute"):
            raise _status_error(504)


@pytest.mark.parametrize("status_code", [500, 502, 503, 400, 404])
def test_other_status_errors_stay_hard_failures(status_code: int) -> None:
    # Only 504 is tolerated; any other 4xx/5xx is a real executor error and
    # must still red the gate (it propagates instead of skipping).
    with pytest.raises(httpx.HTTPStatusError):
        with tolerate_external_outage("staging execute"):
            raise _status_error(status_code)


@pytest.mark.parametrize(
    "exc",
    [
        httpx.ReadTimeout("client read timeout"),
        httpx.ConnectError("no route to host"),
        httpx.RemoteProtocolError("server disconnected"),
    ],
)
def test_client_side_outages_are_tolerated(exc: httpx.HTTPError) -> None:
    with pytest.raises(pytest.skip.Exception):
        with tolerate_external_outage("staging execute"):
            raise exc


def _uncertain(status_code: int | None, cause: BaseException | None = None) -> RunSubmissionUncertain:
    error = RunSubmissionUncertain("d_x", status_code=status_code)
    error.__cause__ = cause
    return error


@pytest.mark.parametrize(
    "exc",
    [
        RunWaitTimeout("dr_RUNIDENTITY1"),
        _uncertain(504),
        _uncertain(None, httpx.ReadTimeout("submission reply lost")),
    ],
)
def test_run_wait_and_submission_timeouts_are_tolerated(exc: BaseException) -> None:
    assert is_external_outage(exc)
    with pytest.raises(pytest.skip.Exception):
        with tolerate_external_outage("staging execute"):
            raise exc


@pytest.mark.parametrize("status_code", [500, 502, 503])
def test_uncertain_submission_after_another_server_error_stays_a_hard_failure(status_code: int) -> None:
    assert not is_external_outage(_uncertain(status_code))
    with pytest.raises(RunSubmissionUncertain):
        with tolerate_external_outage("staging execute"):
            raise _uncertain(status_code)
