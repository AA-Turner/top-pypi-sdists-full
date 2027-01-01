"""Keyed flags use closed receipts; errors never cause a hidden retry."""

import json
from copy import deepcopy

import httpx
import pytest

from healthcloud import ApplyPatientFlagsRequest, FlagOperationReceipt
from healthcloud.clients.patient import PatientClient
from healthcloud.errors import HealthCloudHTTPError, HealthCloudNetworkError

KEY = "940be5cc-c1fd-4b38-ae7d-13516f9ac098"
FLAGS = {"aFlag": True, "mixed.Name": False}
RECEIPT = {"idempotency_key": KEY, "patient_id": "synthetic-patient", "status": "applied", "flags": FLAGS}


@pytest.fixture
def client():
    result = PatientClient("dev", access_token="synthetic-token")
    result._client.close()
    yield result
    result._client.close()


def test_authenticated_apply_and_lookup_preserve_exact_patch(client):
    calls = []

    def handle(request):
        calls.append(request)
        return httpx.Response(200, json=RECEIPT)

    client._client = httpx.Client(transport=httpx.MockTransport(handle))
    request = ApplyPatientFlagsRequest.from_dict({"idempotency_key": KEY, "flags": FLAGS})
    saved = client.apply_patient_flags_operation(request)
    found = client.get_patient_flags_operation(KEY)
    assert isinstance(saved, FlagOperationReceipt) and saved == found
    assert saved.flags == FLAGS
    assert [item.method for item in calls] == ["POST", "GET"]
    assert calls[0].url.path == "/patients/flags/operations"
    assert calls[1].url.path == f"/patients/flags/operations/{KEY}"
    assert json.loads(calls[0].content) == {"idempotency_key": KEY, "flags": FLAGS}
    assert all(item.headers["Authorization"] == "Bearer synthetic-token" for item in calls)
    assert not calls[1].content and not calls[1].url.query


@pytest.mark.parametrize(
    "field,value",
    [
        ("idempotency_key", "00000000-0000-0000-0000-000000000000"),
        ("patient_id", "../other"),
        ("status", "unknown"),
        ("flags", {"aFlag": 1}),
        ("flags", {}),
        ("extra", True),
        ("status", None),
    ],
)
def test_malformed_or_mismatched_receipts_fail_closed(client, field, value):
    body = deepcopy(RECEIPT)
    body[field] = value
    client._client = httpx.Client(transport=httpx.MockTransport(lambda _: httpx.Response(200, json=body)))
    with pytest.raises(ValueError, match="receipt"):
        client.get_patient_flags_operation(KEY)


def test_apply_rejects_different_patch_receipt(client):
    body = {**RECEIPT, "flags": {"unrelated": True}}
    client._client = httpx.Client(transport=httpx.MockTransport(lambda _: httpx.Response(200, json=body)))
    with pytest.raises(ValueError, match="receipt"):
        client.apply_patient_flags_operation(
            ApplyPatientFlagsRequest.from_dict({"idempotency_key": KEY, "flags": FLAGS})
        )


@pytest.mark.parametrize("status", [404, 409, 503])
def test_http_failures_preserve_status_without_retry(client, status):
    calls = []
    body = {"error": "Synthetic unknown outcome", "outcome": {"idempotency_key": KEY, "status": "unknown"}}

    def handle(request):
        calls.append(request)
        return httpx.Response(status, json=body)

    client._client = httpx.Client(transport=httpx.MockTransport(handle))
    with pytest.raises(HealthCloudHTTPError) as caught:
        client.apply_patient_flags_operation(
            ApplyPatientFlagsRequest.from_dict({"idempotency_key": KEY, "flags": FLAGS})
        )
    assert caught.value.parsed_body == {"status": status} and len(calls) == 1


def test_timeout_is_not_retried(client):
    calls = []

    def handle(request):
        calls.append(request)
        raise httpx.ReadTimeout("Synthetic lost acknowledgement", request=request)

    client._client = httpx.Client(transport=httpx.MockTransport(handle))
    with pytest.raises(HealthCloudNetworkError):
        client.apply_patient_flags_operation(
            ApplyPatientFlagsRequest.from_dict({"idempotency_key": KEY, "flags": FLAGS})
        )
    assert len(calls) == 1


@pytest.mark.parametrize("key", ["../other", KEY.upper(), KEY + "\n"])
def test_invalid_lookup_key_never_sends(client, key):
    calls = []
    client._client = httpx.Client(transport=httpx.MockTransport(lambda request: calls.append(request)))
    with pytest.raises(ValueError):
        client.get_patient_flags_operation(key)
    assert not calls


def test_patch_is_snapshotted_before_transport(client):
    request = ApplyPatientFlagsRequest.from_dict({"idempotency_key": KEY, "flags": dict(FLAGS)})

    def handle(wire):
        request.flags["aFlag"] = False
        assert json.loads(wire.content)["flags"] == FLAGS
        return httpx.Response(200, json=RECEIPT)

    client._client = httpx.Client(transport=httpx.MockTransport(handle))
    assert client.apply_patient_flags_operation(request).flags == FLAGS
