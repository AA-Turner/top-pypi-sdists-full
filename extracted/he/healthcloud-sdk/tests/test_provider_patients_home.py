"""Offline coverage for provider patients, the home summary and lab orders."""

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


def test_list_patients_sends_only_the_filters_given():
    seen, handler = _capture({"patients": [], "total": 0})
    client = _client(handler)

    client.list_patients()
    client.list_patients(q="ada", page_size=25, page_token="tok-1")

    assert seen[0].url.path == "/patients" and seen[0].url.query == b""
    assert dict(seen[1].url.params) == {"q": "ada", "page_size": "25", "page_token": "tok-1"}
    assert seen[1].headers["authorization"] == f"Bearer {TOKEN}"


def test_create_patient_posts_the_details():
    seen, handler = _capture({"patient": {"patient_id": "p1"}})
    client = _client(handler)
    request = {"first_name": "Ada", "last_name": "Lovelace", "date_of_birth": "1980-01-02", "gender": "female"}

    result = client.create_patient(request)

    assert seen[0].method == "POST" and seen[0].url.path == "/patients"
    assert json.loads(seen[0].content) == request
    assert result.patient.patient_id == "p1"


def test_home_summary_reads_the_counts():
    seen, handler = _capture(
        {
            "as_of": "2026-11-05T00:00:00+00:00",
            "patients_total": 3,
            "encounters": {"planned": 1, "arrived": 0, "triaged": 0, "in_progress": 2, "finished": 4},
        }
    )
    result = _client(handler).get_home_summary()

    assert seen[0].method == "GET" and seen[0].url.path == "/dashboard/summary"
    assert result.patients_total == 3 and result.encounters.in_progress == 2


def test_lab_order_routes_use_the_patient_path():
    seen, handler = _capture({})
    client = _client(handler)
    for call in (
        lambda: client.list_lab_orders("p1", status="accepted"),
        lambda: client.get_lab_order("p1", "o1"),
        lambda: client.get_lab_order_requisition("p1", "o1"),
        lambda: client.place_lab_order("p1", {"catalog_items": []}),
    ):
        try:
            call()
        except Exception:  # empty bodies do not validate as these models; only the request is under test
            pass

    assert [(r.method, r.url.path) for r in seen] == [
        ("GET", "/patients/p1/lab-orders"),
        ("GET", "/patients/p1/lab-orders/o1"),
        ("GET", "/patients/p1/lab-orders/o1/requisition"),
        ("POST", "/patients/p1/lab-orders"),
    ]
    assert dict(seen[0].url.params) == {"status": "accepted"}
