from __future__ import annotations
from typing import Any, Optional

from dataclasses import dataclass, field

from ..base import ApiModel
from ..openapi_generated.provider.models.address import Address as ProviderAddress
from ..openapi_generated.provider.models.update_practitioner_request import UpdatePractitionerRequest
from ..openapi_generated.provider.models.provider_encounter_list_response import ProviderEncounterListResponse
from ..openapi_generated.provider.models.provider_appointments_response import ProviderAppointmentsResponse
from ..openapi_generated.provider.models.update_encounter_clinical_note_request import UpdateEncounterClinicalNoteRequest
from ..openapi_generated.provider.models.update_encounter_clinical_note_response import UpdateEncounterClinicalNoteResponse
from ..openapi_generated.provider.models.update_encounter_status_request import UpdateEncounterStatusRequest
from ..openapi_generated.provider.models.update_encounter_status_response import UpdateEncounterStatusResponse
from ..openapi_generated.provider.models.provider_encounter_response import ProviderEncounterResponse
from ..openapi_generated.provider.models.provider_appointment_response import ProviderAppointmentResponse
from ..openapi_generated.provider.models.provider_patient_record_response import ProviderPatientRecordResponse
from ..openapi_generated.provider.models.provider_patient_list_response import ProviderPatientListResponse
from ..openapi_generated.provider.models.provider_patient_response import ProviderPatientResponse
from ..openapi_generated.provider.models.provider_home_summary_response import ProviderHomeSummaryResponse
from ..openapi_generated.provider.models.place_lab_order_response import PlaceLabOrderResponse
from ..openapi_generated.provider.models.list_lab_orders_response import ListLabOrdersResponse
from ..openapi_generated.provider.models.lab_order import LabOrder
from ..openapi_generated.provider.models.lab_order_requisition_response import LabOrderRequisitionResponse
from ..openapi_generated.provider.models.provider_encounter_queue_response import ProviderEncounterQueueResponse
from ..openapi_generated.provider.models.claim_encounter_response import ClaimEncounterResponse
from ..openapi_generated.provider.models.ensure_appointment_encounter_response import EnsureAppointmentEncounterResponse
from ..openapi_generated.provider.models.update_encounter_diagnoses_response import UpdateEncounterDiagnosesResponse
from ..openapi_generated.provider.models.update_encounter_procedures_request import UpdateEncounterProceduresRequest
from ..openapi_generated.provider.models.update_encounter_procedures_response import UpdateEncounterProceduresResponse
from ..openapi_generated.provider.models.list_encounter_procedures_response import ListEncounterProceduresResponse
from ..openapi_generated.provider.models.sign_encounter_response import SignEncounterResponse
from ..openapi_generated.provider.models.ehr_sync_run_response import EhrSyncRunResponse
from ..openapi_generated.provider.models.ehr_sync_section import EhrSyncSection
from ..openapi_generated.provider.models.icd10_search_response import Icd10SearchResponse
from ..openapi_generated.provider.models.provider_patient_profile_response import ProviderPatientProfileResponse
from ..openapi_generated.provider.models.provider_patient_insurance_response import ProviderPatientInsuranceResponse
from ..openapi_generated.provider.models.billing_claim_request import BillingClaimRequest
from ..openapi_generated.provider.models.check_insurance_benefits_request import CheckInsuranceBenefitsRequest
from ..openapi_generated.provider.models.preview_billing_claim_response import PreviewBillingClaimResponse
from ..openapi_generated.provider.models.provider_check_eligibility_request import ProviderCheckEligibilityRequest
from ..openapi_generated.provider.models.provider_patient_benefits_response import ProviderPatientBenefitsResponse
from ..openapi_generated.provider.models.provider_patient_claim_status_response import ProviderPatientClaimStatusResponse
from ..openapi_generated.provider.models.provider_patient_claims_response import ProviderPatientClaimsResponse
from ..openapi_generated.provider.models.provider_claim_timeline_response import ProviderClaimTimelineResponse
from ..openapi_generated.provider.models.provider_patient_eligibility_response import ProviderPatientEligibilityResponse
from ..openapi_generated.provider.models.provider_patient_network_request import ProviderPatientNetworkRequest
from ..openapi_generated.provider.models.provider_patient_network_response import ProviderPatientNetworkResponse
from ..openapi_generated.provider.models.provider_stored_eligibility_response import ProviderStoredEligibilityResponse
from ..openapi_generated.provider.models.stedi_claim_status_request import StediClaimStatusRequest
from ..openapi_generated.provider.models.submit_billing_claim_response import SubmitBillingClaimResponse
from ..openapi_generated.provider.models.encounter_medications_response import EncounterMedicationsResponse
from ..openapi_generated.provider.models.lab_catalog_response import LabCatalogResponse
from ..openapi_generated.provider.models.telehealth_request_response import TelehealthRequestResponse
from ..openapi_generated.provider.models.list_encounter_messages_response import ListEncounterMessagesResponse
from ..openapi_generated.provider.models.send_encounter_message_request import SendEncounterMessageRequest
from ..openapi_generated.provider.models.send_encounter_message_response import SendEncounterMessageResponse
from ..openapi_generated.provider.models.practice_availability import PracticeAvailability
from ..openapi_generated.provider.models.practice_availability_response import PracticeAvailabilityResponse
from ..openapi_generated.provider.models.practice_invite_response import PracticeInviteResponse
from ..openapi_generated.provider.models.provider_practice_appointments_response import ProviderPracticeAppointmentsResponse
from ..openapi_generated.provider.models.provider_my_appointments_response import ProviderMyAppointmentsResponse
from ..openapi_generated.provider.models.provider_my_patients_vitals_response import ProviderMyPatientsVitalsResponse
from ..openapi_generated.provider.models.device_catalog_response import DeviceCatalogResponse
from ..openapi_generated.provider.models.order_patient_device_request import OrderPatientDeviceRequest
from ..openapi_generated.provider.models.patient_device import PatientDevice
from ..openapi_generated.provider.models.list_patient_devices_response import ListPatientDevicesResponse
from ..openapi_generated.provider.models.provider_care_plan_response import ProviderCarePlanResponse
from ..openapi_generated.provider.models.update_care_plan_request import UpdateCarePlanRequest


