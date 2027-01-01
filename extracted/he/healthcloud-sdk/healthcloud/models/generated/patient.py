from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Literal, Optional

from ...enums import MedicationFrequency
from ..base import ApiModel, JsonValue
from ..openapi_generated.patient.models.check_eligibility_request import (
    CheckEligibilityRequest as EligibilityRequest,
)
from ..openapi_generated.patient.models.mark_notifications_read_response import MarkNotificationsReadResponse
from ..openapi_generated.patient.models.update_phone_request import UpdatePhoneRequest
from ..openapi_generated.patient.models.verify_sms_request import VerifySmsRequest
from ..openapi_generated.patient.models.update_address_request import UpdateAddressRequest
from ..openapi_generated.patient.models.update_race_request import UpdateRaceRequest
from ..openapi_generated.patient.models.update_demographics_request import UpdateDemographicsRequest
from ..openapi_generated.patient.models.update_communication_consent_request import (
    UpdateCommunicationConsentRequest,
)
from ..openapi_generated.patient.models.communication_consent_response import CommunicationConsentResponse
from ..openapi_generated.patient.models.add_insurance_request import AddInsuranceRequest
from ..openapi_generated.patient.models.practice_appointment_response import PracticeAppointmentResponse
from ..openapi_generated.patient.models.practice_appointments_response import PracticeAppointmentsResponse
from ..openapi_generated.patient.models.practice_slots_response import PracticeSlotsResponse
from ..openapi_generated.patient.models.replace_insurance_request import ReplaceInsuranceRequest
from ..openapi_generated.patient.models.replace_insurance_response import ReplaceInsuranceResponse
from ..openapi_generated.patient.models.retire_insurance_request import RetireInsuranceRequest
from ..openapi_generated.patient.models.retire_insurance_response import RetireInsuranceResponse
from ..openapi_generated.patient.models.face_match_request import FaceMatchRequest
from ..openapi_generated.patient.models.create_encounter_request import CreateEncounterRequest
from ..openapi_generated.patient.models.init_health_record_import_response import (
    InitHealthRecordImportResponse,
)
from ..openapi_generated.patient.models.nearest_locations_response import NearestLocationsResponse
from ..openapi_generated.patient.models.questionnaire_item_input import (
    QuestionnaireItemInput as QuestionnaireItem,
)
from ..openapi_generated.patient.models.create_questionnaire_request import CreateQuestionnaireRequest
from ..openapi_generated.patient.models.create_questionnaire_response_item_request import (
    CreateQuestionnaireResponseItemRequest as QuestionnaireResponseItem,
)
from ..openapi_generated.patient.models.create_questionnaire_response_request import (
    CreateQuestionnaireResponseRequest as QuestionnaireResponseRequest,
)
from ..openapi_generated.patient.models.dosage import Dosage as MedicationDosage
from ..openapi_generated.patient.models.medication_readback import MedicationReadback as Medication
from ..openapi_generated.patient.models.list_medications_response import ListMedicationsResponse
from ..openapi_generated.patient.models.create_medication_request import CreateMedicationRequest
from ..openapi_generated.patient.models.update_medication_request import UpdateMedicationRequest
from ..openapi_generated.patient.models.submit_current_symptoms_screenings_current_symptoms_request import (
    SubmitCurrentSymptomsScreeningsCurrentSymptomsRequest as SubmitCurrentSymptomsRequest,
)
from ..openapi_generated.patient.models.submit_current_symptoms_api_v1_screenings_current_symptoms_response import (
    SubmitCurrentSymptomsApiV1ScreeningsCurrentSymptomsResponse as SubmitCurrentSymptomsResponse,
)
from ..openapi_generated.patient.models.submit_summary_request import SubmitSummaryRequest
from ..openapi_generated.patient.models.create_summary_response import (
    CreateSummaryResponse as SubmitSummaryResponse,
)
from ..openapi_generated.patient.models.care_team_response import CareTeamResponse
from ..openapi_generated.patient.models.list_patient_devices_response import ListPatientDevicesResponse
from ..openapi_generated.patient.models.patient_care_plan_response import PatientCarePlanResponse
from ..openapi_generated.patient.models.list_encounter_messages_response import ListEncounterMessagesResponse
from ..openapi_generated.patient.models.send_encounter_message_request import SendEncounterMessageRequest
from ..openapi_generated.patient.models.send_encounter_message_response import SendEncounterMessageResponse
from ..openapi_generated.patient.models.list_patient_care_plans_response import ListPatientCarePlansResponse
from .vitals import VitalsResponse


