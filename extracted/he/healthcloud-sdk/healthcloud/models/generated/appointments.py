from __future__ import annotations
from typing import Any, Optional

from dataclasses import dataclass, field

from pydantic import ValidationError

from ..base import ApiModel
from ..openapi_generated.appointments.models.create_slot_request import CreateSlotRequest
from ..openapi_generated.appointments.models.book_appointment_request import BookAppointmentRequest
from ..openapi_generated.appointments.models.producer_receipt import ProducerReceipt
from ..openapi_generated.appointments.models.reschedule_appointment_request import RescheduleAppointmentRequest


@dataclass
class Slot(ApiModel):
    slot_id: str
    provider_id: str
    start: str
    end: str
    status: str
    schedule_id: Optional[str] = None
    specialty_code: Optional[str] = None
    provider_name: Optional[str] = None
    location: Optional[str] = None
    # The FHIR Slot id — this, not slot_id, is what the appointments API
    # expects in BookAppointmentRequest.slot_id / RescheduleAppointmentRequest.slot_id.
    fhir_id: Optional[str] = None
    # OpenLoop (Healthie) appointment id backing this slot. Always present for
    # slots sourced from OpenLoop. Absent for FHIR-native slots.
    openloop_appointment_id: Optional[str] = None
    # SteadyMD clinician guid this availability block belongs to. Always
    # present for slots sourced from SteadyMD, which has no per-slot vendor
    # id -- booking instead echoes back this clinician guid together with
    # start (see BookAppointmentRequest.steadymd_clinician_guid).
    steadymd_clinician_guid: Optional[str] = None


@dataclass
class ListSlotsResponse(ApiModel):
    slots: list[Slot] = field(default_factory=list)
    total: int = 0


@dataclass
class CreateSlotResponse(ApiModel):
    slot_id: Optional[str] = None
    provider_id: Optional[str] = None
    start: Optional[str] = None
    end: Optional[str] = None
    status: Optional[str] = None
    specialty_code: Optional[str] = None
    provider_name: Optional[str] = None
    location: Optional[str] = None


@dataclass
class Appointment(ApiModel):
    appointment_id: str
    patient_id: Optional[str] = None
    slot_id: Optional[str] = None
    slot_ids: list[str] = field(default_factory=list)
    start: str = ""
    end: str = ""
    status: str = "scheduled"
    provider_id: Optional[str] = None
    specialty_code: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    fhir_id: Optional[str] = None
    cancellation_reason: Optional[str] = None
    # OpenLoop (Healthie) appointment id, when the appointment was booked via OpenLoop.
    openloop_appointment_id: Optional[str] = None
    # SteadyMD consult guid, when the appointment was booked via SteadyMD.
    steadymd_consult_guid: Optional[str] = None
    # Provider-app join link for this appointment's video visit, present only
    # in the response of `book` when booked as a telehealth appointment type.
    # To retrieve it again later, use `get_telehealth_link` — it is not
    # returned by `list_patient_appointments`/`cancel`/`reschedule`.
    telehealth_link: Optional[str] = None
    reminders: ProducerReceipt | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> Appointment | None:
        if data and data.get("reminders") is not None:
            data = data.copy()
            try:
                data["reminders"] = ProducerReceipt.model_validate(data["reminders"])
            except ValidationError:
                # Optional reminder metadata cannot turn an accepted booking into an SDK error.
                del data["reminders"]
        return super().from_dict(data)


@dataclass
class GetTelehealthLinkResponse(ApiModel):
    telehealth_link: str


@dataclass
class ListPatientAppointmentsResponse(ApiModel):
    patient_id: str
    appointments: list[Appointment] = field(default_factory=list)
    total: int = 0
