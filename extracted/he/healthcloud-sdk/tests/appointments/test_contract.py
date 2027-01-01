"""Offline SDK HTTP contracts plus the exact live fixture's failure cleanup."""

import json
import subprocess
import sys
import xml.etree.ElementTree as ET
from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx
import pytest

from healthcloud.clients.appointments import AppointmentsClient
from healthcloud.errors import HealthCloudHTTPError, HealthCloudNetworkError
from healthcloud.models.generated.appointments import BookAppointmentRequest, RescheduleAppointmentRequest
from healthcloud.models.openapi_generated.appointments.models.slot import Slot as GeneratedSlot

from .fixtures import FixtureConfig, load_config, owned_appointment

CONFIG = FixtureConfig(
    "owned-patient",
    "owned-practitioner",
    "owned-schedule",
    datetime(2030, 1, 1, 12, tzinfo=UTC),
    datetime(2030, 1, 1, 12, 30, tzinfo=UTC),
)


class Backend:
    """Stateful HTTP double; unexpected routes fail without network fallback."""

    def __init__(self):
        self.slot = None
        self.appointment = None
        self.cancelled_ids = []
        self.fault = None
        self.requests = []

    def request(self, request):
        self.requests.append(request)
        method, path = request.method, request.url.path
        if path == "/connect":
            assert "authorization" not in request.headers
            return httpx.Response(200, json={"status": "connected", "service": "appointments", "environment": "dev"})
        assert request.headers["authorization"] == "Bearer offline-token"
        body = json.loads(request.content) if request.content else None
        if method == "POST" and path == "/slots":
            assert body["schedule_id"] == CONFIG.schedule_id
            assert body["provider_id"] == CONFIG.provider_id
            assert datetime.fromisoformat(body["start"].replace("Z", "+00:00")) == CONFIG.start
            assert datetime.fromisoformat(body["end"].replace("Z", "+00:00")) == CONFIG.end
            assert body["status"] == "free"
            assert body["comment"].startswith("sdk-appointments-python-")
            self.slot = {**body, "slot_id": "owned-slot"}
            if self.fault and self.fault.startswith("malformed-create-"):
                # A bad create response points at an existing, unrelated booking.
                self.appointment = {
                    "appointment_id": "unrelated",
                    "patient_id": CONFIG.patient_id,
                    "slot_id": "owned-slot",
                    "status": "scheduled",
                }
                field = self.fault.removeprefix("malformed-create-")
                return httpx.Response(
                    201,
                    json={
                        **self.slot,
                        field: {
                            "provider_id": "unrelated-provider",
                            "status": "booked",
                            "start": (CONFIG.start + timedelta(hours=1)).isoformat(),
                        }[field],
                    },
                )
            return httpx.Response(201, json=self.slot)
        if method == "GET" and path == "/slots":
            assert dict(request.url.params) == {
                "provider_id": CONFIG.provider_id,
                "date_from": CONFIG.start.date().isoformat(),
                "date_to": CONFIG.end.date().isoformat(),
            }
            listed = self.slot
            if self.fault == "listed-internal-id":
                # The live API lists its own internal slot_id and returns the FHIR id as fhir_id.
                listed = {
                    **self.slot,
                    "slot_id": "internal-listed-id",
                    "fhir_id": self.slot["slot_id"],
                    "start": self.slot["start"].replace("Z", ""),
                }
            return httpx.Response(200, json={"slots": [listed] if self.slot["status"] == "free" else [], "total": 1})
        if method == "POST" and path == "/appointments/book":
            assert body == {"patient_id": CONFIG.patient_id, "slot_id": "owned-slot"}
            if self.fault == "conflict":
                return httpx.Response(409, json={"error": "Slot is not available (status: busy)"})
            self.appointment = {
                "appointment_id": "owned-appointment",
                "patient_id": CONFIG.patient_id,
                "slot_id": "owned-slot",
                "status": "scheduled",
            }
            self.slot["status"] = "booked"
            if self.fault == "lost-booking":
                raise httpx.ReadTimeout("simulated lost booking response")
            if self.fault == "wrong-booking":
                return httpx.Response(201, json={**self.appointment, "patient_id": "unrelated-patient"})
            return httpx.Response(201, json=self.appointment)
        if method == "GET" and path == f"/patients/{CONFIG.patient_id}/appointments":
            if self.fault == "read-outage":
                return httpx.Response(503, json={"error": "read unavailable"})
            status = request.url.params.get("status")
            assert status is None or status in {"booked", "cancelled", "fulfilled", "noshow"}
            # Include an unrelated booking: teardown must never cancel it.
            appointments = [
                {
                    "appointment_id": "unrelated",
                    "patient_id": CONFIG.patient_id,
                    "slot_id": "shared-slot",
                    "status": "scheduled",
                }
            ]
            if self.appointment:
                appointments.append(self.appointment)
            if status:
                public_status = {
                    "booked": "scheduled",
                    "cancelled": "cancelled",
                    "fulfilled": "completed",
                    "noshow": "no_show",
                }[status]
                appointments = [a for a in appointments if a["status"] == public_status]
            if self.fault == "missing-readback":
                self.fault = None
                appointments = []
            return httpx.Response(
                200, json={"patient_id": CONFIG.patient_id, "appointments": appointments, "total": len(appointments)}
            )
        if method == "POST" and path == "/appointments/owned-appointment/cancel":
            assert body is None
            self.cancelled_ids.append("owned-appointment")
            if self.fault == "cancel-fails":
                return httpx.Response(503, json={"error": "cancel unavailable"})
            self.appointment["status"] = "cancelled"
            self.slot["status"] = "free"
            return httpx.Response(200, json=self.appointment)
        if method == "POST" and path == "/appointments/owned-appointment/reschedule":
            assert body == {"slot_id": "target-slot"}
            return httpx.Response(409, json={"error": "Slot is not available (status: busy)"})
        raise AssertionError(f"Unexpected offline request: {method} {path}")


