"""Offline coverage for the provider encounter queue, claim, diagnoses, sign-off and ICD-10 client methods."""

from __future__ import annotations

import json

import httpx

from healthcloud.clients.provider import ProviderClient

TOKEN = "synthetic-practitioner-token"


def _client(handler) -> ProviderClient:
    client = ProviderClient("dev", tenant_id="healthcheck", access_token=TOKEN)
    client.close()
    client._client = httpx.Client(transport=httpx.MockTransport(handler))
    return client


def _capture(response_body):
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json=response_body)

    return seen, handler


def test_queue_reads_the_unassigned_encounters():
    seen, handler = _capture(
        {
            "encounters": [
                {
                    "fhir_id": "enc-1",
                    "encounter_id": "u-1",
                    "status": "arrived",
                    "encounter_class": "AMB",
                    "patient": {"patient_id": "p1", "first_name": "Ada", "last_name": "Lovelace"},
                }
            ],
            "total": 1,
            "limit": 10,
        }
    )
    result = _client(handler).get_encounter_queue()

    assert seen[0].method == "GET" and seen[0].url.path == "/encounters/queue"
    assert result.total == 1 and result.limit == 10
    assert result.encounters[0].fhir_id == "enc-1" and result.encounters[0].patient.last_name == "Lovelace"


def test_claim_posts_to_the_encounter_with_no_body():
    seen, handler = _capture({"claimed": True})
    try:
        _client(handler).claim_encounter("enc-1")
    except Exception:  # a bare body does not validate as the full response; only the request is under test
        pass
    assert seen[0].method == "POST" and seen[0].url.path == "/encounters/enc-1/claim"
    assert seen[0].content in (b"", b"null")


def test_ensure_appointment_encounter_posts_with_no_body():
    seen, handler = _capture(
        {"encounter_id": "enc-appt-a1", "patient_id": "p1", "status": "in-progress", "created": True}
    )
    result = _client(handler).ensure_appointment_encounter("a1")
    assert seen[0].method == "POST" and seen[0].url.path == "/appointments/a1/encounter"
    assert seen[0].content in (b"", b"null")
    assert result.encounter_id == "enc-appt-a1" and result.created is True


def test_diagnoses_are_replaced_with_a_put():
    seen, handler = _capture({"encounter": {}})
    try:
        _client(handler).update_encounter_diagnoses("enc-1", [{"icd10_code": "E11.9", "rank": 1}])
    except Exception:
        pass
    assert seen[0].method == "PUT" and seen[0].url.path == "/encounters/enc-1/diagnoses"
    assert json.loads(seen[0].content) == {"diagnoses": [{"icd10_code": "E11.9", "rank": 1}]}


def test_procedures_are_replaced_with_a_put():
    body = {
        "procedures": [
            {"cpt_code": "99213", "description": "Office visit, established patient", "performed_date": "2026-11-20"}
        ]
    }
    seen, handler = _capture({"encounter_id": "enc-1", "procedures": [], "total": 0})
    try:
        _client(handler).update_encounter_procedures("enc-1", body)
    except Exception:
        pass
    assert seen[0].method == "PUT" and seen[0].url.path == "/encounters/enc-1/procedures"
    assert json.loads(seen[0].content) == body


def test_procedures_are_listed_with_a_get():
    seen, handler = _capture(
        {
            "encounter_id": "enc-1",
            "procedures": [
                {"procedure_id": "pr1", "cpt_code": "99213", "description": "Office visit", "performed_date": None}
            ],
            "total": 1,
        }
    )
    result = _client(handler).list_encounter_procedures("enc-1")

    assert seen[0].method == "GET" and seen[0].url.path == "/encounters/enc-1/procedures"
    assert result.total == 1 and result.procedures[0].cpt_code == "99213"


def test_sign_posts_to_the_encounter():
    seen, handler = _capture({})
    try:
        _client(handler).sign_encounter("enc-1", if_match="v7", approved_note_sha256="a" * 64)
    except Exception:
        pass
    assert seen[0].method == "POST" and seen[0].url.path == "/encounters/enc-1/sign"
    assert seen[0].headers["if-match"] == "v7" and seen[0].headers["x-hc-approved-note-sha256"] == "a" * 64


def test_icd10_search_sends_q_and_the_optional_limit():
    seen, handler = _capture(
        {"codes": [{"code": "E11.9", "description": "Type 2 diabetes"}], "total": 1, "release": "ICD-10-CM FY2026"}
    )
    client = _client(handler)

    result = client.search_icd10("type 2 diabetes", limit=5)
    client.search_icd10("e11")

    assert dict(seen[0].url.params) == {"q": "type 2 diabetes", "limit": "5"}
    assert dict(seen[1].url.params) == {"q": "e11"}
    assert result.codes[0].code == "E11.9" and result.release == "ICD-10-CM FY2026"


def test_list_encounters_can_ask_for_open_ones_only():
    seen, handler = _capture({"encounters": [], "total": 0})
    client = _client(handler)

    client.list_encounters()
    client.list_encounters(status="in-progress", open=True)

    assert seen[0].url.query == b""
    assert dict(seen[1].url.params) == {"status": "in-progress", "open": "true"}
