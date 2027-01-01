import json

import httpx
import pytest
from pydantic import SecretStr, ValidationError

from healthcloud.clients.ams import AmsClient
from healthcloud.errors import HealthCloudHTTPError, HealthCloudNetworkError
from healthcloud.models.ams_v2 import V2PatientBindingRequest, V2PatientBindingResult

RUN = "14756c55-0d41-42fe-9fe9-3b40ef0a3c4b"
OP = "21456c55-0d41-42fe-9fe9-3b40ef0a3c4b"
PREVIOUS = "31456c55-0d41-42fe-9fe9-3b40ef0a3c4b"
CLAIM = "fixture-private-run-claim-1234567890_"
TOKEN = "fixture.patient-token.explicit"
ORIGIN = "https://patient.example.test"
RESULT = {"status": "bound", "run_id": RUN, "operation_id": OP, "patient_id": "synthetic-patient", "last_turn_id": None}


@pytest.fixture
def client_factory():
    clients = []

    def make(handler):
        client = AmsClient("dev", base_url_override="https://v2.example.test/api/ams")
        client._client.close()
        client._client = httpx.Client(transport=httpx.MockTransport(handler), follow_redirects=False)
        client.set_access_token("fixture-staff-must-never-travel")
        clients.append(client)
        return client

    yield make
    for client in clients:
        client.close()


def command(previous=None):
    return V2PatientBindingRequest(operation_id=OP, run_secret=CLAIM, expected_last_turn_id=previous)


def bind(client, request=None, **kwargs):
    terms = dict(patient_access_token=TOKEN, origin=ORIGIN)
    terms.update(kwargs)
    return client.bind_v2_patient("tenant", "entry", RUN, command() if request is None else request, **terms)


@pytest.mark.parametrize("secret", [False, True])
@pytest.mark.parametrize("previous", [None, PREVIOUS])
def test_binding_uses_explicit_patient_token_and_exact_command(client_factory, secret, previous):
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(200, json={**RESULT, "last_turn_id": previous})

    client = client_factory(handler)
    original = command(previous)
    result = bind(client, original, patient_access_token=SecretStr(TOKEN) if secret else TOKEN)
    assert result.patient_id == "synthetic-patient"
    assert result.last_turn_id == previous
    assert len(calls) == 1
    sent = calls[0]
    assert sent.method == "POST"
    assert str(sent.url) == f"https://v2.example.test/api/ams/tenants/tenant/agents/entry/runs/{RUN}/patient-binding"
    assert sent.headers["Authorization"] == "Bearer " + TOKEN
    assert sent.headers["Origin"] == ORIGIN
    assert sent.headers["Content-Type"] == "application/json"
    assert json.loads(sent.content) == {"operation_id": OP, "run_secret": CLAIM, "expected_last_turn_id": previous}
    assert len(sent.content) <= 1024
    assert client.access_token == "fixture-staff-must-never-travel"
    assert original.expected_last_turn_id == previous
    assert CLAIM not in str(sent.url) and TOKEN not in str(sent.url)


@pytest.mark.parametrize(
    "field,bad",
    [
        ("run_id", "bad"),
        ("run_id", RUN.upper()),
        ("tenant_id", ".."),
        ("agent_id", " entry"),
        ("origin", "https://user:private@example.test"),
        ("patient_access_token", ""),
        ("patient_access_token", None),
        ("patient_access_token", "x" * 4097),
        ("patient_access_token", "private\nheader"),
        ("patient_access_token", "nonascii-\u00e9"),
        ("patient_access_token", "space token"),
    ],
)
def test_binding_rejects_invalid_input_without_io(client_factory, field, bad):
    calls = []
    client = client_factory(lambda request: calls.append(request))
    terms = dict(
        tenant_id="tenant", agent_id="entry", run_id=RUN, request=command(), patient_access_token=TOKEN, origin=ORIGIN
    )
    terms[field] = bad
    with pytest.raises(ValueError) as error:
        client.bind_v2_patient(**terms)
    assert str(error.value).startswith("Invalid V2")
    assert error.value.__context__ is None and error.value.__cause__ is None
    assert not calls


@pytest.mark.parametrize(
    "fields",
    [
        {"operation_id": OP, "run_secret": SecretStr(CLAIM)},
        {"operation_id": OP.upper(), "run_secret": SecretStr(CLAIM), "expected_last_turn_id": None},
        {"operation_id": OP, "run_secret": SecretStr(CLAIM), "expected_last_turn_id": "bad"},
        {"operation_id": OP, "run_secret": SecretStr("x" * 31), "expected_last_turn_id": None},
        {"operation_id": OP, "run_secret": SecretStr("x" * 129), "expected_last_turn_id": None},
        {"operation_id": OP, "run_secret": SecretStr("/" * 32), "expected_last_turn_id": None},
    ],
)
def test_binding_revalidates_constructed_models_before_io(client_factory, fields):
    calls = []
    client = client_factory(lambda request: calls.append(request))
    malformed = V2PatientBindingRequest.model_construct(**fields)
    with pytest.raises(ValueError, match="^Invalid V2 patient binding request$") as error:
        bind(client, malformed)
    assert error.value.__context__ is None and error.value.__cause__ is None
    assert not calls


