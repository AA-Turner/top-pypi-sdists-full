from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional

from ..base import ApiModel
from .auth import LoginRequest, RegisterFieldAgentRequest, VerifyOtpRequest
from .patient import PatientName
from ..openapi_generated.fieldagent.models.address import Address as FieldAgentAddress
from ..openapi_generated.fieldagent.models.update_agent_request import (
    UpdateAgentRequest as UpdateFieldAgentRequest,
)
from ..openapi_generated.fieldagent.models.reset_password_request import ResetPasswordRequest


@dataclass
class ConfirmFieldAgentPasswordRequest(ApiModel):
    email: str
    new_password: str
    confirmation_code: str


@dataclass
class FieldAgent(ApiModel):
    agent_id: str
    fhir_person_id: str
    idp_subject: str
    tenant_id: str
    email: str
    first_name: str
    last_name: str
    title: Optional[str] = None
    phone: Optional[str] = None
    badge_number: Optional[str] = None
    license_number: Optional[str] = None
    department: Optional[str] = None
    organization: Optional[str] = None
    address: Optional[FieldAgentAddress] = None
    status: Optional[str] = None
    photo_binary_id: Optional[str] = None


@dataclass
class FieldAgentDashboardCounts(ApiModel):
    patients: int
    tests: int
    test_results: int


@dataclass
class FieldAgentDashboardResponse(ApiModel):
    agent_id: str
    date: str
    counts: FieldAgentDashboardCounts
    assigned_patients: list[Any] = field(default_factory=list)
    recent_encounters: list[Any] = field(default_factory=list)
    pending_tasks: list[Any] = field(default_factory=list)
    alerts: list[Any] = field(default_factory=list)
    summary: Optional[FieldAgentDashboardCounts] = None


@dataclass
class ListAgentPatientsQuery(ApiModel):
    created_by: Optional[str] = None
    limit: Optional[int] = None
    family: Optional[str] = None
    given: Optional[str] = None
    page_token: Optional[str] = None


@dataclass
class AgentPatientSummary(ApiModel):
    patient_id: str
    fhir_id: str
    mrn: str
    name: PatientName
    created_by: str


@dataclass
class ListAgentPatientsResponse(ApiModel):
    patients: list[AgentPatientSummary]
    total: int
    next_page_token: Optional[str]
    created_by: Optional[str] = None


@dataclass
class ListAgentEncountersQuery(ApiModel):
    limit: Optional[int] = None
    patient_id: Optional[str] = None
    status: Optional[str] = None
    created_by: Optional[str] = None


@dataclass
class AgentEncounterSummary(ApiModel):
    fhir_id: str
    patient_id: str
    status: str
    encounter_class: str


@dataclass
class ListAgentEncountersResponse(ApiModel):
    encounters: list[AgentEncounterSummary]
    total: int


@dataclass
class OnboardPatientRequest(ApiModel):
    patient: dict  # first_name, last_name, email, date_of_birth required; password (auto-generated if omitted), phone, sex_at_birth optional — same fields as POST /auth/register
    tenant_id: Optional[str] = None  # defaults to the calling field agent's own tenant
    encounter: Optional[dict] = None  # fields accepted by POST /encounters; patient_id and created_by are populated automatically
    vitals: Optional[dict] = None  # temperature, weight_kg, height_cm, heart_rate, systolic, diastolic, oxygen_saturation
    # Either questionnaire_id (an existing Questionnaire) or definition (create one inline —
    # {name (required), title, items[]} — same shape as POST /questionnaires on the Patient
    # API) is required. When definition is given, the Questionnaire is created first and its
    # fhir_id is used for the response. status, items[] (answers) — same shape as
    # POST /questionnaires/{id}/responses.
    questionnaire: Optional[dict] = None


@dataclass
class OnboardPatientStepResult(ApiModel):
    status: str  # 'success', 'failed', or 'skipped'
    error: Optional[str] = None


@dataclass
class OnboardPatientPatientStepResult(ApiModel):
    status: str
    error: Optional[str] = None
    idp_subject: Optional[str] = None
    fhir_patient_id: Optional[str] = None
    telehealth_id: Optional[int] = None
    email_otp_sent: Optional[bool] = None
    email_verified: Optional[bool] = None
    temp_password_generated: Optional[bool] = None


@dataclass
class OnboardPatientEncounterStepResult(ApiModel):
    status: str
    error: Optional[str] = None
    fhir_id: Optional[str] = None


@dataclass
class OnboardPatientVitalsStepResult(ApiModel):
    status: str
    error: Optional[str] = None
    observation_count: Optional[int] = None


@dataclass
class OnboardPatientQuestionnaireStepResult(ApiModel):
    status: str
    error: Optional[str] = None
    fhir_id: Optional[str] = None
    # fhir_id of the Questionnaire used — either the supplied questionnaire_id,
    # or the one just created from questionnaire['definition'].
    questionnaire_fhir_id: Optional[str] = None


@dataclass
class OnboardPatientResponse(ApiModel):
    overall_status: str  # 'completed', 'partial', or 'failed'
    patient: OnboardPatientPatientStepResult
    encounter: OnboardPatientEncounterStepResult
    vitals: OnboardPatientVitalsStepResult
    questionnaire_response: OnboardPatientQuestionnaireStepResult
