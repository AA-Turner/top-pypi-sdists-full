"""Owned FHIR fixtures, using only the pinned appointments contract.

No account registration, shared DEV inventory, or undocumented delete endpoints.
Assertions are ordinary pytest assertions; the journal is only an operator artifact.
"""

import json
import re
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from healthcloud.models.generated.appointments import BookAppointmentRequest, CreateSlotRequest


def _instant(value):
    """Parse an API timestamp; the slot list omits the offset, so treat a naive value as UTC."""
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)


@dataclass(frozen=True)
class FixtureConfig:
    patient_id: str
    provider_id: str
    schedule_id: str
    start: datetime
    end: datetime


def load_config(environ, *, now=None):
    """Validate all prerequisites before constructing a client or making writes."""
    # pytest must not render the credential-bearing environment as an argument.
    __tracebackhide__ = True
    if environ.get("HC_APPOINTMENTS_ACCESS_TOKEN", "").strip() == "":
        raise ValueError("HC_APPOINTMENTS_ACCESS_TOKEN is required")
    try:
        raw = json.loads(environ.get("HC_APPOINTMENTS_PYTHON_FIXTURE", ""))
    except ValueError, TypeError:
        raise ValueError("HC_APPOINTMENTS_PYTHON_FIXTURE must contain fixture JSON") from None
    if not isinstance(raw, dict) or raw.get("owned") is not True or raw.get("tenant_mode") != "fhir-only":
        raise ValueError("Fixture must explicitly declare owned=true and tenant_mode=fhir-only")
    for key in ("patient_id", "provider_id", "schedule_id"):
        if not isinstance(raw.get(key), str) or not re.fullmatch(r"[A-Za-z0-9.-]{1,64}", raw[key]):
            raise ValueError(f"Fixture {key} must be a FHIR resource ID")
    if raw["patient_id"] == raw["provider_id"]:
        raise ValueError("Use a dedicated Practitioner ID, not the patient ID")
    try:
        start = datetime.fromisoformat(raw["start"].replace("Z", "+00:00"))
        end = datetime.fromisoformat(raw["end"].replace("Z", "+00:00"))
        if start.tzinfo is None or end.tzinfo is None or not end > start > (now or datetime.now(UTC)):
            raise ValueError()
    except KeyError, TypeError, AttributeError, ValueError:
        raise ValueError("Fixture requires future timezone-aware start/end, with end after start") from None
    return FixtureConfig(
        *(raw[k] for k in ("patient_id", "provider_id", "schedule_id")), start.astimezone(UTC), end.astimezone(UTC)
    )


