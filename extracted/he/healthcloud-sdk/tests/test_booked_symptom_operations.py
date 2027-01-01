"""The patient SDK sends one exact report and reads the original receipt."""

import json

import httpx
import pytest

from healthcloud import BookedSymptomsOperationReceipt, SubmitBookedSymptomsOperationRequest
from healthcloud.clients.patient import PatientClient
from healthcloud.errors import HealthCloudNetworkError

KEY = "940be5cc-c1fd-4b38-ae7d-13516f9ac098"
REPORT = {
    "idempotency_key": KEY,
    "appointment_id": "synthetic-booking",
    "encounter_id": "synthetic-encounter",
    "symptom_summary": "I’m only nauseous.",
}
RECEIPT = {key: value for key, value in REPORT.items() if key != "symptom_summary"} | {
    "patient_id": "synthetic-patient",
    "status": "saved",
    "request_hash": "a" * 64,
}


def test_lost_write_response_is_recovered_with_one_original_key_get():
    calls = []

    def handle(request):
        calls.append(request)
        if request.method == "POST":
            raise httpx.ReadTimeout("Synthetic lost response", request=request)
        return httpx.Response(200, json=RECEIPT)

    client = PatientClient("dev", access_token="synthetic-token")
    client._client.close()
    client._client = httpx.Client(transport=httpx.MockTransport(handle))
    try:
        with pytest.raises(HealthCloudNetworkError):
            client.submit_booked_symptoms_operation(SubmitBookedSymptomsOperationRequest.from_dict(REPORT))
        found = client.get_booked_symptoms_operation(KEY)
    finally:
        client.close()
    assert isinstance(found, BookedSymptomsOperationReceipt) and found.to_dict() == RECEIPT
    assert [(call.method, call.url.path) for call in calls] == [
        ("POST", "/patients/booked-symptoms/operations"),
        ("GET", f"/patients/booked-symptoms/operations/{KEY}"),
    ]
    assert json.loads(calls[0].content) == REPORT and not calls[1].content
    assert all(call.headers["Authorization"] == "Bearer synthetic-token" for call in calls)