MedicationRoute = Literal[
    "oral", "intravenous", "intramuscular", "subcutaneous", "topical", "inhaled",
    "sublingual", "intranasal", "ophthalmic", "otic", "rectal", "transdermal", "other",
]
MedicationStatus = Literal["active", "on-hold", "completed", "stopped", "entered-in-error"]


@dataclass
class PatientName(ApiModel):
    first_name: str
    last_name: str
    use: Optional[str] = None
    prefix: Optional[str] = None
    middle_name: Optional[str] = None
    suffix: Optional[str] = None
    preferred_name: Optional[str] = None


@dataclass
class CommunicationPreference(ApiModel):
    language: str
    preferred: bool


@dataclass
class PatientAddress(ApiModel):
    type: Optional[str] = None
    street1: Optional[str] = None
    street2: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    zip_code: Optional[str] = None
    country: Optional[str] = None
    is_primary: Optional[bool] = None


@dataclass
class PatientPhone(ApiModel):
    type: Optional[str] = None
    number: Optional[str] = None
    extension: Optional[str] = None
    is_primary: Optional[bool] = None
    sms_enabled: Optional[bool] = None


@dataclass
class EmergencyContact(ApiModel):
    name: Optional[str] = None
    relationship: Optional[str] = None
    phone: Optional[str] = None


@dataclass
class PatientLink(ApiModel):
    type: Optional[str] = None
    url: Optional[str] = None


@dataclass
class Patient(ApiModel):
    patient_id: str
    fhir_id: str
    mrn: str
    name: PatientName
    date_of_birth: str
    gender: str
    sex_at_birth: str
    preferred_language: str
    communications: list[CommunicationPreference]
    email: str
    active: bool
    created_by: str
    created_date: str
    gender_identity: Optional[str] = None
    race: list[str] = field(default_factory=list)
    ethnicity: Optional[str] = None
    marital_status: Optional[str] = None
    nationality: Optional[str] = None
    addresses: list[PatientAddress] = field(default_factory=list)
    phones: list[PatientPhone] = field(default_factory=list)
    emergency_contacts: list[EmergencyContact] = field(default_factory=list)
    insurance: list[dict[str, Any]] = field(default_factory=list)
    preferred_pharmacy: Optional[dict[str, Any]] = None
    deceased: bool = False
    deceased_date: Optional[str] = None
    deceased_cause: Optional[str] = None
    managing_organization_id: Optional[str] = None
    links: list[PatientLink] = field(default_factory=list)
    photo_binary_id: Optional[str] = None
    #: Boolean feature/state flags for this patient, e.g. {"imported_vitals": True}.
    #: Empty dict if none are set.
    flags: dict[str, bool] = field(default_factory=dict)
    #: Arbitrary JSON-compatible metadata persisted on the FHIR Patient.
    attributes: dict[str, JsonValue] = field(default_factory=dict)
    #: Athena Health patient id, on an Athena-integrated tenant.
    athena_patient_id: Optional[str] = None
    #: OpenLoop (Healthie) patient id, on an OpenLoop-integrated tenant.
    openloop_patient_id: Optional[str] = None
    #: OpenLoop (Healthie) dietitian id assigned to this patient.
    openloop_dietitian_id: Optional[str] = None
    #: SteadyMD patient guid, on a SteadyMD-integrated tenant.
    steadymd_patient_guid: Optional[str] = None
    #: SteadyMD program guid this patient is enrolled in.
    steadymd_program_guid: Optional[str] = None


@dataclass
class PatientDashboardResponse(ApiModel):
    patient_id: str
    summary: dict[str, Any] = field(default_factory=dict)
    recent_encounters: list["Encounter"] = field(default_factory=list)
    active_medications: list["Medication"] = field(default_factory=list)
    upcoming_appointments: list[Any] = field(default_factory=list)
    latest_vitals: Optional[VitalsResponse] = None
    alerts: list[Any] = field(default_factory=list)


@dataclass
class PhoneUpdateResponse(ApiModel):
    """Response for ``POST /patients/phone`` (set_phone).

    FHIR + identity-provider + SMS OTP send always happen; the vendor ``*_phone_status``
    fields surface the best-effort mirror onto the linked Athena/OpenLoop/
    SteadyMD patient (``linked`` / ``failed`` / ``skipped_no_<vendor>``).
    """
    sms_otp_sent: bool
    athena_phone_status: Optional[str] = None
    openloop_phone_status: Optional[str] = None
    steadymd_phone_status: Optional[str] = None


