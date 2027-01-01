from __future__ import annotations

from ..config import Environment
from ..models.generated.appointments import (
    Appointment,
    BookAppointmentRequest,
    CreateSlotRequest,
    CreateSlotResponse,
    GetTelehealthLinkResponse,
    ListPatientAppointmentsResponse,
    ListSlotsResponse,
    RescheduleAppointmentRequest,
)
from .base import TypedClient


class AppointmentsClient(TypedClient):
    def __init__(
        self,
        environment: Environment,
        access_token: str | None = None,
        timeout: float = 30.0,
        *,
        base_url_override: str | None = None,
    ):
        super().__init__(environment, "appointments", access_token, timeout, base_url_override=base_url_override)

    def connect(self) -> dict:
        """Health-check — GET /connect (no auth)."""
        return self.get("/connect", auth=False)

    # ─── Slots ───────────────────────────────────────────────────

    def list_slots(
        self,
        provider_id: str | None = None,
        specialty_code: str | None = None,
        date_from: str | None = None,
        date_to: str | None = None,
    ) -> ListSlotsResponse:
        """List the bookable slots of the signed-in patient's practice (their own practice, else the tenant's
        default practice): future slots only, up to 1000, computed from the practice's availability.

        Patient tokens only for FHIR tenants (other callers get 403). ``provider_id`` and ``specialty_code`` are
        ignored. Book with the returned ``slot_id``. GET /slots
        """
        params = {}
        if provider_id:
            params["provider_id"] = provider_id
        if specialty_code:
            params["specialty_code"] = specialty_code
        if date_from:
            params["date_from"] = date_from
        if date_to:
            params["date_to"] = date_to
        return self.model(ListSlotsResponse, self.get("/slots", params=params))

    def create_slot(self, request: CreateSlotRequest) -> CreateSlotResponse:
        return self.model(
            CreateSlotResponse,
            self.post("/slots", json=request.model_dump(mode="json", by_alias=True, exclude_none=True)),
        )

    # ─── Appointments ─────────────────────────────────────────────

    def book(self, request: BookAppointmentRequest) -> Appointment:
        """Book once per caller-created idempotency_key; reuse the key on retries.

        Completed results are replayable for at least 24 hours. A changed
        intent needs a new key. This method never generates or replaces keys.
        """
        return self.model(Appointment, self.post("/appointments/book", json=request.to_dict()))

    def cancel(self, appointment_id: str) -> Appointment:
        return self.model(Appointment, self.post(f"/appointments/{appointment_id}/cancel"))

    def reschedule(self, appointment_id: str, request: RescheduleAppointmentRequest) -> Appointment:
        return self.model(Appointment, self.post(f"/appointments/{appointment_id}/reschedule", json=request.to_dict()))

    def get_telehealth_link(self, appointment_id: str) -> GetTelehealthLinkResponse:
        """Read the telehealth join link of an appointment (GET /appointments/{id}/telehealth-link)."""
        return self.model(GetTelehealthLinkResponse, self.get(f"/appointments/{appointment_id}/telehealth-link"))

    # ─── Patient Appointments ─────────────────────────────────────

    def list_patient_appointments(self, patient_id: str, status: str | None = None) -> ListPatientAppointmentsResponse:
        params = {}
        if status:
            params["status"] = status
        return self.model(
            ListPatientAppointmentsResponse,
            self.get(f"/patients/{patient_id}/appointments", params=params),
        )
