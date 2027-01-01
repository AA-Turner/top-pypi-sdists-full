from __future__ import annotations

import base64
import re
from typing import Any, Literal
from urllib.parse import quote
from uuid import UUID

from ..config import Environment
from ..models.base import JsonValue
from ..models.generated.auth import (
    VerifyOtpResponse,
)
from ..models.generated.common import FhirIdResponse, ProfileUpdateResponse
from ..models.generated.patient import (
    AddInsuranceRequest,
    AddInsuranceResponse,
    CareTeamResponse,
    CheckEncounterRequest,
    CheckEncounterResponse,
    CheckInEncounterRequest,
    CheckInEncounterResponse,
    CommunicationConsentResponse,
    CreateEncounterRequest,
    CreateMedicationRequest,
    CreateQuestionnaireRequest,
    Encounter,
    FaceCompareRequest,
    FaceCompareResponse,
    FaceMatchRequest,
    FaceMatchResponse,
    GetLatestEncounterResponse,
    GetPhotoResponse,
    IdentityDocumentRequest,
    IdentityDocumentResponse,
    InitHealthRecordImportResponse,
    ListEncounterMessagesResponse,
    ListEncountersResponse,
    ListInsurancesResponse,
    ListMedicationsResponse,
    ListPatientCarePlansResponse,
    ListPatientDevicesResponse,
    MarkNotificationsReadResponse,
    Medication,
    MedicationUpdateResponse,
    NearestLocationsQuery,
    NearestLocationsResponse,
    PatientAlertsResponse,
    PatientCarePlanResponse,
    PatientDashboardResponse,
    PhoneUpdateResponse,
    PhotoUploadRequest,
    PhotoUploadResponse,
    PhotoUploadUrlResponse,
    PracticeAppointmentResponse,
    PracticeAppointmentsResponse,
    PracticeSlotsResponse,
    QuestionnaireResponseCreated,
    QuestionnaireResponseRequest,
    ReplaceInsuranceRequest,
    ReplaceInsuranceResponse,
    RetireInsuranceRequest,
    RetireInsuranceResponse,
    SendEncounterMessageRequest,
    SendEncounterMessageResponse,
    SubmitCurrentSymptomsRequest,
    SubmitCurrentSymptomsResponse,
    SubmitSummaryRequest,
    SubmitSummaryResponse,
    UpdateAddressRequest,
    UpdateCommunicationConsentRequest,
    UpdateDemographicsRequest,
    UpdateMedicationRequest,
    UpdatePhoneRequest,
    UpdateRaceRequest,
    VerifySmsRequest,
)
from ..models.openapi_generated.patient.models.add_notification_request import AddNotificationRequest
from ..models.openapi_generated.patient.models.add_notification_response import AddNotificationResponse
from ..models.openapi_generated.patient.models.add_patient_intake_request import AddPatientIntakeRequest
from ..models.openapi_generated.patient.models.add_patient_intake_response import AddPatientIntakeResponse
from ..models.openapi_generated.patient.models.apply_patient_flags_request import ApplyPatientFlagsRequest
from ..models.openapi_generated.patient.models.booked_symptoms_operation_receipt import BookedSymptomsOperationReceipt
from ..models.openapi_generated.patient.models.cancel_test_order_response import CancelTestOrderResponse
from ..models.openapi_generated.patient.models.check_eligibility_request import CheckEligibilityRequest
from ..models.openapi_generated.patient.models.check_eligibility_response import CheckEligibilityResponse
from ..models.openapi_generated.patient.models.check_insurance_benefits_request import CheckInsuranceBenefitsRequest
from ..models.openapi_generated.patient.models.check_insurance_benefits_response import CheckInsuranceBenefitsResponse
from ..models.openapi_generated.patient.models.check_insurance_network_request import CheckInsuranceNetworkRequest
from ..models.openapi_generated.patient.models.check_insurance_network_response import CheckInsuranceNetworkResponse
from ..models.openapi_generated.patient.models.create_delivery_order_request import CreateDeliveryOrderRequest
from ..models.openapi_generated.patient.models.delete_device_response import DeleteDeviceResponse
from ..models.openapi_generated.patient.models.delivery_order import DeliveryOrder
from ..models.openapi_generated.patient.models.device_registration_request import DeviceRegistrationRequest
from ..models.openapi_generated.patient.models.encounter_clinical_state import EncounterClinicalState
from ..models.openapi_generated.patient.models.encounter_operation_response import EncounterOperationResponse
from ..models.openapi_generated.patient.models.flag_operation_receipt import FlagOperationReceipt
from ..models.openapi_generated.patient.models.get_default_provider_response import GetDefaultProviderResponse
from ..models.openapi_generated.patient.models.get_patient_response import GetPatientResponse
from ..models.openapi_generated.patient.models.get_test_order_response import GetTestOrderResponse
from ..models.openapi_generated.patient.models.intake_operation_response import IntakeOperationResponse
from ..models.openapi_generated.patient.models.list_delivery_orders_response import ListDeliveryOrdersResponse
from ..models.openapi_generated.patient.models.list_devices_response import ListDevicesResponse
from ..models.openapi_generated.patient.models.list_order_items_response import (
    ListOrderItemsResponse,
)
from ..models.openapi_generated.patient.models.list_test_orders_response import ListTestOrdersResponse
from ..models.openapi_generated.patient.models.patient_intake_request import PatientIntakeRequest
from ..models.openapi_generated.patient.models.patient_intake_response import PatientIntakeResponse
from ..models.openapi_generated.patient.models.place_test_order_request import PlaceTestOrderRequest
from ..models.openapi_generated.patient.models.place_test_order_response import PlaceTestOrderResponse
from ..models.openapi_generated.patient.models.push_consent_request import PushConsentRequest
from ..models.openapi_generated.patient.models.push_consent_response import PushConsentResponse
from ..models.openapi_generated.patient.models.register_device_response import RegisterDeviceResponse
from ..models.openapi_generated.patient.models.stedi_claim_status_request import StediClaimStatusRequest
from ..models.openapi_generated.patient.models.stedi_claim_status_response import StediClaimStatusResponse
from ..models.openapi_generated.patient.models.stedi_claims_response import StediClaimsResponse
from ..models.openapi_generated.patient.models.stedi_raw_x12_eligibility_request import StediRawX12EligibilityRequest
from ..models.openapi_generated.patient.models.submit_booked_symptoms_operation_request import (
    SubmitBookedSymptomsOperationRequest,
)
from ..models.openapi_generated.patient.models.submit_encounter_operation_request import SubmitEncounterOperationRequest
from ..models.openapi_generated.patient.models.submit_intake_operation_request import SubmitIntakeOperationRequest
from ..models.openapi_generated.patient.models.summary import Summary
from ..models.practice_booking import AppointmentTelehealthTokenResponse
from ._encounter_operations import clinical_state as encounter_clinical_state
from ._encounter_operations import operation_response as encounter_operation_response
from ._encounter_operations import request_snapshot as encounter_request_snapshot
from ._intake_operations import operation_key, operation_response, request_snapshot
from .base import TypedClient


