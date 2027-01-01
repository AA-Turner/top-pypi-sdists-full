"""Offline contracts for the strict AMS run-metrics read."""

from __future__ import annotations

import httpx
import pytest

from healthcloud import HCSDK

METRICS = {
    "total_runs": 4,
    "successful_runs": 3,
    "failed_runs": 1,
    "success_rate": 75.0,
    "avg_execution_time_ms": 1250.5,
    "total_tokens": 900,
    "total_cost_usd": 0.0123,
    "avg_cost_per_run": 0.003075,
    "future_field": "ignored",
}
ZERO_METRICS = dict.fromkeys(METRICS, 0)


def _attach(client, handler):
    client._client.close()
    client._client = httpx.Client(transport=httpx.MockTransport(handler))


def test_metrics_read_borrows_the_run_resource_transport_and_decodes_the_aggregates():
    """Wrong route, auth, query or decoding breaks this test."""
    from healthcloud.models.ams_admin import InvocationMetrics

    calls: list[tuple[str, str, dict]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append((request.method, str(request.url), dict(request.url.params)))
        assert request.headers["Authorization"] == "Bearer private-token"
        return httpx.Response(200, json=METRICS)

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        _attach(sdk.ams_admin, handler)
        value = sdk.ams_admin.runs.metrics("agent")

        assert isinstance(value, InvocationMetrics)
        assert value.success_rate == 75.0
        assert not hasattr(value, "future_field")

    assert calls == [
        (
            "GET",
            "https://ams.example.test/api/ams/agents/agent/metrics?days=30",
            {"days": "30"},
        )
    ]


def test_the_metrics_read_sends_the_window_it_was_given():
    seen: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(dict(request.url.params))
        return httpx.Response(200, json=METRICS)

    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, handler)
        sdk.ams_admin.runs.metrics("agent", days=1)
        sdk.ams_admin.runs.metrics("agent", days=365)

    assert seen == [{"days": "1"}, {"days": "365"}]


def test_an_unknown_agent_is_honest_zeroes_not_a_refusal():
    """The route checks only the tenant, so the client must not invent a 404."""
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda _request: httpx.Response(200, json=ZERO_METRICS))
        value = sdk.ams_admin.runs.metrics("unknown-agent")
    assert value.total_runs == 0
    assert value.success_rate == 0.0


@pytest.mark.parametrize("days", [0, -1, 366, True, 30.0, "30"])
def test_the_metrics_read_refuses_an_out_of_range_window_before_transport(days: object):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda request: pytest.fail(f"invalid window reached transport: {request.url}"))
        with pytest.raises(ValueError):
            sdk.ams_admin.runs.metrics("agent", days=days)


@pytest.mark.parametrize("identifier", ["", "   ", ".", "..", 1, b"agent"])
def test_the_metrics_read_refuses_unsafe_agent_ids_before_transport(identifier: object):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda request: pytest.fail(f"unsafe ID reached transport: {request.url}"))
        with pytest.raises(ValueError):
            sdk.ams_admin.runs.metrics(identifier)


@pytest.mark.parametrize(
    "body",
    [
        {},
        "metrics",
        [],
        METRICS | {"total_runs": "4"},
        METRICS | {"success_rate": "75"},
        METRICS | {"total_runs": -1},
        METRICS | {"total_cost_usd": -0.5},
    ],
)
def test_the_metrics_read_refuses_malformed_response_shapes(body):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda _request: httpx.Response(200, json=body))
        with pytest.raises((TypeError, ValueError)):
            sdk.ams_admin.runs.metrics("agent")


def test_a_404_on_the_metrics_route_surfaces_as_the_transport_error():
    """A build without the route 404s; the SDK never converts it into zeros."""
    from healthcloud.errors import HealthCloudHTTPError

    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda _request: httpx.Response(404, json={"detail": "Not Found"}))
        with pytest.raises(HealthCloudHTTPError) as raised:
            sdk.ams_admin.runs.metrics("agent")
    assert raised.value.status_code == 404