class OwnedAppointment:
    def __init__(self, client, config, journal: Path):
        self.client, self.config, self.journal = client, config, journal
        self.slot_id = None
        self.appointment_id = None
        self.ownership_verified = False
        self.record = {
            "owner": f"sdk-appointments-python-{uuid4()}",
            "patient_id": config.patient_id,
            "provider_id": config.provider_id,
            "schedule_id": config.schedule_id,
            "start": config.start.isoformat(),
            "end": config.end.isoformat(),
            "limitation": "No slot or appointment delete API; operator must retire retained resources.",
        }

    def save(self, **values):
        self.record.update(values)
        self.journal.parent.mkdir(parents=True, exist_ok=True)
        self.journal.write_text(json.dumps(self.record, indent=2) + "\n", encoding="utf-8")

    def create(self):
        c = self.config
        self.save(slot_creation="attempting; a lost response can leave an unidentified slot")
        slot = self.client.create_slot(
            CreateSlotRequest(
                schedule_id=c.schedule_id,
                provider_id=c.provider_id,
                start=c.start,
                end=c.end,
                status="free",
                comment=self.record["owner"],
            )
        )
        self.slot_id = slot.slot_id
        self.save(slot_id=self.slot_id, slot_creation="returned")
        assert self.slot_id, "create_slot must return slot_id"
        assert slot.provider_id == c.provider_id
        assert slot.status == "free"
        assert datetime.fromisoformat(slot.start.replace("Z", "+00:00")) == c.start
        assert datetime.fromisoformat(slot.end.replace("Z", "+00:00")) == c.end
        self.assert_available()
        self.ownership_verified = True
        self.save(ownership="verified create response and slot readback")

    def assert_available(self):
        c = self.config
        # FHIR listing exposes the bookable resource ID as fhir_id; create_slot
        # returns that ID as slot_id. Match the exact resource this fixture owns.
        raw = self.client.get(
            "/slots",
            params={
                "provider_id": c.provider_id,
                "date_from": c.start.date().isoformat(),
                "date_to": c.end.date().isoformat(),
            },
        )
        matches = [s for s in raw["slots"] if self.slot_id in (s.get("fhir_id"), s.get("slot_id"))]
        assert len(matches) == 1, "Owned slot must be discoverable exactly once"
        slot = matches[0]
        assert slot["provider_id"] == c.provider_id
        assert slot["status"] == "free"
        assert _instant(slot["start"]) == c.start
        assert _instant(slot["end"]) == c.end
        assert not any(
            (
                slot.get("openloop_appointment_id"),
                slot.get("steadymd_clinician_guid"),
            )
        ), "Pilot requires a FHIR-only tenant"

    def book(self):
        self.save(booking="attempting")
        booked = self.client.book(
            BookAppointmentRequest(
                patient_id=self.config.patient_id,
                slot_id=self.slot_id,
            )
        )
        # Never cancel an unrelated ID from a malformed response.
        assert booked.patient_id == self.config.patient_id
        assert booked.slot_id == self.slot_id
        self.appointment_id = booked.appointment_id
        self.save(appointment_id=self.appointment_id, booking="returned")
        assert self.appointment_id
        assert booked.status == "scheduled"
        return booked

    def assert_state(self, status):
        # The query uses FHIR values (e.g. booked); DTO statuses use scheduled.
        # Read unfiltered and assert the public DTO state instead of mixing enums.
        result = self.client.list_patient_appointments(self.config.patient_id)
        assert result.patient_id == self.config.patient_id
        matches = [a for a in result.appointments if a.appointment_id == self.appointment_id]
        assert len(matches) == 1, f"Owned appointment must be listed as {status}"
        appointment = matches[0]
        assert appointment.patient_id == self.config.patient_id
        assert appointment.slot_id == self.slot_id
        assert appointment.status == status

    def cancel(self):
        cancelled = self.client.cancel(self.appointment_id)
        assert cancelled.appointment_id == self.appointment_id
        assert cancelled.patient_id == self.config.patient_id
        assert cancelled.slot_id == self.slot_id
        assert cancelled.status == "cancelled"

    def cleanup(self):
        if not self.ownership_verified:
            self.save(cleanup="Ownership unverified; operator reconciliation required; no cancellation attempted")
            return
        try:
            # Reconcile after a lost/malformed booking response, scoped to this new slot.
            try:
                appointments = self.client.list_patient_appointments(self.config.patient_id).appointments
            except Exception:
                # A read outage must not prevent cancellation of a known owned booking.
                if self.appointment_id:
                    self.cancel()
                raise
            owned = {
                a.appointment_id: a
                for a in appointments
                if a.patient_id == self.config.patient_id and a.slot_id == self.slot_id
            }
            ids = set(owned)
            if self.appointment_id:
                ids.add(self.appointment_id)
            self.save(appointment_ids=sorted(ids), cleanup="cancelling owned appointments")
            for appointment_id in ids:
                self.appointment_id = appointment_id
                if appointment_id not in owned or owned[appointment_id].status != "cancelled":
                    self.cancel()
                self.assert_state("cancelled")
            self.assert_available()
            self.save(cleanup="cancelled and slot free; resources retained (no delete API)")
        except Exception:
            self.save(cleanup="FAILED; operator reconciliation required before reuse")
            raise


@contextmanager
def owned_appointment(client, config, journal):
    fixture = OwnedAppointment(client, config, journal)
    try:
        fixture.create()
        yield fixture
    finally:
        fixture.cleanup()