@pytest.fixture
def backend():
    return Backend()


@pytest.fixture
def client(backend):
    client = AppointmentsClient("dev", access_token="offline-token")
    client.close()
    client._client = httpx.Client(transport=httpx.MockTransport(backend.request))
    try:
        yield client
    finally:
        client.close()


def test_booking_key_zone_and_receipt_survive_model_serialization(client):
    sent = []

    def endpoint(request):
        sent.append(json.loads(request.content))
        return httpx.Response(
            201,
            json={
                "appointment_id": "original",
                "status": "scheduled",
                "reminders": {
                    "booking_id": "2424f00a-3a20-4ce7-9ed1-8bba4384af21",
                    "state": "queued",
                    "reason": "committed",
                },
            },
        )

    client._client.close()
    client._client = httpx.Client(transport=httpx.MockTransport(endpoint))
    request = BookAppointmentRequest(
        patient_id="p",
        slot_id="s",
        patient_time_zone="America/New_York",
        idempotency_key="bd59318a-d588-44b5-8fb0-f276f7b11b33",
    )
    first, replay = client.book(request), client.book(request)
    assert first.appointment_id == replay.appointment_id == "original"
    assert first.reminders == replay.reminders and first.reminders.state == "queued"
    assert sent[0]["patient_time_zone"] == "America/New_York"
    assert sent == [request.to_dict(), request.to_dict()]
    assert all(body["idempotency_key"] == "bd59318a-d588-44b5-8fb0-f276f7b11b33" for body in sent)


def test_malformed_optional_reminder_receipt_does_not_hide_the_booking(client):
    client._client.close()
    client._client = httpx.Client(
        transport=httpx.MockTransport(
            lambda request: httpx.Response(
                201, json={"appointment_id": "original", "status": "scheduled", "reminders": {"state": "sent"}}
            )
        )
    )
    booked = client.book(BookAppointmentRequest(patient_id="p", slot_id="s"))
    assert booked.appointment_id == "original" and booked.reminders is None


@pytest.fixture
def appointment(client, backend, tmp_path):
    with owned_appointment(client, CONFIG, tmp_path / "owned.json") as fixture:
        yield fixture
    assert backend.appointment["status"] == "cancelled"
    assert backend.cancelled_ids == ["owned-appointment"]


