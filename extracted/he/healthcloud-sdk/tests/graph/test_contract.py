"""Synthetic transport tests for the configured Graph reference oracle."""

import copy
import json
import subprocess
import sys
import traceback
import xml.etree.ElementTree as ET
from pathlib import Path

import httpx
import pytest

from healthcloud.clients.graph import GraphClient

from .scenario import owned_clients, run_scenario

CONFIG = {
    "owned": True,
    "role": "patient",
    "tenant_id": "synthetic-tenant",
    "patient_id": "synthetic-patient",
    "vocabulary": "SNOMED",
    "search_term": "asthma",
    "expected_concept_id": "SNOMED:195967001",
}
ENV = {
    "HC_GRAPH_ENVIRONMENT": "dev",
    "HC_GRAPH_FIXTURE": json.dumps(CONFIG),
    "HC_GRAPH_ACCESS_TOKEN": "private-token",
}
TOKEN, PAYLOAD = ENV["HC_GRAPH_ACCESS_TOKEN"], "private-clinical-payload"
CONCEPT = {
    "id": CONFIG["expected_concept_id"],
    "code": "195967001",
    "vocabulary": "SNOMED",
    "preferred_term": "Asthma",
    "synonyms": [],
}
STEPS = [
    "/connect",
    "/graph/medical-concepts/search",
    "/medical-concepts/SNOMED:195967001",
    "/medical-concepts/vocabularies",
    "/medical-concepts?vocabulary=SNOMED&limit=100&offset=0",
    "/documents?limit=1&offset=0",
    "/documents/search?q=asthma&limit=1&offset=0",
    "/diagnostic-tests/specialties",
    "/diagnostic-tests",
]


@pytest.fixture
def transport():
    clients, requests = [], []

    def factory(handler=None):
        def respond(request):
            requests.append(request)
            path = request.url.path
            data = {"service": "graph", "status": "connected"} if path == "/connect" else []
            if path == "/connect":
                assert "authorization" not in request.headers
            else:
                assert request.headers["authorization"] == "Bearer " + TOKEN
            if path == "/graph/medical-concepts/search":
                assert request.method == "POST" and json.loads(request.content) == {
                    "limit": 20,
                    "offset": 0,
                    "phrase": "asthma",
                    "rag": False,
                    "vocabulary": "SNOMED",
                }
                data = {
                    "concepts": [copy.deepcopy(CONCEPT)],
                    "total": 1,
                    "request": json.loads(request.content),
                }
            if path == "/medical-concepts/SNOMED:195967001":
                data = {
                    "concept": copy.deepcopy(CONCEPT),
                    "relationships": {"parents": [], "children": [], "attributes": []},
                }
            return handler(request, data) if handler else httpx.Response(200, json=data)

        graph = GraphClient("dev")
        graph.close()
        graph._client = httpx.Client(transport=httpx.MockTransport(respond))
        clients.append(graph)
        return graph

    yield factory, clients, requests
    for client in clients:
        client.close()
        assert client._client.is_closed


def execute(transport, handler=None):
    with owned_clients(ENV, lambda: transport[0](handler)) as fixture:
        run_scenario(*fixture, ENV)


def test_graph_outcome_and_wrong_state(transport):
    execute(transport)
    assert [request.url.raw_path.decode() for request in transport[2]] == STEPS
    assert all(client._client.is_closed for client in transport[1])


@pytest.mark.parametrize("fault", ["empty", "wrong-id", "detail-wrong-id", "malformed-search", "malformed-detail"])
def test_graph_outcome_rejects_wrong_state(transport, fault):
    def respond(request, data):
        if request.url.path == "/graph/medical-concepts/search":
            if fault == "empty":
                data["concepts"] = []
            if fault == "wrong-id":
                data["concepts"][0]["id"] = "SNOMED:other"
            if fault == "malformed-search":
                data = {"total": 1}
        if request.url.path.endswith(CONFIG["expected_concept_id"]):
            if fault == "detail-wrong-id":
                data["concept"]["id"] = "SNOMED:other"
            if fault == "malformed-detail":
                data = {"concept": None}
        return httpx.Response(200, json=data)

    with pytest.raises(AssertionError, match="Graph reference lookup failed"):
        execute(transport, respond)