def test_binding_rejects_unknown_request_fields(client_factory):
    calls = []
    client = client_factory(lambda request: calls.append(request))
    with pytest.raises(ValueError, match="^Invalid V2 patient binding request$"):
        bind(
            client, {"operation_id": OP, "run_secret": CLAIM, "expected_last_turn_id": None, "patient_id": "forbidden"}
        )
    assert not calls


@pytest.mark.parametrize(
    "change",
    [
        {"status": "pending"},
        {"status": None},
        {"run_id": OP},
        {"run_id": RUN.upper()},
        {"operation_id": RUN},
        {"last_turn_id": PREVIOUS},
        {"patient_id": ""},
        {"patient_id": "x" * 161},
        {"patient_id": "other/patient"},
        {"unexpected": CLAIM},
    ],
)
def test_binding_receipt_matches_original_operation(client_factory, change):
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(200, json={**RESULT, **change})

    client = client_factory(handler)
    with pytest.raises(ValueError, match="binding outcome unknown") as error:
        bind(client)
    assert len(calls) == 1
    assert error.value.__context__ is None
    assert CLAIM not in str(error.value)


@pytest.mark.parametrize("media_type", ["application/json", "application/problem+json"])
@pytest.mark.parametrize("status", [301, 307, 401, 403, 404, 409, 413, 422, 429, 503])
def test_binding_http_failures_are_sanitized_and_send_once(client_factory, status, media_type):
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(
            status,
            json={"status": status, "detail": TOKEN + CLAIM},
            headers={"Location": "https://elsewhere.example/" + TOKEN, "Content-Type": media_type},
        )

    client = client_factory(handler)
    with pytest.raises(HealthCloudHTTPError) as error:
        bind(client)
    failure = error.value
    assert len(calls) == 1 and failure.status_code == status
    assert failure.parsed_body is None and failure.response_text is None
    assert failure.__context__ is None and failure.__cause__ is None
    assert TOKEN not in repr(failure.args) + repr(vars(failure))
    assert CLAIM not in repr(failure.args) + repr(vars(failure))
    if status in {401, 503}:
        assert "binding outcome unknown" in str(failure)


@pytest.mark.parametrize("mode", ["timeout", "invalid-json", "missing-field", "non-object"])
def test_binding_uncertainty_is_sanitized_and_send_once(client_factory, mode):
    calls = []

    def handler(request):
        calls.append(request)
        if mode == "timeout":
            raise httpx.ReadTimeout(TOKEN + CLAIM, request=request)
        if mode == "invalid-json":
            return httpx.Response(200, text=TOKEN + CLAIM)
        if mode == "non-object":
            return httpx.Response(200, json=[TOKEN, CLAIM])
        return httpx.Response(200, json={key: value for key, value in RESULT.items() if key != "operation_id"})

    client = client_factory(handler)
    category = HealthCloudNetworkError if mode == "timeout" else ValueError
    with pytest.raises(category, match="binding outcome unknown") as error:
        bind(client)
    failure = error.value
    assert len(calls) == 1
    assert failure.__context__ is None and failure.__cause__ is None
    assert TOKEN not in repr(failure.args) + repr(vars(failure))
    assert CLAIM not in repr(failure.args) + repr(vars(failure))
    if mode == "timeout":
        assert failure.cause is None


def test_binding_manual_retry_preserves_command(client_factory):
    calls = []

    def handler(request):
        calls.append(request)
        if len(calls) == 1:
            raise httpx.ReadTimeout("unknown commit", request=request)
        return httpx.Response(200, json=RESULT)

    client = client_factory(handler)
    original = command()
    with pytest.raises(HealthCloudNetworkError):
        bind(client, original)
    result = bind(client, original, patient_access_token="fixture.refreshed.patient-token")
    assert result.operation_id == OP
    assert len(calls) == 2 and calls[0].url == calls[1].url
    assert calls[0].content == calls[1].content
    assert calls[0].headers["Authorization"] != calls[1].headers["Authorization"]


@pytest.mark.parametrize("length", [32, 128])
def test_binding_models_are_private_and_immutable(length):
    private = "x" * length
    original = V2PatientBindingRequest(operation_id=OP, run_secret=private, expected_last_turn_id=None)
    assert private not in repr(original) and private not in original.model_dump_json()
    with pytest.raises(ValidationError):
        original.operation_id = RUN
    result = V2PatientBindingResult.model_validate(RESULT)
    assert "synthetic-patient" not in repr(result)
    with pytest.raises(ValidationError):
        result.patient_id = "different"
    with pytest.raises(ValidationError) as error:
        V2PatientBindingRequest(operation_id=OP, run_secret=private + "/", expected_last_turn_id=None)
    assert private not in str(error.value)


def test_binding_accepts_maximum_token_without_changing_client(client_factory):
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(200, json=RESULT)

    client = client_factory(handler)
    bind(client, patient_access_token="x" * 4096)
    assert len(calls[0].headers["Authorization"]) == 4103
    assert client.access_token == "fixture-staff-must-never-travel"