def test_booking_cancellation_contract(appointment):
    appointment.book()
    appointment.assert_state("scheduled")
    appointment.cancel()
    appointment.assert_state("cancelled")
    appointment.assert_available()


def test_slot_is_found_by_fhir_id_when_the_list_uses_an_internal_slot_id(client, backend, tmp_path):
    backend.fault = "listed-internal-id"
    with owned_appointment(client, CONFIG, tmp_path / "owned.json") as fixture:
        listed = client.list_slots(
            provider_id=CONFIG.provider_id,
            date_from=CONFIG.start.date().isoformat(),
            date_to=CONFIG.end.date().isoformat(),
        )
        decoded = GeneratedSlot.from_dict(listed.slots[0].to_dict())
        assert decoded.slot_id != fixture.slot_id
        assert decoded.fhir_id == fixture.slot_id
        fixture.assert_available()
        fixture.book()
        fixture.cancel()


def test_native_fixture_cancels_when_body_leaves_booking(appointment):
    appointment.book()
    appointment.assert_state("scheduled")
    # pytest's yield fixture, not this test body, performs the cancellation.


@pytest.mark.parametrize("field", ["provider_id", "status", "start"])
def test_malformed_create_response_never_cancels_existing_booking(client, backend, tmp_path, field):
    backend.fault = "malformed-create-" + field
    journal = tmp_path / "owned.json"
    with pytest.raises(AssertionError):
        with owned_appointment(client, CONFIG, journal):
            pytest.fail("Malformed creation response must fail fixture setup")
    assert backend.cancelled_ids == []
    assert backend.appointment["status"] == "scheduled"
    assert not any("/patients/" in str(request.url) for request in backend.requests)
    record = json.loads(journal.read_text())
    assert record["slot_id"] == "owned-slot"
    assert "Ownership unverified" in record["cleanup"]


@pytest.mark.parametrize(
    "fault, error",
    [
        ("lost-booking", HealthCloudNetworkError),
        ("wrong-booking", AssertionError),
        ("missing-readback", AssertionError),
        ("conflict", HealthCloudHTTPError),
    ],
)
def test_failure_reconciles_only_owned_booking(client, backend, tmp_path, fault, error):
    journal = tmp_path / "owned.json"
    with pytest.raises(error):
        with owned_appointment(client, CONFIG, journal) as fixture:
            backend.fault = fault
            fixture.book()
            fixture.assert_state("scheduled")
    assert backend.slot["status"] == "free"
    assert backend.cancelled_ids == ([] if fault == "conflict" else ["owned-appointment"])
    assert "resources retained" in json.loads(journal.read_text())["cleanup"]


@pytest.mark.parametrize("fault", ["cancel-fails", "read-outage"])
def test_cleanup_failure_is_an_error_with_reconciliation_artifact(client, backend, tmp_path, fault):
    journal = tmp_path / "owned.json"
    with pytest.raises(HealthCloudHTTPError):
        with owned_appointment(client, CONFIG, journal) as fixture:
            fixture.book()
            backend.fault = fault
    assert backend.cancelled_ids == ["owned-appointment"]
    record = json.loads(journal.read_text())
    assert record["appointment_id"] == "owned-appointment"
    assert record["slot_id"] == "owned-slot"
    assert record["cleanup"].startswith("FAILED")


def test_retained_connect_and_reschedule_error_contract(client):
    assert client.connect()["status"] == "connected"
    with pytest.raises(HealthCloudHTTPError) as error:
        client.reschedule("owned-appointment", RescheduleAppointmentRequest(slot_id="target-slot"))
    assert error.value.status_code == 409
    assert error.value.parsed_body == {"status": 409}


def config_environment():
    return {
        "HC_APPOINTMENTS_ACCESS_TOKEN": "offline-token",
        "HC_APPOINTMENTS_PYTHON_FIXTURE": json.dumps(
            {
                "owned": True,
                "tenant_mode": "fhir-only",
                "patient_id": CONFIG.patient_id,
                "provider_id": CONFIG.provider_id,
                "schedule_id": CONFIG.schedule_id,
                "start": CONFIG.start.isoformat(),
                "end": CONFIG.end.isoformat(),
            }
        ),
    }


