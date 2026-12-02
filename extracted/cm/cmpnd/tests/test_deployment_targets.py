"""A client method that takes a deployment refuses a string that is not a ``d_`` id.

Serve never guesses what a string names: a deployment run's route takes a
deployment id, and a program name or tag reaches serve only through a
``cmpnd.ProgramAddress``. So the SDK refuses a program name passed as a
deployment id before it sends anything, and names the address that would run
it. A ``404`` for a well-formed id then means the deployment was not found.
"""

from __future__ import annotations

from collections.abc import Callable

import httpx
import pytest

import cmpnd
from cmpnd import configuration, execution

DEPLOYMENT_ID = "d_0123456789Ab"


@pytest.fixture(autouse=True)
def _no_global_configuration():
    configuration._config = None
    yield
    configuration._config = None


@pytest.fixture
def requests(monkeypatch: pytest.MonkeyPatch) -> list[httpx.Request]:
    """Every request any client sends, each answered 404."""
    seen: list[httpx.Request] = []

    def answer(req: httpx.Request) -> httpx.Response:
        seen.append(req)
        return httpx.Response(404, json={"error": "not found"}, request=req)

    original = httpx.Client
    monkeypatch.setattr(
        httpx,
        "Client",
        lambda *args, **kwargs: original(*args, transport=httpx.MockTransport(answer), **kwargs),
    )
    return seen


def _client() -> cmpnd.Client:
    return cmpnd.Client(api_key="ct_test_key", endpoint="https://example.test")


def _metric(gold, pred, trace=None, pred_name=None, pred_trace=None):
    return 1.0


_METHODS: dict[str, Callable[[cmpnd.Client, object], object]] = {
    "run_deployment": lambda client, target: client.run_deployment(target, question="hi"),
    "submit_deployment_run": lambda client, target: client.submit_deployment_run(target, {"question": "hi"}),
    "list_deployment_runs": lambda client, target: client.list_deployment_runs(target),
    "optimize_deployment": lambda client, target: client.optimize_deployment(
        target, trainset=[], valset=[], metric=_metric
    ),
}


@pytest.mark.parametrize("method", sorted(_METHODS))
@pytest.mark.parametrize("text", ["GrandComfortGus", "trend:canary", "trend@d_0123456789Ab", "", "D_upper"])
def test_a_string_that_is_not_a_deployment_id_is_refused_before_any_request(
    method: str, text: str, requests: list[httpx.Request]
) -> None:
    with pytest.raises(ValueError) as caught:
        _METHODS[method](_client(), text)
    message = str(caught.value)
    assert f"cmpnd.ProgramAddress.parse({text!r})" in message
    assert requests == []


@pytest.mark.parametrize("method", sorted(_METHODS))
def test_an_object_that_is_no_deployment_is_refused_before_any_request(
    method: str, requests: list[httpx.Request]
) -> None:
    with pytest.raises(TypeError, match="ProgramAddress"):
        _METHODS[method](_client(), 42)
    assert requests == []


def test_a_deployed_program_runs_by_its_id(requests: list[httpx.Request]) -> None:
    deployed = execution.DeployedProgram(DEPLOYMENT_ID, endpoint="https://example.test")
    with pytest.raises(httpx.HTTPStatusError):
        _client().run_deployment(deployed, question="hi")
    assert [req.url.path for req in requests] == [f"/api/v1/deployments/{DEPLOYMENT_ID}/runs"]


def test_a_404_for_a_well_formed_id_says_the_deployment_was_not_found(requests: list[httpx.Request]) -> None:
    with pytest.raises(httpx.HTTPStatusError) as caught:
        _client().run_deployment(DEPLOYMENT_ID, question="hi")
    message = str(caught.value)
    assert f"Deployment {DEPLOYMENT_ID} was not found" in message
    assert "does not support" not in message
    assert "No run was submitted" in message
    assert [req.url.path for req in requests] == [f"/api/v1/deployments/{DEPLOYMENT_ID}/runs"]


def test_listing_runs_of_every_deployment_takes_no_target(requests: list[httpx.Request]) -> None:
    with pytest.raises(httpx.HTTPStatusError):
        _client().list_deployment_runs()
    assert [req.url.path for req in requests] == ["/api/v1/deployments/runs"]