def _intake_wire_payload(value: JsonValue) -> JsonValue:
    """Remove generator internals while preserving forward-compatible fields."""
    if isinstance(value, list):
        return [_intake_wire_payload(item) for item in value]
    if not isinstance(value, dict):
        return value

    additional = value.get("additional_properties")
    payload = {key: _intake_wire_payload(item) for key, item in value.items() if key != "additional_properties"}
    if isinstance(additional, dict):
        payload.update({key: _intake_wire_payload(item) for key, item in additional.items()})
    return payload


def _insurance_context_params(value: Literal["coverage-v1"] | None) -> dict[str, str] | None:
    if value is not None and value != "coverage-v1":
        raise ValueError("insurance_context must be coverage-v1")
    return {"insurance_context": value} if value is not None else None


class PatientClient(TypedClient):
    def place_test_order(self, request: PlaceTestOrderRequest) -> PlaceTestOrderResponse:
        """Create a clinical order; reuse idempotency_key for identical Athena retries."""
        return PlaceTestOrderResponse.model_validate(
            self.post("/patients/orders", json=request.model_dump(mode="json", by_alias=True, exclude_none=True))
        )

    def get_test_order(self, order_id: str) -> GetTestOrderResponse:
        from urllib.parse import quote

        order_id = quote(order_id, safe="")
        return GetTestOrderResponse.model_validate(self.get(f"/patients/orders/{order_id}"))

    def list_test_orders(self, status: str | None = None) -> ListTestOrdersResponse:
        return ListTestOrdersResponse.model_validate(
            self.get("/patients/orders", params={"status": status} if status else {})
        )

    def cancel_test_order(self, order_id: str) -> CancelTestOrderResponse:
        """Athena-linked cancellations return a conflict until cancelled in Athena."""
        from urllib.parse import quote

        order_id = quote(order_id, safe="")
        return CancelTestOrderResponse.model_validate(self.delete(f"/patients/orders/{order_id}"))

    def list_order_items(self) -> ListOrderItemsResponse:
        """List orderable catalog items: id, name and image."""
        return ListOrderItemsResponse.model_validate(self.get("/patients/order-items"))

    def create_delivery_order(self, request: CreateDeliveryOrderRequest) -> DeliveryOrder:
        """Submit a delivery; reuse idempotency_key for identical retries. Can dispatch a courier."""
        return DeliveryOrder.model_validate(
            self.post(
                "/patients/delivery-orders", json=request.model_dump(mode="json", by_alias=True, exclude_none=True)
            )
        )

    def get_delivery_order(self, delivery_order_id: str) -> DeliveryOrder:
        """Get an owned delivery by internal ID and refresh its vendor status."""
        from urllib.parse import quote

        delivery_order_id = quote(delivery_order_id, safe="")
        return DeliveryOrder.model_validate(self.get(f"/patients/delivery-orders/{delivery_order_id}"))

    def list_delivery_orders(self, limit: int = 50, offset: int = 0) -> ListDeliveryOrdersResponse:
        """List saved deliveries with last observed vendor statuses."""
        return ListDeliveryOrdersResponse.model_validate(
            self.get("/patients/delivery-orders", params={"limit": limit, "offset": offset})
        )

    def add_to_intake(
        self, patient_id: str, section: str, summary: dict[str, JsonValue] | str
    ) -> AddPatientIntakeResponse:
        """Add one structured or plain-text agent intake section.

        ``Summary`` is an OpenAPI-generated union model.  Construct it here so
        callers can pass the documented native Python values rather than a
        generator-specific wrapper object.
        """
        request = AddPatientIntakeRequest(patient_id=patient_id, section=section, summary=Summary(summary))
        payload = request.to_dict()
        return AddPatientIntakeResponse.model_validate(self.post("/healthrecords/intake/add", json=payload))

    def submit_patient_intake(self, request: PatientIntakeRequest) -> PatientIntakeResponse:
        """Add own clinical history; each call creates a new server-identified submission."""
        # Generated intake models retain unknown, forward-compatible fields in
        # ``additional_properties``. Keep those fields, without leaking the
        # SDK-internal container to the Patient API.
        payload = _intake_wire_payload(request.model_dump(mode="json", by_alias=True, exclude_none=True))
        return PatientIntakeResponse.model_validate(self.post("/patients/health-record/intake", json=payload))

    def get_patient_intake(self, submission_id: str) -> PatientIntakeResponse:
        """Read own submission metadata and per-section vendor delivery status."""
        from urllib.parse import quote

        return PatientIntakeResponse.model_validate(
            self.get(f"/patients/health-record/intake/{quote(submission_id, safe='')}")
        )

    def __init__(
        self,
        environment: Environment,
        tenant_id: str | None = None,
        access_token: str | None = None,
        timeout: float = 30.0,
        *,
        base_url_override: str | None = None,
    ):
        super().__init__(environment, "patient", access_token, timeout, base_url_override=base_url_override)
        self.tenant_id = tenant_id

    def connect(self) -> dict:
        """Health-check — GET /connect (no auth)."""
        return self.get("/connect", auth=False)

    def get_patient(self) -> GetPatientResponse:
        """Get the authenticated patient's own FHIR Patient record (self-service)."""
        return self.model(GetPatientResponse, self.get("/patients"))

    def dashboard(self) -> PatientDashboardResponse:
        """Get the authenticated patient's dashboard summary (self-service)."""
        return self.model(PatientDashboardResponse, self.get("/patients/dashboard"))

    def get_default_provider(self) -> GetDefaultProviderResponse:
        """Get the authenticated patient's tenant default provider (name and NPI)."""
        return GetDefaultProviderResponse.model_validate(self.get("/patients/defaultprovider"))

    def get_care_team(self) -> CareTeamResponse:
        """The providers on the patient's encounters, most recent first (GET /patients/care-team): display name,
        credentials, roles, specialties, languages spoken, organization, bio (null until written), first and last
        encounter date and count. No contact details."""
        return self.model(CareTeamResponse, self.get("/patients/care-team"))

    def list_my_devices(self) -> ListPatientDevicesResponse:
        """Devices a provider ordered or added, newest first, with live vendor status (GET /patients/devices)."""
        return self.model(ListPatientDevicesResponse, self.get("/patients/devices"))

    def get_encounter_care_plan(self, encounter_id: str) -> PatientCarePlanResponse:
        """The care plan a provider wrote for one of the patient's encounters, with an encounter summary
        (GET /encounters/{id}/care-plan). Active or completed plans only; otherwise 404."""
        return self.model(PatientCarePlanResponse, self.get(f"/encounters/{encounter_id}/care-plan"))

    def list_encounter_messages(self, encounter_id: str) -> ListEncounterMessagesResponse:
        """The conversation with your provider on one of your encounters, oldest first (GET /encounters/{id}/messages)."""
        return self.model(ListEncounterMessagesResponse, self.get(f"/encounters/{encounter_id}/messages"))

    def send_encounter_message(
        self, encounter_id: str, request: SendEncounterMessageRequest | dict[str, Any]
    ) -> SendEncounterMessageResponse:
        """Message your provider on one of your open encounters (POST /encounters/{id}/messages). The same
        idempotency_key again stores nothing new."""
        body = request if isinstance(request, dict) else request.model_dump(mode="json", exclude_none=True)
        return self.model(SendEncounterMessageResponse, self.post(f"/encounters/{encounter_id}/messages", json=body))

    def list_my_care_plans(self) -> ListPatientCarePlansResponse:
        """The patient's active and completed care plans, newest first (GET /patients/care-plans)."""
        return self.model(ListPatientCarePlansResponse, self.get("/patients/care-plans"))

    def get_agent_configuration(self) -> dict:
        return self.get("/agentconfiguration")

    def get_agent(self) -> dict:
        return self.get("/agent")

    def get_checkin(self) -> dict:
        return self.get("/checkin")

    def get_care_sessions_current(self) -> dict:
        return self.get("/care-sessions/current")

    def get_patient_sidebar(self) -> dict:
        return self.get("/patient/sidebar")

    def create_screening_current_symptoms(self, data: dict) -> dict:
        return self.post("/screenings/current/symptoms", json=data)

    def set_phone(self, request: UpdatePhoneRequest) -> PhoneUpdateResponse:
        return self.model(PhoneUpdateResponse, self.post("/patients/phone", json=request.to_dict()))

    def verify_sms(self, request: VerifySmsRequest) -> VerifyOtpResponse:
        return self.model(VerifyOtpResponse, self.post("/patients/verify-sms", json=request.to_dict()))

    def update_address(self, request: UpdateAddressRequest) -> ProfileUpdateResponse:
        return self.model(ProfileUpdateResponse, self.put("/patients/address", json=request.to_dict()))

    def update_race(self, request: UpdateRaceRequest) -> ProfileUpdateResponse:
        return self.model(ProfileUpdateResponse, self.put("/patients/race", json=request.to_dict()))

    def get_flags(self) -> dict[str, bool]:
        """Get the authenticated patient's complete boolean flags dictionary, e.g. {"imported_vitals": True}.

        Self-service: the patient is resolved from the caller's Bearer token —
        there is no patient id parameter.

        Returns:
            The complete flags dictionary; {} if the patient has no flags set.
        """
        return self.get("/patients/flags")

    def update_flags(self, flags: dict[str, bool]) -> dict[str, bool]:
        """Partially update the authenticated patient's boolean flags dictionary.

        This is a merge, not a replace: only the flag names present in `flags`
        are changed, every other existing flag is left unchanged. Setting the
        same value again is idempotent. Returns the complete flags dictionary
        after the merge.

        Self-service: the patient is resolved from the caller's Bearer token —
        there is no patient id parameter.

        Args:
            flags: One or more {flag_name: bool} entries to merge in
        """
        return self.patch("/patients/flags", json=flags)

    @staticmethod
    def _flag_operation_key(key: str) -> str:
        if not isinstance(key, str) or str(UUID(key)) != key:
            raise ValueError("A canonical UUID operation key is required")
        return key

    @staticmethod
    def _flag_operation_receipt(value: object, key: str, flags: dict[str, bool] | None = None) -> FlagOperationReceipt:
        if (
            not isinstance(value, dict)
            or set(value) != {"idempotency_key", "patient_id", "status", "flags"}
            or value["idempotency_key"] != key
            or value["status"] != "applied"
            or not isinstance(value["patient_id"], str)
            or re.fullmatch(r"[A-Za-z0-9.\-]{1,64}", value["patient_id"]) is None
            or not isinstance(value["flags"], dict)
            or not value["flags"]
            or any(
                not isinstance(name, str) or not name or len(name) > 256 or type(item) is not bool
                for name, item in value["flags"].items()
            )
            or (flags is not None and value["flags"] != flags)
        ):
            raise ValueError("Invalid or mismatched flag operation receipt; reconcile the original key")
        return FlagOperationReceipt.from_dict(value)

    def apply_patient_flags_operation(self, request: ApplyPatientFlagsRequest) -> FlagOperationReceipt:
        """Commit an exact approved patch under a stable key, without automatic retries.

        On a timeout or unknown outcome, look up this key before proceeding.
        The returned flags are the original committed patch, not current state.
        """
        key = self._flag_operation_key(request.idempotency_key)
        flags = dict(request.flags)
        result = self.post("/patients/flags/operations", json={"idempotency_key": key, "flags": flags})
        return self._flag_operation_receipt(result, key, flags)

    def get_patient_flags_operation(self, idempotency_key: str) -> FlagOperationReceipt:
        """Read the authenticated patient's original receipt without writing.

        A 404 is preserved as an HTTP error: an in-flight write may still commit.
        Neither a missing receipt nor a transport failure proves no effect.
        """
        key = self._flag_operation_key(idempotency_key)
        return self._flag_operation_receipt(self.get(f"/patients/flags/operations/{key}"), key)

    @staticmethod
    def _booked_symptoms_receipt(
        value: object, key: str, target: tuple[str, str] | None = None
    ) -> BookedSymptomsOperationReceipt:
        if (
            not isinstance(value, dict)
            or set(value)
            != {"idempotency_key", "patient_id", "appointment_id", "encounter_id", "request_hash", "status"}
            or value["idempotency_key"] != key
            or value["status"] != "saved"
            or any(
                not isinstance(value[name], str)
                or value[name] in {".", ".."}
                or re.fullmatch(r"[A-Za-z0-9.\-]{1,64}", value[name]) is None
                for name in ("patient_id", "appointment_id", "encounter_id")
            )
            or not isinstance(value["request_hash"], str)
            or re.fullmatch(r"[a-f0-9]{64}", value["request_hash"]) is None
            or (target is not None and (value["appointment_id"], value["encounter_id"]) != target)
        ):
            raise ValueError("Invalid or mismatched booked symptom receipt; reconcile the original key")
        return BookedSymptomsOperationReceipt.from_dict(value)

    def submit_booked_symptoms_operation(
        self, request: SubmitBookedSymptomsOperationRequest
    ) -> BookedSymptomsOperationReceipt:
        """Write the reviewed symptom report to the linked encounter using the approved key."""
        key = operation_key(request.idempotency_key)
        target = (request.appointment_id, request.encounter_id)
        body = {
            "idempotency_key": key,
            "appointment_id": target[0],
            "encounter_id": target[1],
            "symptom_summary": request.symptom_summary,
        }
        return self._booked_symptoms_receipt(self.post("/patients/booked-symptoms/operations", json=body), key, target)

    def get_booked_symptoms_operation(self, idempotency_key: str) -> BookedSymptomsOperationReceipt:
        """Look up only the original committed FHIR receipt. A 404 does not prove no effect."""
        key = operation_key(idempotency_key)
        return self._booked_symptoms_receipt(self.get(f"/patients/booked-symptoms/operations/{key}"), key)

    def submit_patient_intake_operation(self, request: SubmitIntakeOperationRequest) -> IntakeOperationResponse:
        """Submit exact reviewed terms once, without retries or unkeyed fallback.

        Pending/unknown is unresolved. Recorded HTTP evidence, including an
        error response, is not independent proof of clinical success. After a
        transport error, look up the original key before proceeding.
        """
        body = request_snapshot(request)
        return operation_response(self.post("/patients/intake/operations", json=body), body["idempotency_key"])

    def get_patient_intake_operation(self, idempotency_key: str) -> IntakeOperationResponse:
        """Read the original key without writing. A 404 does not prove no effect."""
        key = operation_key(idempotency_key)
        return operation_response(self.get(f"/patients/intake/operations/{key}"), key)

    def submit_patient_encounter_operation(
        self, request: SubmitEncounterOperationRequest
    ) -> EncounterOperationResponse:
        """Submit exact reviewed notes once; recorded HTTP never settles clinical effects.

        Pending/unknown remains unresolved. No retry, polling, new key or unkeyed
        fallback. Resolve uncertainty by looking up the original durable key.
        """
        body = encounter_request_snapshot(request)
        return encounter_operation_response(
            self.post("/patients/encounter/operations", json=body), body["idempotency_key"]
        )

    def get_patient_encounter_operation(self, idempotency_key: str) -> EncounterOperationResponse:
        """Read the original key only. A 404 does not prove no clinical effects."""
        key = operation_key(idempotency_key)
        return encounter_operation_response(self.get(f"/patients/encounter/operations/{key}"), key)

    def get_patient_encounter_clinical_state(self, idempotency_key: str) -> EncounterClinicalState:
        """Read original-key FHIR facts only; overall outcome and retry remain unknown."""
        key = operation_key(idempotency_key)
        return encounter_clinical_state(self.get(f"/patients/encounter/operations/{key}/clinical-state"), key)

    def get_attributes(self) -> dict[str, JsonValue]:
        """Get the authenticated patient's arbitrary JSON attributes."""
        return self.get("/patients/attributes")

    def update_attributes(self, attributes: dict[str, JsonValue]) -> dict[str, JsonValue]:
        """Merge arbitrary JSON attributes for the authenticated patient."""
        return self.patch("/patients/attributes", json=attributes)

    def update_demographics(self, request: UpdateDemographicsRequest) -> ProfileUpdateResponse:
        return self.model(ProfileUpdateResponse, self.put("/patients/demographics", json=request.to_dict()))

    def get_communication_consent(self) -> CommunicationConsentResponse:
        return self.model(CommunicationConsentResponse, self.get("/patients/communication-consent"))

    def update_communication_consent(self, request: UpdateCommunicationConsentRequest) -> CommunicationConsentResponse:
        """sms_permitted and phone_permitted are independent; omit a field to
        leave its previously recorded value untouched (not a combined toggle)."""
        return self.model(
            CommunicationConsentResponse,
            self.put("/patients/communication-consent", json=request.to_dict()),
        )

    def add_insurance(
        self, request: AddInsuranceRequest, *, insurance_context: Literal["coverage-v1"] | None = None
    ) -> AddInsuranceResponse:
        """Save insurance; opt into IDs from this same save with coverage-v1."""
        params = _insurance_context_params(insurance_context)
        return self.model(AddInsuranceResponse, self.post("/patients/insurance", json=request.to_dict(), params=params))

    def replace_insurance(self, coverage_id: str, request: ReplaceInsuranceRequest) -> ReplaceInsuranceResponse:
        """Confirm a saved-insurance change. Retain request_id/body for retries.

        A pending result is not completion; never retry via add_insurance.
        """
        return ReplaceInsuranceResponse.model_validate(
            self.put(
                f"/patients/insurance/{quote(coverage_id, safe='')}",
                json=request.model_dump(mode="json", by_alias=True, exclude_none=True),
            ),
        )

    def retire_insurance(self, coverage_id: str, request: RetireInsuranceRequest) -> RetireInsuranceResponse:
        """Retire confirmed saved coverage, retaining history. Reuse request_id for retries."""
        return RetireInsuranceResponse.model_validate(
            self.post(
                f"/patients/insurance/{quote(coverage_id, safe='')}/retire",
                json=request.model_dump(mode="json"),
            )
        )

    def list_patient_insurances(self) -> ListInsurancesResponse:
        return self.model(ListInsurancesResponse, self.get("/patients/insurance"))

    def check_insurance_eligibility(
        self,
        request: CheckEligibilityRequest | dict | None = None,
        *,
        insurance_context: Literal["coverage-v1"] | None = None,
        plan_details: Literal["include"] | None = None,
    ) -> CheckEligibilityResponse:
        """Check saved primary self coverage, optionally including payer plan details."""
        payload = (
            request
            if isinstance(request, dict)
            else request.model_dump(mode="json", exclude_none=True)
            if request is not None
            else {}
        )
        params = _insurance_context_params(insurance_context)
        if plan_details is not None:
            if plan_details != "include":
                raise ValueError("plan_details must be include")
            params = {**(params or {}), "plan_details": plan_details}
        return CheckEligibilityResponse.model_validate(self.post("/insurance/eligibility", json=payload, params=params))

    def check_provider_network(self, request: CheckInsuranceNetworkRequest | dict) -> CheckInsuranceNetworkResponse:
        """Check directory membership for an explicit saved Coverage/provider/plan selection.

        This is separate from payer eligibility and never initiates an eligibility check.
        """
        body = (
            request
            if isinstance(request, CheckInsuranceNetworkRequest)
            else CheckInsuranceNetworkRequest.model_validate(request, extra="forbid")
        )
        return CheckInsuranceNetworkResponse.model_validate(
            self.post("/insurance/network", json=body.model_dump(mode="json", exclude_none=True)), extra="forbid"
        )

    def submit_raw_x12_insurance_eligibility(self, request: StediRawX12EligibilityRequest) -> dict:
        """Submit a raw X12 270 eligibility request for the authenticated patient."""
        return self.post("/insurance/eligibility/x12", json=request.model_dump(mode="json", exclude_none=True))

    def check_insurance_benefits(self, request: CheckInsuranceBenefitsRequest | dict) -> CheckInsuranceBenefitsResponse:
        """Check reported benefits; persist and reuse this exact request ID/body on retry.

        A pending result needs reconciliation, not a new ID or automatic vendor retry.
        """
        body = (
            request
            if isinstance(request, CheckInsuranceBenefitsRequest)
            else CheckInsuranceBenefitsRequest.model_validate(request, extra="forbid")
        )
        return CheckInsuranceBenefitsResponse.model_validate(
            self.post("/insurance/benefits/check", json=body.model_dump(mode="json", exclude_none=True))
        )

    def list_insurance_claims(self, page_size: int | None = None, page_token: str | None = None) -> StediClaimsResponse:
        """List claims linked to the authenticated patient's FHIR Claim records."""
        params = {
            key: value for key, value in {"page_size": page_size, "page_token": page_token}.items() if value is not None
        }
        return StediClaimsResponse.model_validate(self.get("/insurance/claims", params=params or None))

    def check_claim_status(self, request: StediClaimStatusRequest | dict) -> StediClaimStatusResponse:
        """Ask the payer for the real-time status (X12 276/277) of a submitted claim.

        Payer response fields vary by payer; a claim the payer cannot find is a
        payer response, not an HTTP error.
        """
        body = (
            request
            if isinstance(request, StediClaimStatusRequest)
            else StediClaimStatusRequest.model_validate(request, extra="forbid")
        )
        return StediClaimStatusResponse.model_validate(
            self.post("/insurance/claims/status", json=body.model_dump(mode="json", exclude_none=True)),
            extra="forbid",
        )

    def photo_upload_url(self) -> PhotoUploadUrlResponse:
        return self.model(PhotoUploadUrlResponse, self.get("/patients/photo/upload-url"))

    def upload_photo(self, request: PhotoUploadRequest) -> PhotoUploadResponse:
        return self.model(PhotoUploadResponse, self.post("/patients/photo", json=request.to_dict()))

    def get_photo(self, binary_id: str | None = None) -> GetPhotoResponse:
        """Get the authenticated patient's photo by binary_id, or the stored photo if binary_id is omitted.

        Args:
            binary_id: Optional FHIR Binary resource ID; if omitted, fetches the stored/default photo
        """
        return self.model(
            GetPhotoResponse, self.get("/patients/photo", params={"binary_id": binary_id} if binary_id else None)
        )

    def face_match(self, request: FaceMatchRequest) -> FaceMatchResponse:
        return self.model(FaceMatchResponse, self.post("/patients/face-match", json=request.to_dict()))

    def vision_face_compare(self, request: FaceCompareRequest) -> FaceCompareResponse | None:
        return self.model(FaceCompareResponse, self.post("/vision/face-compare", json=request.to_dict()))

    def identity_document(self, request: IdentityDocumentRequest) -> IdentityDocumentResponse:
        return self.model(IdentityDocumentResponse, self.post("/patients/identity-document", json=request.to_dict()))

    def update_drivers_license(self, request) -> object:
        """Persist the authenticated patient's driver's license image + text fields.

        Accepts the generated ``UpdateDriversLicenseRequest`` model (or any
        dict with the same keys): ``number``, ``state``, ``expiration_date``
        and ``image`` (base64 JPEG/PNG; the MIME type is detected from the
        bytes, never sent by the client). Returns the generated
        ``UpdateDriversLicenseResponse`` with the per-vendor mirror statuses
        and the FHIR DocumentReference id.
        """
        from ..models.openapi_generated.patient.models.update_drivers_license_request import (
            UpdateDriversLicenseRequest as GeneratedRequest,
        )
        from ..models.openapi_generated.patient.models.update_drivers_license_response import (
            UpdateDriversLicenseResponse as GeneratedResponse,
        )

        payload = request if isinstance(request, dict) else request.to_dict()
        generated = GeneratedRequest.from_dict(payload)
        return self.model(
            GeneratedResponse,
            self.put("/patients/drivers-license", json=generated.to_dict()),
        )

    def create_encounter(self, request: CreateEncounterRequest) -> Encounter:
        # mode="json" renders the generated `datetime` fields (created_date, period_start,
        # period_end) as ISO strings instead of leaving raw `datetime` objects the JSON
        # encoder can't serialize.
        payload = request.model_dump(mode="json", by_alias=True, exclude_none=True)
        return self.model(Encounter, self.post("/encounters", json=payload))

    def list_encounters(
        self, status: str | None = None, date_start: str | None = None, date_end: str | None = None
    ) -> ListEncountersResponse:
        params = {
            k: v for k, v in {"status": status, "date_start": date_start, "date_end": date_end}.items() if v is not None
        }
        return self.model(ListEncountersResponse, self.get("/encounters", params=params))

    def get_encounter(self, encounter_id: str) -> Encounter:
        return self.model(Encounter, self.get(f"/encounters/{encounter_id}"))

    def check_encounter(self, request: CheckEncounterRequest) -> CheckEncounterResponse:
        """Open (or resume) the patient's visit right now -- "the patient is here."

        Finds or creates their current open FHIR Encounter, then runs the one
        OpenLoop or SteadyMD leg that applies to the tenant. Athena is not called:
        the encounter reaches Athena later, when a provider starts the encounter
        EHR sync (``ProviderClient.start_encounter_ehr_sync``).

        Returns HTTP 200 even when a vendor leg failed: inspect the
        ``*_encounter_status`` fields rather than treating a returned response as
        success.

        Idempotent: an open encounter is reused rather than created again.
        """
        return self.model(CheckEncounterResponse, self.post("/encounters/check", json=request.to_dict()))

    def check_in_encounter(self, encounter_id: str, request: CheckInEncounterRequest) -> CheckInEncounterResponse:
        """Check the patient in against an appointment you already have.

        For example a future slot booked earlier through
        ``sdk.appointments.book``. Links the resulting vendor encounter onto the
        FHIR Encounter. Does not create or book an appointment. Athena is not
        called; use ``ProviderClient.start_encounter_ehr_sync`` to send the
        encounter to Athena.
        """
        return self.model(
            CheckInEncounterResponse, self.post(f"/encounters/{encounter_id}/check-in", json=request.to_dict())
        )

    def get_latest_encounter(self, patient_id: str) -> GetLatestEncounterResponse:
        """Get the patient's latest still-open encounter, or ``encounter=None``.

        Read from the tenant's FHIR store only; Athena is not consulted.
        ``encounter=None`` means there is no open encounter.
        """
        return self.model(GetLatestEncounterResponse, self.get(f"/patients/{patient_id}/encounters/latest"))

    def submit_current_symptoms(self, request: SubmitCurrentSymptomsRequest) -> SubmitCurrentSymptomsResponse:
        """Record the authenticated patient's current symptom labels."""
        return self.model(
            SubmitCurrentSymptomsResponse,
            self.post("/screenings/current/symptoms", json=request.to_dict()),
        )

    def submit_summary(self, request: SubmitSummaryRequest) -> SubmitSummaryResponse:
        """Apply raw conversation/summary text to an encounter's FHIR notes."""
        return self.model(
            SubmitSummaryResponse,
            self.post("/patients/submit/summary", json=request.to_dict()),
        )

    def create_questionnaire(self, request: CreateQuestionnaireRequest) -> FhirIdResponse:
        return self.model(FhirIdResponse, self.post("/questionnaires", json=request.to_dict()))

    def submit_questionnaire_response(
        self, questionnaire_id: str, request: QuestionnaireResponseRequest
    ) -> QuestionnaireResponseCreated:
        """Create a FHIR QuestionnaireResponse, and on an Athena-integrated tenant
        also append it as a note on the patient's open Athena encounter.

        The FHIR write always happens; the Athena note is additive and
        non-fatal, so its outcome is reported on ``athena_questionnaire_status``
        rather than raising. ``skipped_no_athena_encounter`` means no Athena
        encounter is open yet -- notes attach to one, which only exists after
        check-in (:meth:`check_encounter`).
        """
        return self.model(
            QuestionnaireResponseCreated,
            self.post(f"/questionnaires/{questionnaire_id}/responses", json=request.to_dict()),
        )

    def create_medication(self, request: CreateMedicationRequest) -> Medication:
        # mode="json" renders the generated `date` fields (authored_on, start_date,
        # end_date) as `YYYY-MM-DD` instead of leaving raw `date` objects the JSON
        # encoder can't serialize.
        payload = request.model_dump(mode="json", by_alias=True, exclude_none=True)
        return self.model(Medication, self.post("/patients/medications", json=payload))

    def list_medications(self, resource_type: str | None = None) -> ListMedicationsResponse:
        return self.model(
            ListMedicationsResponse,
            self.get("/patients/medications", params={"resource_type": resource_type} if resource_type else None),
        )

    def get_medication(self, medication_id: str) -> Medication:
        return self.model(Medication, self.get(f"/patients/medications/{medication_id}"))

    def update_medication(self, medication_id: str, request: UpdateMedicationRequest) -> MedicationUpdateResponse:
        return self.model(
            MedicationUpdateResponse, self.put(f"/patients/medications/{medication_id}", json=request.to_dict())
        )

    def import_health_record(self, payload: dict, content_type: str | None = None) -> dict:
        headers = {"Content-Type": content_type} if content_type else None
        return self.post("/patients/health-record/import", json=payload, headers=headers)

    def init_health_record_import(self) -> InitHealthRecordImportResponse:
        """Start/check the Zus health-record import with an empty payload."""
        return self.model(
            InitHealthRecordImportResponse,
            self.post("/patients/health-record/initimport", json={}),
        )

    def get_patient_alerts(self) -> PatientAlertsResponse:
        """Return alerts for the authenticated patient."""
        return self.get("/patients/alerts")

    def import_ccda(self, content: str) -> dict:
        payload = {
            "resourceType": "Binary",
            "contentType": "text/xml",
            "data": base64.b64encode(content.encode("utf-8")).decode("ascii"),
        }
        return self.post("/patients/health-record/import", json=payload)

    def import_vitals(self, source: str, payload: dict) -> dict:
        return self.post("/patients/vitals/import", json={"source": source, "payload": payload})

    def list_impilo_devices(self) -> dict:
        return self.get("/patients/vitals/devices/impilo")

    def assign_impilo_device(self, item_id: int) -> dict:
        return self.post("/patients/vitals/deviceassign/impilo", json={"item_id": item_id})

    def import_impilo_vitals(self) -> dict:
        return self.post("/patients/vitals/import/impilo")

    def import_activity(self, source: str, payload: dict) -> dict:
        return self.post("/patients/activity/import", json={"source": source, "payload": payload})

    def list_activity(self, activity_type: str | None = None) -> dict:
        params = {"type": activity_type} if activity_type else None
        return self.get("/patients/activity", params=params)

    def delete_activity(self, activity_id: str) -> dict:
        return self.delete(f"/patients/activity/{activity_id}")

    def get_preferred_pharmacy(self) -> dict:
        return self.get("/patients/preferred-pharmacy")

    def set_preferred_pharmacy(self, data: dict) -> dict:
        return self.put("/patients/preferred-pharmacy", json=data)

    def list_dependents(self) -> dict:
        return self.get("/patients/dependents")

    def save_dependent(self, data: dict, dependent_id: str | None = None) -> dict:
        if dependent_id:
            return self.put(f"/patients/dependents/{dependent_id}", json=data)
        return self.post("/patients/dependents", json=data)

    def delete_dependent(self, dependent_id: str) -> dict:
        return self.delete(f"/patients/dependents/{dependent_id}")

    def list_notifications(self, limit: int | None = None, unread_only: bool | None = None) -> dict:
        """The patient's notifications, newest first, with total, unread_count and truncated (GET /patients/notifications).

        limit (1 to 200) returns only the newest that many; unread_only=True returns only the unread. With no arguments it
        returns every notification (up to the API's safety bound; truncated says when that cut the list)."""
        params: dict[str, Any] = {}
        if limit is not None:
            params["limit"] = limit
        if unread_only is not None:
            params["unread_only"] = "true" if unread_only else "false"
        return self.get("/patients/notifications", params=params or None)

    def add_notification(
        self, request: AddNotificationRequest, *, idempotency_key: str | None = None
    ) -> AddNotificationResponse:
        """Reuse the same idempotency key when retrying a logical notification send."""
        options = {} if idempotency_key is None else {"headers": {"Idempotency-Key": idempotency_key}}
        return self.model(
            AddNotificationResponse,
            self.post("/patients/notifications", json=request.to_dict(), **options),
        )

    def register_push_device(self, request: DeviceRegistrationRequest) -> RegisterDeviceResponse:
        return self.model(RegisterDeviceResponse, self.post("/patients/push-devices", json=request.to_dict()))

    def list_push_devices(self) -> ListDevicesResponse:
        return self.model(ListDevicesResponse, self.get("/patients/push-devices"))

    def remove_push_device(self, device_id: str) -> DeleteDeviceResponse:
        return self.model(DeleteDeviceResponse, self.delete(f"/patients/push-devices/{quote(device_id, safe='')}"))

    def get_push_consent(self) -> PushConsentResponse:
        return self.model(PushConsentResponse, self.get("/patients/push-consent"))

    def set_push_consent(self, request: PushConsentRequest) -> PushConsentResponse:
        return self.model(PushConsentResponse, self.put("/patients/push-consent", json=request.to_dict()))

    def mark_notifications_read(
        self, notification_ids: list[str] | None = None, all_unread: bool | None = None
    ) -> MarkNotificationsReadResponse:
        """Mark the patient's own notifications read (POST /patients/notifications/read).

        Send either notification_ids (at most 100) or all_unread=True, not both. Already-read ones are counted in
        already_read; ids that are not the patient's come back in not_found and nothing is changed for them."""
        body: dict[str, Any] = {}
        if notification_ids is not None:
            body["notification_ids"] = notification_ids
        if all_unread is not None:
            body["all_unread"] = all_unread
        return self.model(MarkNotificationsReadResponse, self.post("/patients/notifications/read", json=body))

    def save_notification(self, data: dict, notification_id: str | None = None) -> dict:
        if notification_id:
            return self.put(f"/patients/notifications/{notification_id}", json=data)
        return self.post("/patients/notifications", json=data)

    def delete_notification(self, notification_id: str) -> dict:
        return self.delete(f"/patients/notifications/{notification_id}")

    def nearest_locations(self, query: NearestLocationsQuery) -> NearestLocationsResponse:
        return self.model(NearestLocationsResponse, self.get("/locations/nearest", params=query.to_dict()))

    def list_practice_appointment_slots(self, from_: str | None = None, to: str | None = None) -> PracticeSlotsResponse:
        """Free telehealth slots of the patient's practice (GET /practice-appointment-slots).

        from_ / to (ISO 8601, at most 31 days) narrow the range. A patient with no practice gets practice_id=None and no
        slots."""
        params = {k: v for k, v in (("from", from_), ("to", to)) if v}
        return self.model(PracticeSlotsResponse, self.get("/practice-appointment-slots", params=params or None))

    def create_appointment_telehealth_token(self, appointment_id: str) -> AppointmentTelehealthTokenResponse:
        """Join the video call of one of the patient's own appointments (POST /appointments/{id}/telehealth/token).

        Only the appointment id is sent: the server checks it is the patient's and chooses the channel and user id. 404 for
        another patient's appointment or one without video, 409 appointment_closed when it is cancelled. Use this instead
        of the client-supplied channel of TelehealthClient.create_patient_token."""
        return self.model(
            AppointmentTelehealthTokenResponse,
            self.post(f"/appointments/{quote(appointment_id, safe='')}/telehealth/token", json={}),
        )

    def book_practice_appointment(
        self, slot_id: str, reason: str | None = None, *, patient_time_zone: str | None = None
    ) -> PracticeAppointmentResponse:
        """Book a slot (POST /practice-appointments).

        Pass the IANA time zone shown at slot selection as patient_time_zone.
        409 slot_taken when someone else got it, 409 no_practice when the patient has no practice."""
        body = {"slot_id": slot_id, **({"reason": reason} if reason else {})}
        if patient_time_zone is not None:
            body["patient_time_zone"] = patient_time_zone
        return self.model(PracticeAppointmentResponse, self.post("/practice-appointments", json=body))

    def list_practice_appointments(
        self, status: str | None = None, from_: str | None = None, to: str | None = None
    ) -> PracticeAppointmentsResponse:
        """The patient's own practice appointments, earliest first (GET /practice-appointments)."""
        params = {k: v for k, v in (("status", status), ("from", from_), ("to", to)) if v}
        return self.model(PracticeAppointmentsResponse, self.get("/practice-appointments", params=params or None))

    def cancel_practice_appointment(self, appointment_id: str) -> PracticeAppointmentResponse:
        """Cancel one of the patient's own practice appointments, any time before it starts."""
        return self.model(
            PracticeAppointmentResponse, self.post(f"/practice-appointments/{appointment_id}/cancel", json={})
        )

    def reschedule_practice_appointment(
        self, appointment_id: str, slot_id: str, *, patient_time_zone: str | None = None
    ) -> PracticeAppointmentResponse:
        """Move one of the patient's own practice appointments to another free slot.

        The result is a new appointment (previous_appointment_id is the old one); the old time is released only once the
        new one is booked. Pass the IANA time zone shown for the replacement slot if available."""
        body = {"slot_id": slot_id}
        if patient_time_zone is not None:
            body["patient_time_zone"] = patient_time_zone
        return self.model(
            PracticeAppointmentResponse,
            self.post(f"/practice-appointments/{appointment_id}/reschedule", json=body),
        )
