import json

import httpx
import pytest
from pydantic import ValidationError

from healthcloud.clients.ams import AmsClient
from healthcloud.errors import HealthCloudHTTPError, HealthCloudNetworkError
from healthcloud.models.ams_v2 import V2OwnedRun, V2PublicAgent

ORIGIN = "https://patient.example.test"
RUN_ID = "14756c55-0d41-42fe-9fe9-3b40ef0a3c4b"
CLAIM = "synthetic-private-ownership-claim-1234567890_"
PROTOCOL = "dbos_signin_actions_v1"
ENTRY = {"id": "entry", "name": "Entry", "protocol": PROTOCOL}
RUN = {"run_id": RUN_ID, "run_secret": CLAIM, "protocol": PROTOCOL}


@pytest.fixture
def client_factory():
    clients = []

    def make(handler):
        client = AmsClient("dev", base_url_override="https://v2.example.test/api/ams")
        client._client.close()
        client._client = httpx.Client(transport=httpx.MockTransport(handler), follow_redirects=False)
        client.set_access_token("fixture-staff-token-must-not-travel")
        clients.append(client)
        return client

    yield make
    for client in clients:
        client.close()


def test_v2_discovery_is_public_and_typed(client_factory):
    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(200, json={"agents": [ENTRY]})

    client = client_factory(handler)
    result = client.discover_v2_agents("tenant/with space", origin=ORIGIN)
    assert result.agents[0].id == "entry"
    request = requests[0]
    assert len(requests) == 1
    assert request.method == "GET"
    assert str(request.url) == "https://v2.example.test/api/ams/public/tenants/tenant%2Fwith%20space/agents"
    assert request.headers["Origin"] == ORIGIN
    assert "Authorization" not in request.headers
    with pytest.raises(ValidationError):
        result.agents = []


def test_v2_admission_sends_one_empty_body(client_factory):
    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(201, json=RUN)

    client = client_factory(handler)
    result = client.create_v2_run("tenant", "entry/with space", origin="http://localhost:4173")
    assert result.run_id == RUN_ID
    assert result.run_secret.get_secret_value() == CLAIM
    request = requests[0]
    assert len(requests) == 1
    assert request.method == "POST"
    assert request.url.raw_path == b"/api/ams/public/tenants/tenant/agents/entry%2Fwith%20space/runs"
    assert json.loads(request.content) == {}
    assert request.headers["Origin"] == "http://localhost:4173"
    assert request.headers["Content-Type"] == "application/json"
    assert "Authorization" not in request.headers


@pytest.mark.parametrize("method", ["discover", "admit"])
@pytest.mark.parametrize("field", ["tenant", "origin"])
@pytest.mark.parametrize("bad", ["", " ", ".", "..", "a" * 257, " value", "value ", "private\r\nvalue", None, 2])
def test_v2_inputs_fail_before_network(client_factory, method, field, bad):
    calls = []
    client = client_factory(lambda request: calls.append(request))
    arguments = {"tenant": "tenant", "origin": ORIGIN}
    arguments[field] = bad
    with pytest.raises(ValueError) as error:
        if method == "discover":
            client.discover_v2_agents(arguments["tenant"], origin=arguments["origin"])
        else:
            client.create_v2_run(arguments["tenant"], "entry", origin=arguments["origin"])
    assert str(error.value) in {"Invalid V2 identifier", "Invalid V2 origin"}
    assert error.value.__context__ is None
    assert not calls


@pytest.mark.parametrize(
    "bad",
    [
        "https://user:private@example.test",
        "https://example.test/",
        "https://example.test/path",
        "https://example.test?private",
        "https://example.test#private",
        "https://EXAMPLE.test",
        "https://example.test:0",
        "null",
        "file:///private",
        "https://example.test\\private",
        "https://example.test:\u0661",
    ],
)
def test_v2_origins_are_exact_before_network(client_factory, bad):
    calls = []
    client = client_factory(lambda request: calls.append(request))
    with pytest.raises(ValueError, match="^Invalid V2 origin$"):
        client.create_v2_run("tenant", "entry", origin=bad)
    assert not calls


@pytest.mark.parametrize("bad", ["", " ", ".", "..", "a" * 257, "x\n", None])
def test_v2_agent_ids_fail_before_network(client_factory, bad):
    calls = []
    client = client_factory(lambda request: calls.append(request))
    with pytest.raises(ValueError, match="^Invalid V2 identifier$"):
        client.create_v2_run("tenant", bad, origin=ORIGIN)
    assert not calls


