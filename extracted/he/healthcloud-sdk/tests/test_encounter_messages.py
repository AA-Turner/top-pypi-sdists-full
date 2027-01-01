"""Offline coverage for the encounter message methods of the patient and provider clients."""

from __future__ import annotations

import json

import httpx

from healthcloud.clients.patient import PatientClient
from healthcloud.clients.provider import ProviderClient

MESSAGE = {
    "message_id": "m1",
    "encounter_id": "e1",
    "sender": "patient",
    "sender_display": None,
    "text": "Hello",
    "sent_at": "2026-11-29T06:13:56Z",
}


def _wire(client, body, status=200):
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(status, json=body)

    client.close()
    client._client = httpx.Client(transport=httpx.MockTransport(handler))
    return seen


def test_the_provider_reads_a_thread_and_sends_a_message():
    client = ProviderClient("dev", tenant_id="healthcheck", access_token="t")
    seen = _wire(client, {"encounter_id": "e1", "messages": [MESSAGE], "total": 1, "can_send": True})
    thread = client.list_encounter_messages("e1")
    assert seen[0].method == "GET" and seen[0].url.path == "/encounters/e1/messages"
    assert thread.total == 1 and thread.messages[0].text == "Hello" and thread.can_send is True
    sent = _wire(
        client,
        {
            "message": {**MESSAGE, "sender": "provider"},
            "created": True,
            "recipient_notified": True,
            "email_alert": "sent",
            "sms_alert": "skipped",
        },
        201,
    )
    result = client.send_encounter_message(
        "e1", {"text": "Please rest.", "idempotency_key": "7d2a1b4e-1c0f-4c64-9a53-1b7d6f2f8a10"}
    )
    assert sent[0].method == "POST" and sent[0].url.path == "/encounters/e1/messages"
    assert json.loads(sent[0].content) == {
        "text": "Please rest.",
        "idempotency_key": "7d2a1b4e-1c0f-4c64-9a53-1b7d6f2f8a10",
    }
    assert result.created is True and result.email_alert == "sent" and result.sms_alert == "skipped"


def test_the_patient_reads_a_thread_and_sends_a_message():
    client = PatientClient("dev", tenant_id="healthcheck", access_token="t")
    seen = _wire(client, {"encounter_id": "e1", "messages": [MESSAGE], "total": 1, "can_send": False})
    thread = client.list_encounter_messages("e1")
    assert seen[0].url.path == "/encounters/e1/messages" and thread.can_send is False
    sent = _wire(client, {"message": MESSAGE, "created": True, "recipient_notified": False}, 201)
    result = client.send_encounter_message("e1", {"text": "Hello"})
    assert json.loads(sent[0].content) == {"text": "Hello"}
    assert result.message.sender == "patient" and result.email_alert == "skipped"
