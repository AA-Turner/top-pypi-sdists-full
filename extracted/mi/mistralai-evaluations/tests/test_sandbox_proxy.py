"""Evals from an agent sandbox whose MISTRAL_API_KEY only works through MISTRAL_API_HTTP_PROXY.

``Mistral()`` sends through that proxy when it is set, and a local run where every generation failed
on refused credentials raises ``EvaluationRunAuthError`` instead of returning a run that measured nothing.
"""

import gc
from typing import Any

import httpx
import pytest
from mistralai.client import sdk as base_sdk

from mistralai.evaluations import EvaluationRunAuthError, Evaluator, Mistral, TaskContext

PROXY = "http://proxy.test:8080"


def _proxied(client: Any) -> bool:
    return bool(getattr(client, "_mounts", {}))


@pytest.fixture
def proxy_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MISTRAL_API_HTTP_PROXY", PROXY)


def test_client_is_direct_without_the_proxy_variable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("MISTRAL_API_HTTP_PROXY", raising=False)

    client = Mistral(api_key="k")

    assert not _proxied(client.sdk_configuration.client)
    assert not _proxied(client.sdk_configuration.async_client)


@pytest.mark.usefixtures("proxy_env")
def test_client_sends_through_the_proxy_variable() -> None:
    client = Mistral(api_key="k")

    assert isinstance(client.sdk_configuration.client, base_sdk.httpx.Client)
    assert isinstance(client.sdk_configuration.async_client, base_sdk.httpx.AsyncClient)
    assert _proxied(client.sdk_configuration.client)
    assert _proxied(client.sdk_configuration.async_client)


@pytest.mark.usefixtures("proxy_env")
def test_client_keeps_the_callers_own_http_clients() -> None:
    own = base_sdk.httpx.Client()
    own_async = base_sdk.httpx.AsyncClient()

    client = Mistral(api_key="k", client=own, async_client=own_async)

    assert client.sdk_configuration.client is own
    assert client.sdk_configuration.async_client is own_async


@pytest.mark.usefixtures("proxy_env")
def test_proxied_clients_close_when_the_client_is_collected() -> None:
    client = Mistral(api_key="k")
    sync_client: Any = client.sdk_configuration.client
    async_client: Any = client.sdk_configuration.async_client

    del client
    gc.collect()

    assert sync_client.is_closed
    assert async_client.is_closed


@pytest.mark.usefixtures("proxy_env")
async def test_proxied_clients_close_when_the_client_is_exited() -> None:
    with Mistral(api_key="k") as client:
        sync_client: Any = client.sdk_configuration.client
    async with Mistral(api_key="k") as client:
        async_client: Any = client.sdk_configuration.async_client

    assert sync_client.is_closed
    assert async_client.is_closed


@pytest.mark.usefixtures("proxy_env")
def test_callers_own_client_stays_open_when_the_client_is_collected() -> None:
    own = base_sdk.httpx.Client()
    client = Mistral(api_key="k", client=own)

    del client
    gc.collect()

    assert not own.is_closed


def test_client_ignores_a_blank_proxy_variable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MISTRAL_API_HTTP_PROXY", "  ")

    client = Mistral(api_key="k")

    assert not _proxied(client.sdk_configuration.client)


class _APIError(Exception):
    """Shaped like a Mistral SDK error: the HTTP status in ``status_code``."""

    def __init__(self, status_code: int) -> None:
        self.status_code = status_code
        super().__init__(f"API error occurred: Status {status_code}")


def _status_error(status_code: int) -> httpx.HTTPStatusError:
    request = httpx.Request("POST", "https://api.test.ai/v1/chat/completions")
    return httpx.HTTPStatusError("refused", request=request, response=httpx.Response(status_code, request=request))


class _TaskFailedError(Exception):
    pass


def _evaluators() -> list[Evaluator]:
    return [Evaluator(name="always_one", scorer=lambda ctx: 1)]


async def _run(task: Any, records: int = 3, num_generations: int = 1) -> Any:
    return await Mistral(api_key="k").evaluation.run(
        dataset=[{"i": i} for i in range(records)],
        task=task,
        evaluators=_evaluators(),
        num_generations=num_generations,
        local=True,
    )


@pytest.mark.parametrize("status_code", [401, 403])
async def test_local_run_raises_when_every_generation_is_refused(status_code: int) -> None:
    def task(ctx: TaskContext) -> str:
        raise _APIError(status_code)

    with pytest.raises(EvaluationRunAuthError, match="All 3 generations failed") as raised:
        await _run(task)

    assert "MISTRAL_API_HTTP_PROXY" in str(raised.value)
    assert len(raised.value.run.output_records) == 3
    assert raised.value.run.status == "completed"
    assert all(g.status == "error" for r in raised.value.run.output_records for g in r.generations)


async def test_local_run_raises_on_an_http_status_error() -> None:
    def task(ctx: TaskContext) -> str:
        raise _status_error(401)

    with pytest.raises(EvaluationRunAuthError):
        await _run(task)


async def test_local_run_raises_when_the_refusal_is_wrapped() -> None:
    def task(ctx: TaskContext) -> str:
        try:
            raise _APIError(401)
        except _APIError as e:
            msg = "agent turn failed"
            raise _TaskFailedError(msg) from e

    with pytest.raises(EvaluationRunAuthError):
        await _run(task)


async def test_local_run_raises_across_generations() -> None:
    def task(ctx: TaskContext) -> str:
        raise _APIError(401)

    with pytest.raises(EvaluationRunAuthError, match="All 6 generations failed"):
        await _run(task, records=3, num_generations=2)


async def test_local_run_returns_when_one_generation_succeeds() -> None:
    def task(ctx: TaskContext) -> str:
        if ctx.input_record["i"] == 0:
            return "ok"
        raise _APIError(401)

    run = await _run(task)

    assert [r.generations[0].status for r in run.output_records] == ["success", "error", "error"]


@pytest.mark.parametrize("error", [_APIError(500), _APIError(429), ValueError("bad output")])
async def test_local_run_returns_when_a_failure_is_not_a_refusal(error: Exception) -> None:
    def task(ctx: TaskContext) -> str:
        if ctx.input_record["i"] == 0:
            raise error
        raise _APIError(401)

    run = await _run(task)

    assert all(r.generations[0].status == "error" for r in run.output_records)