@pytest.mark.parametrize(
    "body",
    [
        None,
        [],
        "private-response",
        {},
        {**RUN, "run_id": RUN_ID.upper()},
        {**RUN, "run_id": RUN_ID.replace("-", "")},
        {**RUN, "run_id": 12},
        {**RUN, "run_secret": "short"},
        {**RUN, "run_secret": "x" * 129},
        {**RUN, "run_secret": "x" * 31 + "/"},
        {**RUN, "protocol": ""},
        {**RUN, "protocol": "x" * 129},
        {**RUN, "protocol": 2},
    ],
)
def test_v2_models_reject_malformed_responses(client_factory, body):
    calls = []

    def handler(request):
        calls.append(request)
        if body == "private-response":
            return httpx.Response(201, text=body)
        return httpx.Response(201, json=body)

    client = client_factory(handler)
    with pytest.raises(ValueError, match="admission outcome unknown") as error:
        client.create_v2_run("tenant", "entry", origin=ORIGIN)
    assert len(calls) == 1
    assert CLAIM not in str(error.value)
    assert error.value.__context__ is None and error.value.__cause__ is None


@pytest.mark.parametrize(
    "body",
    [
        None,
        [],
        {},
        {"agents": "bad"},
        {"agents": [None]},
        {"agents": [{**ENTRY, "extra": CLAIM}]},
        {"agents": [{**ENTRY, "id": ""}]},
        {"agents": [{**ENTRY, "id": "x" * 257}]},
        {"agents": [{**ENTRY, "name": ""}]},
        {"agents": [{**ENTRY, "name": "x" * 1025}]},
        {"agents": [{**ENTRY, "protocol": "x" * 129}]},
    ],
)
def test_v2_discovery_rejects_malformed_responses(client_factory, body):
    client = client_factory(lambda _: httpx.Response(200, json=body))
    with pytest.raises(ValueError, match="^Invalid V2 public entry response$") as error:
        client.discover_v2_agents("tenant", origin=ORIGIN)
    assert error.value.__context__ is None


@pytest.mark.parametrize("length", [32, 128])
def test_v2_claim_is_redacted(length):
    private = "x" * length
    result = V2OwnedRun.model_validate({**RUN, "run_secret": private})
    assert result.run_secret.get_secret_value() == private
    assert private not in repr(result)
    assert private not in result.model_dump_json()
    assert "**********" in result.model_dump_json()
    with pytest.raises(ValidationError):
        result.run_id = RUN_ID
    agent = V2PublicAgent(id="x" * 256, name="x" * 1024, protocol="x" * 128)
    assert len(agent.id) == 256
    with pytest.raises(ValidationError):
        agent.protocol = PROTOCOL


@pytest.mark.parametrize("status", [301, 302, 307, 403, 404, 429, 503])
@pytest.mark.parametrize("admission", [False, True])
def test_v2_errors_are_sanitized_and_not_retried(client_factory, status, admission):
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(
            status, json={"detail": CLAIM}, headers={"Location": "https://private.example.test/" + CLAIM}
        )

    client = client_factory(handler)
    with pytest.raises(HealthCloudHTTPError) as error:
        if admission:
            client.create_v2_run("tenant", "entry", origin=ORIGIN)
        else:
            client.discover_v2_agents("tenant", origin=ORIGIN)
    assert len(calls) == 1
    failure = error.value
    assert failure.status_code == status
    assert failure.response_text is None and failure.parsed_body is None
    assert failure.__cause__ is None and failure.__context__ is None
    assert CLAIM not in repr(failure.args) + repr(vars(failure))


def test_v2_timeout_reports_unknown_without_retry(client_factory):
    calls = []

    def handler(request):
        calls.append(request)
        raise httpx.ReadTimeout(CLAIM, request=request)

    client = client_factory(handler)
    with pytest.raises(HealthCloudNetworkError, match="admission outcome unknown") as error:
        client.create_v2_run("tenant", "entry", origin=ORIGIN)
    assert len(calls) == 1
    failure = error.value
    assert failure.cause is None and failure.__cause__ is None and failure.__context__ is None
    assert CLAIM not in repr(failure.args) + repr(vars(failure))


def test_v2_run_receipt_accepts_guest_session_id_and_ignores_new_fields():
    """The live run response gained guest_session_id (services #2035); new fields must not fail admission."""
    from healthcloud.models.ams_v2 import V2OwnedRun

    run = V2OwnedRun.model_validate({**RUN, "guest_session_id": "guest-1", "future_field": {"x": 1}})
    assert run.guest_session_id == "guest-1" and run.run_id == RUN["run_id"]
    assert "future_field" not in run.model_dump()