@dataclass
class RegisterPractitionerRequest(ApiModel):
    first_name: str
    last_name: str
    email: str
    password: str
    tenant_id: Optional[str] = None


@dataclass
class PractitionerLoginRequest(ApiModel):
    email: str
    password: str
    tenant_id: str


@dataclass
class VerifyPractitionerEmailRequest(ApiModel):
    # Real backend contract for POST /auth/verify-email is {email, otp, tenant_id}.
    email: str
    otp: str
    tenant_id: str


@dataclass
class ResetPractitionerPasswordRequest(ApiModel):
    email: str
    tenant_id: str


@dataclass
class ConfirmPractitionerPasswordRequest(ApiModel):
    email: str
    new_password: str
    confirmation_code: str
    tenant_id: str


@dataclass
class PractitionerPhoneUpdateRequest(ApiModel):
    phone: str


@dataclass
class PractitionerSmsVerificationRequest(ApiModel):
    otp: str


@dataclass
class PhoneUpdateResponse(ApiModel):
    sms_otp_sent: bool


@dataclass
class Practitioner(ApiModel):
    practitioner_id: str
    fhir_id: Optional[str] = None
    prefix: Optional[str] = None
    first_name: Optional[str] = None
    middle_name: Optional[str] = None
    last_name: Optional[str] = None
    suffix: Optional[str] = None
    credential: Optional[str] = None
    gender: Optional[str] = None
    birth_date: Optional[str] = None
    roles: list[str] = field(default_factory=list)
    specialties: list[str] = field(default_factory=list)
    npi: Optional[str] = None
    identifiers: list[dict[str, Any]] = field(default_factory=list)
    address: Optional[ProviderAddress] = None
    telecom: list[dict[str, Any]] = field(default_factory=list)
    email: Optional[str] = None
    organization_id: Optional[str] = None
    organization_name: Optional[str] = None
    department: Optional[str] = None
    board_certifications: list[dict[str, Any]] = field(default_factory=list)
    medical_school: Optional[str] = None
    graduation_year: Optional[str] = None
    active: Optional[bool] = None
    notes: Optional[str] = None
    photo_binary_id: Optional[str] = None


@dataclass
class PractitionerPhotoUploadUrlResponse(ApiModel):
    upload_url: str
    storage_key: Optional[str] = None
    expires_in: Optional[int] = None


@dataclass
class UploadPractitionerPhotoRequest(ApiModel):
    data: Optional[str] = None
    photo: Optional[str] = None
    content_type: Optional[str] = "image/jpeg"


@dataclass
class UploadPractitionerPhotoResponse(ApiModel):
    binary_id: Optional[str] = None
