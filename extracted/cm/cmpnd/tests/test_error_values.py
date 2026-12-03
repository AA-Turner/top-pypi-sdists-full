"""A refusal's values: every body field outside the envelope's own.

Serve writes the values a message names beside ``error`` and ``error_code``,
such as ``trace_id`` or ``limit_bytes``. Each error class that keeps
``error_code`` also keeps those fields as ``values``, so a caller reads them by
name instead of parsing the message. ``docs/schemas/api-error.schema.json``
lists the envelope's own names in ``$defs/reserved_name``, and serve's emitter
tests its list against the same file.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from unittest import mock

import httpx
import pytest

from cmpnd import _http, deployment_runs
from cmpnd.optimization import OptimizeError

SCHEMA = Path(__file__).resolve().parents[2] / "docs" / "schemas" / "api-error.schema.json"
ENDPOINT = "http://serve.test"

TRACE_NOT_FOUND: dict[str, Any] = {
    "error": "trace t_1 not found",
    "error_code": "trace_not_found",
    "trace_id": "t_1",
}


def test_the_reserved_names_are_the_schemas() -> None:
    schema = json.loads(SCHEMA.read_text())
    assert _http.RESERVED_ERROR_FIELDS == frozenset(schema["$defs"]["reserved_name"]["enum"])


@pytest.mark.parametrize(
    ("body", "values"),
    [
        (TRACE_NOT_FOUND, {"trace_id": "t_1"}),
        (
            {
                "error": "busy",
                "error_code": "label_search_busy",
                "reason": "global",
                "retryable": True,
                "retry_after": 2,
            },
            {"reason": "global"},
        ),
        (
            {
                "error": "too big",
                "error_code": "body_too_large",
                "limit_bytes": 26214400,
                "fields": ["traces"],
                "remedy": {"steps": []},
            },
            {"limit_bytes": 26214400, "fields": ["traces"]},
        ),
        ({"error": "insert failed", "error_code": "internal_error"}, {}),
        ({"error": {"type": "no_credential", "message": "x"}}, {}),
    ],
)
def test_values_are_the_fields_outside_the_envelope(body: dict[str, Any], values: dict[str, Any]) -> None:
    assert _http.refusal_values(body) == values
    assert _http.ApiError("refused", detail=body).values == values


def test_an_api_error_without_a_body_has_no_values() -> None:
    assert _http.ApiError("could not connect").values == {}


def test_the_api_client_keeps_a_refusals_values() -> None:
    def handle(request: httpx.Request) -> httpx.Response:
        return httpx.Response(422, json=TRACE_NOT_FOUND)

    real = httpx.Client
    with mock.patch("httpx.Client", lambda **kwargs: real(**kwargs, transport=httpx.MockTransport(handle))):
        with pytest.raises(_http.ApiError) as raised:
            _http.ApiClient("test-key", ENDPOINT).get("/api/v1/traces/t_1")
    assert raised.value.error_code == "trace_not_found"
    assert raised.value.values == {"trace_id": "t_1"}


def test_a_run_refusal_keeps_its_values_through_the_cli() -> None:
    from cmpnd.cli.commands import deployments

    request = httpx.Request("POST", ENDPOINT + "/api/v1/programs/by-name/trend/tags/main/runs")
    refused = deployment_runs.RunRefused("refused", request=request, response=httpx.Response(409, json=TRACE_NOT_FOUND))
    assert refused.values == {"trace_id": "t_1"}
    assert deployments._http_refusal(refused).values == {"trace_id": "t_1"}


def test_an_optimize_refusal_keeps_its_values() -> None:
    request = httpx.Request("POST", ENDPOINT + "/api/v1/optimizations/initiate")
    error = OptimizeError.refused("initiate gepa step", httpx.Response(409, json=TRACE_NOT_FOUND, request=request))
    assert error.values == {"trace_id": "t_1"}


def test_an_optimize_error_serve_did_not_send_has_no_values() -> None:
    assert OptimizeError("upload step did not return an upload_url").values == {}