@dataclass
class AddInsuranceResponse(ApiModel):
    """Response for ``POST /patients/insurance`` (add_insurance).

    The FHIR Coverage write is the durable half; ``coverages_created`` reports
    how many Coverage resources were created (1 on success). The vendor
    ``*_insurance_status`` / ``*_best_match`` fields surface the shared
    insurance_match_service outcome backend-side: the client never sends an
    ``insurance_package_id`` — the backend AI-matches the payer against the
    vendor's catalogue and submits the best match itself.

    ``athena_insurance_status`` is one of ``linked``, ``failed``, or
    ``skipped_no_match`` (and ``None`` on a non-Athena tenant). ``failed``
    means Athena rejected the submit; see ``athena_insurance_error``.
    ``openloop_insurance_status`` mirrors that against Healthie's plan
    catalogue, adding ``skipped_not_linked`` (patient not yet linked to a
    Healthie client). A tenant only ever has one EHR integration active, so
    at most one of the two is ever non-null.

    ``*_best_match`` carries the matched ``insurance_package_id`` (Athena) /
    plan id (OpenLoop) plus its display name, state, and insurance_type, for
    transparency; it is ``None`` when no match was found or the vendor leg
    was skipped.
    """
    coverages_created: Optional[int] = None
    patient_id: Optional[str] = None
    fhir_patient_id: Optional[str] = None
    athena_insurance_status: Optional[str] = None
    athena_insurance_error: Optional[str] = None
    athena_best_match: Optional[Dict[str, Any]] = None
    openloop_insurance_status: Optional[str] = None
    openloop_insurance_error: Optional[str] = None
    openloop_best_match: Optional[Dict[str, Any]] = None
    coverage_ids: Optional[list[str]] = None


@dataclass
class Insurance(ApiModel):
    id: Optional[str] = None
    status: Optional[Literal["active", "cancelled", "draft", "entered-in-error"]] = None
    change_pending: bool = False
    payer_name: Optional[str] = None
    member_id: Optional[str] = None
    priority: Optional[str] = None
    relationship: Optional[str] = None
    payer_id: Optional[str] = None


@dataclass
class ListInsurancesResponse(ApiModel):
    patient_id: Optional[str] = None
    insurances: list[Insurance] = field(default_factory=list)
    total: Optional[int] = None


@dataclass
class EligibilityResponse(ApiModel):
    """Response for ``POST /insurance/eligibility``.

    HealthCloud forwards the request verbatim to Stedi's EDI 270/271 service
    and relays whatever Stedi returns; no fixed HealthCloud schema exists for
    this endpoint.  Known top-level fields are typed here for convenience and
    the vendor-opaque remainder is preserved under ``raw`` per the documented
    ``JsonValue`` fallback in ``models/base.py``.
    """

    status: Optional[str] = None
    payer_id: Optional[str] = None
    member_id: Optional[str] = None
    error: Optional[str] = None
    raw: Optional[Dict[str, JsonValue]] = None


@dataclass
class FaceCompareRequest(ApiModel):
    """Request for ``POST /vision/face-compare`` (Rekognition, Bearer-gated)."""

    image_url_1: str
    image_url_2: str
    similarity_threshold: Optional[float] = None


@dataclass
class FaceCompareResponse(ApiModel):
    same_person: bool
    confidence: float
    similarity_threshold: float
    face_detected_in_image_1: bool
    face_detected_in_image_2: bool


@dataclass
class PhotoUploadRequest(ApiModel):
    data: str
    content_type: str


@dataclass
class PhotoUploadResponse(ApiModel):
    binary_id: str
    # Vendor-mirror outcomes surfaced by POST /patients/photo (all non-fatal:
    # FHIR is the durable store). Athena mirrors the photo onto the linked
    # patient chart; OpenLoop sets the patient's Healthie avatar
    # (updateUser.avatar_string); SteadyMD attaches a kind=selfie intake file
    # onto the patient's open episode (skipped_no_open_episode when there is
    # no open episode yet).
    athena_photo_status: Optional[str] = None
    openloop_photo_status: Optional[str] = None
    steadymd_photo_status: Optional[str] = None


@dataclass
class PhotoUploadUrlResponse(ApiModel):
    url: str
    key: str