def test_explicit_config_accepts_only_owned_future_fixture():
    assert load_config(config_environment(), now=CONFIG.start - timedelta(days=1)) == CONFIG


@pytest.mark.parametrize(
    "field, value",
    [
        ("owned", False),
        ("tenant_mode", "athena"),
        ("patient_id", ""),
        ("provider_id", CONFIG.patient_id),
        ("schedule_id", ""),
        ("start", "bad-date"),
        ("end", CONFIG.start.isoformat()),
    ],
)
def test_missing_or_unsafe_config_fails_before_writes(field, value):
    env = config_environment()
    raw = json.loads(env["HC_APPOINTMENTS_PYTHON_FIXTURE"])
    raw[field] = value
    env["HC_APPOINTMENTS_PYTHON_FIXTURE"] = json.dumps(raw)
    with pytest.raises(ValueError):
        load_config(env, now=CONFIG.start - timedelta(days=1))


def test_missing_token_fails_before_fixture_config():
    with pytest.raises(ValueError, match="ACCESS_TOKEN"):
        load_config({})


def test_unconfigured_native_entrypoint_fails_and_writes_junit(tmp_path, child_env):
    root = Path(__file__).resolve().parents[4]
    result = subprocess.run(
        [sys.executable, str(root / "integration-tests/python/appointments_integration.py")],
        env=child_env(HC_INTEGRATION_REPORT_DIR=str(tmp_path), PYTEST_DISABLE_PLUGIN_AUTOLOAD="1"),
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 1, result.stdout + result.stderr
    suite = ET.parse(tmp_path / "junit.xml").getroot().find("testsuite")
    assert int(suite.attrib["errors"]) == 1
    assert int(suite.attrib["skipped"]) == 0


@pytest.mark.parametrize("failure", ["malformed-config", "transport"])
def test_native_failure_diagnostics_do_not_expose_token(tmp_path, failure, child_env):
    """Use only a synthetic marker and a transport that cannot reach the network."""
    marker = "SYNTHETIC-NOT-A-CREDENTIAL-REPORT-TEST"
    root = Path(__file__).resolve().parents[4]
    env = {
        "HC_INTEGRATION_REPORT_DIR": str(tmp_path),
        "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
        "HC_APPOINTMENTS_ACCESS_TOKEN": marker,
        "HC_APPOINTMENTS_PYTHON_FIXTURE": "invalid-json",
    }
    expected_error = "must contain fixture JSON"
    if failure == "transport":
        raw = json.loads(config_environment()["HC_APPOINTMENTS_PYTHON_FIXTURE"])
        start = datetime.now(UTC) + timedelta(days=1)
        raw.update(start=start.isoformat(), end=(start + timedelta(minutes=30)).isoformat())
        env["HC_APPOINTMENTS_PYTHON_FIXTURE"] = json.dumps(raw)
        plugin = tmp_path / "appointments_transport_failure.py"
        plugin.write_text(
            "import httpx\n"
            "def pytest_configure(config):\n"
            "    def fail_request(self, method, url, **kwargs):\n"
            "        request = httpx.Request(method, url, headers=kwargs.get('headers'))\n"
            "        raise httpx.ReadTimeout('synthetic transport failure', request=request)\n"
            "    httpx.Client.request = fail_request\n",
            encoding="utf-8",
        )
        env.update(PYTHONPATH=str(tmp_path), PYTEST_PLUGINS="appointments_transport_failure")
        expected_error = "Request timed out"
    result = subprocess.run(
        [sys.executable, str(root / "integration-tests/python/appointments_integration.py")],
        env=child_env(**env),
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 1
    diagnostics = result.stdout + result.stderr + (tmp_path / "junit.xml").read_text()
    assert marker not in diagnostics
    assert expected_error in diagnostics
    suite = ET.parse(tmp_path / "junit.xml").getroot().find("testsuite")
    assert int(suite.attrib["errors"]) == 1
    assert int(suite.attrib["skipped"]) == 0
