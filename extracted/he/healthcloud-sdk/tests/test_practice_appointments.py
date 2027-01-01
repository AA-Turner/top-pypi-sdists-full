"""Offline coverage for the practice appointment methods of the patient and provider clients."""

from __future__ import annotations

import json

import httpx

from healthcloud.clients.patient import PatientClient
from healthcloud.clients.provider import ProviderClient

APPOINTMENT = {
    "appointment_id": "a1",
    "practice_id": "prac-1",
    "status": "booked",
    "start": "2026-11-09T09:00:00-08:00",
    "end": "2026-11-09T09:30:00-08:00",
    "slot_id": "prac-1_1794243600",
}


def _client(cls, handler):
    client = cls("dev", tenant_id="healthcheck", access_token="synthetic-token")
    client.close()
    client._client = httpx.Client(transport=httpx.MockTransport(handler))
    return client


def _capture(body, status=200):
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(status, json=body)

    return seen, handler


def test_patient_slots_book_list_reschedule_cancel():
    seen, handler = _capture({"practice_id": "prac-1", "slots": []})
    _client(PatientClient, handler).list_practice_appointment_slots(from_="2026-11-09", to="2026-11-12")
    assert seen[0].method == "GET" and seen[0].url.path == "/practice-appointment-slots"
    assert dict(seen[0].url.params) == {"from": "2026-11-09", "to": "2026-11-12"}

    seen, handler = _capture({"appointment": APPOINTMENT}, 201)
    booked = _client(PatientClient, handler).book_practice_appointment("prac-1_1794243600", reason="rash")
    assert seen[0].method == "POST" and seen[0].url.path == "/practice-appointments"
    assert json.loads(seen[0].content) == {"slot_id": "prac-1_1794243600", "reason": "rash"}
    assert booked.appointment.appointment_id == "a1"

    seen, handler = _capture({"practice_id": "prac-1", "appointments": [APPOINTMENT], "total": 1})
    _client(PatientClient, handler).list_practice_appointments(status="booked")
    assert seen[0].url.path == "/practice-appointments" and dict(seen[0].url.params) == {"status": "booked"}

    seen, handler = _capture({"appointment": APPOINTMENT})
    _client(PatientClient, handler).reschedule_practice_appointment("a1", "prac-1_1794245400")
    assert seen[0].url.path == "/practice-appointments/a1/reschedule"
    assert json.loads(seen[0].content) == {"slot_id": "prac-1_1794245400"}

    seen, handler = _capture({"appointment": {**APPOINTMENT, "status": "cancelled"}})
    _client(PatientClient, handler).cancel_practice_appointment("a1")
    assert seen[0].method == "POST" and seen[0].url.path == "/practice-appointments/a1/cancel"


def test_practice_booking_and_reschedule_keep_the_display_zone():
    seen, handler = _capture({"appointment": APPOINTMENT})
    client = _client(PatientClient, handler)
    client.book_practice_appointment("slot-1", patient_time_zone="America/New_York")
    client.reschedule_practice_appointment("a1", "slot-2", patient_time_zone="America/Chicago")
    assert [json.loads(request.content) for request in seen] == [
        {"slot_id": "slot-1", "patient_time_zone": "America/New_York"},
        {"slot_id": "slot-2", "patient_time_zone": "America/Chicago"},
    ]


def test_provider_availability_and_invite():
    rules = {
        "timezone": "America/Los_Angeles",
        "slot_minutes": 30,
        "min_lead_hours": 2,
        "horizon_days": 14,
        "unavailable_dates": [],
        "windows": [{"day": "mon", "start": "09:00", "end": "12:00"}],
    }
    seen, handler = _capture({"practitioner_id": "prac-1", "availability": rules})
    result = _client(ProviderClient, handler).set_practice_availability("prac-1", rules)
    assert seen[0].method == "PUT" and seen[0].url.path == "/practitioners/prac-1/availability"
    assert json.loads(seen[0].content)["slot_minutes"] == 30
    assert result.availability.timezone == "America/Los_Angeles"

    seen, handler = _capture({"practitioner_id": "prac-1", "availability": None})
    assert _client(ProviderClient, handler).get_practice_availability("prac-1").availability is None

    seen, handler = _capture(
        {
            "practice_id": "prac-1",
            "invite_code": "abc",
            "expires_at": "2026-11-19T00:00:00Z",
            "registration_path": "/register?invite=abc",
        },
        201,
    )
    invite = _client(ProviderClient, handler).create_practice_invite(ttl_days=7)
    assert seen[0].url.path == "/practice/invites" and json.loads(seen[0].content) == {"ttl_days": 7}
    assert invite.invite_code == "abc"