@dataclass
class GetPhotoResponse(ApiModel):
    binary_id: str
    content_type: str
    data: str


@dataclass
class FaceMatchResponse(ApiModel):
    match: bool
    confidence: float
    similarity_threshold: float
    face_detected_in_selfie: bool


@dataclass
class IdentityDocumentRequest(ApiModel):
    document_data: str
    verify_against_demographics: Optional[bool] = None


@dataclass
class IdentityDocumentResponse(ApiModel):
    first_name: str
    last_name: str
    date_of_birth: str
    document_number: str
    verified: bool
    expiry_date: Optional[str] = None
    issuing_country: Optional[str] = None
    document_type: Optional[str] = None
    raw_fields: Optional[Dict[str, str]] = None
    demographics_match: Optional[Dict[str, bool]] = None
    # OCR-only response: persistence of the document happens via the optional
    # drivers_license block on register or via update_drivers_license().


@dataclass
class Encounter(ApiModel):
    encounter_id: str
    fhir_id: str
    status: str
    encounter_class: str
    patient_id: str
    type_code: Optional[str] = None
    type_display: Optional[str] = None
    service_type_code: Optional[str] = None
    service_type_display: Optional[str] = None
    priority_code: Optional[str] = None
    priority_display: Optional[str] = None
    participants: list[Any] = field(default_factory=list)
    appointment_id: Optional[str] = None
    period_start: Optional[str] = None
    period_end: Optional[str] = None
    reason_code: Optional[str] = None
    reason_display: Optional[str] = None
    diagnoses: list[Any] = field(default_factory=list)
    locations: list[Any] = field(default_factory=list)
    service_provider_id: Optional[str] = None
    service_provider_display: Optional[str] = None
    hospitalization: Optional[Any] = None
    length_minutes: Optional[int] = None
    created_by: Optional[str] = None
    created_date: Optional[str] = None
    #: Athena Health encounter id this encounter is linked to. Set by check-in
    #: (``check_encounter`` / ``check_in_encounter``) on an Athena-integrated tenant.
    athena_encounter_id: Optional[str] = None
    #: Athena Health appointment id the check-in was performed against.
    athena_appointment_id: Optional[str] = None
    #: OpenLoop (Healthie) encounter id this encounter is linked to, on an
    #: OpenLoop-integrated tenant.
    openloop_encounter_id: Optional[str] = None
    #: OpenLoop (Healthie) appointment id the check-in was performed against.
    openloop_appointment_id: Optional[str] = None
    #: SteadyMD episode guid this encounter is linked to, on a
    #: SteadyMD-integrated tenant.
    steadymd_episode_guid: Optional[str] = None
    #: SteadyMD consult guid the check-in was performed against.
    steadymd_consult_guid: Optional[str] = None


@dataclass
class ListEncountersResponse(ApiModel):
    encounters: list[Encounter]
    total: int


@dataclass
class CheckEncounterRequest(ApiModel):
    """Request body for ``check_encounter`` (POST /encounters/check)."""

    #: FHIR Patient resource ID.
    patient_id: str
    #: Optional raw conversation/summary text (symptoms, chief complaint,
    #: etc.) to write onto the resolved encounter's FHIR notes. Athena receives
    #: them later, through the provider's encounter EHR sync. Omit for
    #: unchanged (notes-free) behavior.
    notes: Optional[str] = None


@dataclass
class CheckEncounterResponse(ApiModel):
    """Response for ``check_encounter`` (POST /encounters/check).

    Always returned with HTTP 200, including when a vendor leg failed --
    read the ``*_encounter_status`` fields to determine the real outcome rather
    than relying on the status code. Athena is not called here: the encounter
    reaches Athena later, when a provider starts the encounter EHR sync
    (``ProviderClient.start_encounter_ehr_sync``). ``athena_encounter_id`` and
    ``athena_appointment_id`` are set once that sync has opened the Athena
    encounter.

    ``openloop_encounter_status`` is one of ``linked``, ``failed``, or
    ``skipped_no_openloop``. ``steadymd_encounter_status`` is one of
    ``linked``, ``failed``, or ``skipped_no_steadymd``. A given tenant only
    ever has one EHR integration active, so at most one of the three vendor
    legs is ever non-skipped on a given call -- all three are always present
    in the response so a client never has to guess which apply.
    """

    encounter: Encounter
    #: True when a new FHIR Encounter was created, false when an open one was reused.
    created: bool
    openloop_encounter_status: str
    steadymd_encounter_status: str
    athena_encounter_id: Optional[str] = None
    athena_appointment_id: Optional[str] = None
    openloop_encounter_id: Optional[str] = None
    openloop_appointment_id: Optional[str] = None
    openloop_encounter_error: Optional[str] = None
    steadymd_episode_guid: Optional[str] = None
    steadymd_consult_guid: Optional[str] = None
    steadymd_encounter_error: Optional[str] = None
    #: Present only when the request included ``notes``: 'linked' | 'failed'
    #: | 'skipped_no_notes'.
    notes_fhir_status: Optional[str] = None
    notes_fhir_error: Optional[str] = None


