"""SDK deserialization retains the wire contract verified against synthetic FHIR."""

import json

import httpx
import pytest

from healthcloud.clients.ehr import EhrClient
from healthcloud.clients.patient import PatientClient


@pytest.mark.parametrize("index", [0, 1, 2], ids=["statement-partial-date", "request-zero-dose", "absent-dosage"])
@pytest.mark.parametrize("service", ["ehr", "patient-get", "patient-list"])
def test_sdk_medication_readback_keeps_unknowns_and_source_precision(pytestconfig, index, service):
    root = pytestconfig.rootpath.parent.parent
    fixture = json.loads((root / "tests" / "fixtures" / "medication-readback.json").read_text())[index]
    calls = []

    def respond(request):
        calls.append(request)
        assert request.method == "GET"
        path = "/patients/synthetic-patient/medications" if service == "ehr" else "/patients/medications"
        if service == "patient-get":
            path += "/synthetic-medication"
        else:
            assert request.url.params["resource_type"] == fixture["source"]["resourceType"]
        assert request.url.path == path
        assert request.headers["authorization"] == "Bearer synthetic-token"
        return httpx.Response(
            200, json=fixture["response"]["medications"][0] if service == "patient-get" else fixture["response"]
        )

    client = (EhrClient if service == "ehr" else PatientClient)("dev", access_token="synthetic-token")
    try:
        client._client.close()
        client._client = httpx.Client(transport=httpx.MockTransport(respond))
        if service == "ehr":
            medication = client.list_medications("synthetic-patient", fixture["source"]["resourceType"]).medications[0]
        elif service == "patient-get":
            medication = client.get_medication("synthetic-medication")
        else:
            medication = client.list_medications(fixture["source"]["resourceType"]).medications[0]
        assert medication.route is None
        if index == 2:
            assert medication.dosage is None
        else:
            assert medication.dosage.frequency is None
            assert medication.dosage.value == (None if index == 0 else 0)
        assert medication.source_dates == fixture["response"]["medications"][0]["source_dates"]
        assert [entry.model_dump(mode="json") for entry in medication.source_dosage] == fixture["response"][
            "medications"
        ][0]["source_dosage"]
    finally:
        client.close()
    assert len(calls) == 1