def test_provider_lists_practice_appointments():
    body = {
        "practice_id": "prac-1",
        "appointments": [
            {
                "appointment_id": "a1",
                "patient_id": "pat-1",
                "status": "scheduled",
                "reason": "rash",
                "patient": {"patient_id": "pat-1", "first_name": "Ada"},
            }
        ],
        "total": 1,
    }
    seen, handler = _capture(body)
    result = _client(ProviderClient, handler).list_practice_appointments(
        start_date="2026-11-09", end_date="2026-11-30", status="booked", limit=50, patient_id="pat-1"
    )
    assert seen[0].method == "GET" and seen[0].url.path == "/practice/appointments"
    assert dict(seen[0].url.params) == {
        "start_date": "2026-11-09",
        "end_date": "2026-11-30",
        "status": "booked",
        "limit": "50",
        "patient_id": "pat-1",
    }
    assert result.practice_id == "prac-1" and result.total == 1

    seen, handler = _capture(body)
    _client(ProviderClient, handler).list_practice_appointments()
    assert seen[0].url.query == b""


TOKEN = {
    "app_id": "app",
    "channel_id": "hc-abc",
    "uid": 7,
    "rtc_token": "tok",
    "role": "provider",
    "ttl_seconds": 3600,
    "expires_at": "2026-12-01T00:00:00Z",
    "appointment_id": "a1",
}


def test_both_clients_join_a_video_call_by_appointment_id():
    seen, handler = _capture(TOKEN)
    provider = _client(ProviderClient, handler).create_appointment_telehealth_token("a1")
    assert (seen[0].method, seen[0].url.path) == ("POST", "/appointments/a1/telehealth/token")
    assert provider.channel_id == "hc-abc" and provider.appointment_id == "a1"

    seen, handler = _capture({**TOKEN, "role": "patient"})
    patient = _client(PatientClient, handler).create_appointment_telehealth_token("a/1")
    assert seen[0].url.raw_path.decode() == "/appointments/a%2F1/telehealth/token"
    assert patient.role == "patient"


def test_provider_lists_slots_books_for_a_patient_and_sends_an_invite_with_delivery():
    seen, handler = _capture(
        {
            "practice_id": "prac-1",
            "timezone": "America/Los_Angeles",
            "slots": [{"slot_id": "s1", "start": "a", "end": "b"}],
        }
    )
    slots = _client(ProviderClient, handler).list_practice_slots(from_="2026-12-01", to="2026-12-05")
    assert (seen[0].method, seen[0].url.path, dict(seen[0].url.params)) == (
        "GET",
        "/practice/slots",
        {"from": "2026-12-01", "to": "2026-12-05"},
    )
    assert slots.slots[0].slot_id == "s1"

    seen, handler = _capture({"appointment": APPOINTMENT}, 201)
    booked = _client(ProviderClient, handler).book_practice_appointment("pat-1", "s1", "follow-up")
    assert json.loads(seen[0].content) == {"patient_id": "pat-1", "slot_id": "s1", "reason": "follow-up"}
    assert booked.appointment["appointment_id"] == "a1"

    seen, handler = _capture(
        {
            "practice_id": "prac-1",
            "invite_code": "abc",
            "expires_at": "2026-12-10T00:00:00Z",
            "registration_path": "/register?invite=abc",
        },
        201,
    )
    _client(ProviderClient, handler).create_practice_invite(
        patient_name="Ada", email="a@b.co", site_url="https://dev-t.health.cloud"
    )
    assert json.loads(seen[0].content) == {
        "patient_name": "Ada",
        "email": "a@b.co",
        "site_url": "https://dev-t.health.cloud",
    }