@dataclass
class CheckInEncounterRequest(ApiModel):
    """Request body for ``check_in_encounter`` (POST /encounters/{id}/check-in)."""

    #: EHR (e.g. Athena) appointment id to check the patient in against.
    appointment_id: str


@dataclass
class CheckInEncounterResponse(Encounter):
    """Response for ``check_in_encounter`` (POST /encounters/{id}/check-in):
    the checked-in Encounter."""


@dataclass
class GetLatestEncounterResponse(ApiModel):
    """Response for ``get_latest_encounter`` (GET /patients/{id}/encounters/latest)."""

    #: The patient's latest open encounter, or None when none is currently open.
    encounter: Optional[Encounter] = None


@dataclass
class QuestionnaireResponseCreated(ApiModel):
    """Response for ``submit_questionnaire_response``.

    The FHIR QuestionnaireResponse is always created (hence ``fhir_id``); the
    Athena note is additive and non-fatal, so its outcome is reported on its own
    field instead of failing the write.

    ``athena_questionnaire_status`` is one of:

    - ``linked`` -- the note was attached to the Athena encounter.
    - ``failed`` -- Athena rejected it; see ``athena_questionnaire_error``.
    - ``skipped_no_athena`` -- tenant is not Athena-integrated.
    - ``skipped_no_athena_encounter`` -- no Athena encounter is open for this
      patient yet; notes attach to one, which only exists after check-in
      (``check_encounter``).

    ``openloop_questionnaire_status`` is one of ``linked``, ``failed``,
    ``skipped_no_openloop``, ``skipped_no_openloop_encounter``, or
    ``skipped_no_openloop_patient``. ``steadymd_questionnaire_status`` is one
    of ``linked``, ``failed``, ``skipped_no_steadymd``, or
    ``skipped_no_steadymd_episode``. Each vendor note is additive and
    non-fatal; a given tenant only ever has one EHR integration active, so at
    most one vendor's fields are ever non-skipped.
    """

    fhir_id: str
    athena_questionnaire_status: Optional[str] = None
    athena_questionnaire_error: Optional[str] = None
    openloop_questionnaire_status: Optional[str] = None
    openloop_questionnaire_error: Optional[str] = None
    steadymd_questionnaire_status: Optional[str] = None
    steadymd_questionnaire_error: Optional[str] = None


@dataclass
class QuestionnaireResponseAnswer(ApiModel):
    value_boolean: Optional[bool] = None
    value_string: Optional[str] = None
    value_integer: Optional[int] = None


@dataclass
class MedicationUpdateResponse(ApiModel):
    updated: bool
    fhir_id: str


@dataclass
class NearestLocationsQuery(ApiModel):
    lat: Optional[float] = None
    lon: Optional[float] = None
    radius_km: Optional[float] = None
    type: Optional[str] = None
    location: Optional[str] = None

    def __post_init__(self) -> None:
        if (self.lat is None) != (self.lon is None):
            raise ValueError("lat and lon must be provided together")
        if not self.location and self.lat is None:
            raise ValueError("location or both lat and lon are required")


@dataclass
class LocationCoordinates(ApiModel):
    lat: float
    lng: float


@dataclass
class LocationGeometry(ApiModel):
    location: LocationCoordinates


@dataclass
class NearestLocation(ApiModel):
    place_id: str
    name: str
    vicinity: str
    types: list[str]
    geometry: LocationGeometry
    # Optional — not present in the real backend response despite the
    # original model declaring it required; crashed model parsing for every
    # call until fixed (verified live 2026-08-10).
    distance_km: Optional[float] = None
    rating: Optional[float] = None
    open_now: Optional[bool] = None
    phone: Optional[str] = None


ListNearestLocationsResponse = NearestLocationsResponse
PatientAlertsResponse = list[dict[str, JsonValue]]