@pytest.mark.parametrize("step", range(len(STEPS)))
@pytest.mark.parametrize("status", [401, 503])
def test_graph_failure_releases_owned_resources(transport, step, status):
    def respond(_request, _data):
        return (
            httpx.Response(status, json={"error": PAYLOAD, "token": TOKEN})
            if len(transport[2]) == step + 1
            else httpx.Response(200, json=_data)
        )

    with pytest.raises(AssertionError, match="Graph reference lookup failed"):
        execute(transport, respond)
    assert len(transport[2]) == step + 1 and all(client._client.is_closed for client in transport[1])


def test_graph_fixture_lifecycle_cleanup_failure(transport, monkeypatch):
    with (
        pytest.raises(AssertionError, match="Graph cleanup failed"),
        owned_clients(ENV, transport[0]),
    ):
        original = transport[1][0].close
        monkeypatch.setattr(transport[1][0], "close", lambda: (_ for _ in ()).throw(RuntimeError(PAYLOAD)))
    monkeypatch.setattr(transport[1][0], "close", original)


@pytest.mark.parametrize(
    "key,value",
    [
        ("HC_GRAPH_ENVIRONMENT", "prod"),
        ("HC_GRAPH_ACCESS_TOKEN", ""),
        ("HC_GRAPH_ACCESS_TOKEN", "   "),
        ("HC_GRAPH_FIXTURE", "{}"),
        ("HC_GRAPH_FIXTURE", json.dumps({**CONFIG, "owned": False})),
        ("HC_GRAPH_FIXTURE", json.dumps({**CONFIG, "role": "provider"})),
        ("HC_GRAPH_FIXTURE", json.dumps({**CONFIG, "patient_id": ""})),
        ("HC_GRAPH_FIXTURE", json.dumps({**CONFIG, "patient_id": "bad/id"})),
        ("HC_GRAPH_FIXTURE", json.dumps({**CONFIG, "vocabulary": "snomed"})),
        ("HC_GRAPH_FIXTURE", json.dumps({**CONFIG, "search_term": ""})),
        ("HC_GRAPH_FIXTURE", json.dumps({**CONFIG, "expected_concept_id": "not-a-concept"})),
        ("HC_GRAPH_FIXTURE", json.dumps({**CONFIG, "expected_concept_id": "RXNORM:123"})),
    ],
)
def test_missing_configuration_fails_before_network(key, value):
    called = []
    with (
        pytest.raises((AssertionError, ValueError)),
        owned_clients({**ENV, key: value}, lambda: called.append(True)),
    ):
        pass
    assert not called


def test_graph_diagnostics_are_redacted(transport):
    with pytest.raises(AssertionError) as error:
        execute(
            transport,
            lambda _request, _data: (_ for _ in ()).throw(httpx.ConnectError(TOKEN + PAYLOAD)),
        )
    diagnostic = "".join(traceback.format_exception(error.value))
    assert all(secret not in diagnostic for secret in (TOKEN, PAYLOAD))


def test_graph_selection_and_native_results(tmp_path, child_env):
    root = Path(__file__).resolve().parents[4]
    for _ in range(2):
        result = subprocess.run(
            [sys.executable, str(root / "integration-tests/python/graph_integration.py")],
            cwd=root,
            env=child_env(HC_INTEGRATION_REPORT_DIR=str(tmp_path), HC_GRAPH_ACCESS_TOKEN=TOKEN),
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        assert result.returncode == 1
    reports = list(tmp_path.rglob("junit.xml"))
    assert len(reports) == 2
    for report in reports:
        suite = ET.parse(report).getroot()
        assert sum(int(s.get("failures", 0)) + int(s.get("errors", 0)) for s in suite) == 1
        assert TOKEN not in report.read_text()
