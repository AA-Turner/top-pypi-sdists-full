"""Generated snake_case vendor response models.  Do not edit by hand."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Literal, Optional, Set, Tuple, Union

from ...models.base import ApiModel, JsonValue

@dataclass
class SteadyMDPharmacy(ApiModel):
    ncpdp_id: Optional[str] = None
    npi_number: Optional[str] = None
    phone_number: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    zip_code: Optional[str] = None
    address1: Optional[str] = None
    address2: Optional[str] = None
    address3: Optional[str] = None
    is_default: Optional[bool] = None
    store_name: Optional[str] = None
    primary_fax: Optional[str] = None
    is_preferred: Optional[bool] = None

@dataclass
class SteadyMDPharmacyResponse(ApiModel):
    store_name: Optional[str] = None
    address1: Optional[str] = None
    address2: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    zip_code: Optional[str] = None
    primary_phone: Optional[str] = None
    primary_fax: Optional[str] = None
    pharmacy_specialties: Optional[list[str]] = None

@dataclass
class SteadyMDPatient(ApiModel):
    guid: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    address1: Optional[str] = None
    address2: Optional[str] = None
    city: Optional[str] = None
    us_state: Optional[str] = None
    zip_code: Optional[str] = None
    birth_date: Optional[str] = None
    gender: Optional[str] = None
    marital_status: Optional[str] = None

@dataclass
class SteadyMDDiagnosis(ApiModel):
    name: Optional[str] = None
    icd10: Optional[str] = None
    snomed: Optional[str] = None

@dataclass
class SteadyMDPrescription(ApiModel):
    ndc: Optional[str] = None
    status: Optional[str] = None
    refills: Optional[str] = None
    quantity: Optional[str] = None
    days_supply: Optional[str] = None
    directions: Optional[str] = None
    pharmacy_id: Optional[str] = None
    display_name: Optional[str] = None
    written_date: Optional[str] = None
    effective_date: Optional[str] = None
    pharmacy_notes: Optional[str] = None
    dispense_unit_id: Optional[str] = None
    prescription_id: Optional[str] = None
    prescriber_dosespot_id: Optional[str] = None
    no_substitutions: Optional[bool] = None
    patient_medication_id: Optional[str] = None
    dispense_unit_description: Optional[str] = None

@dataclass
class SteadyMDObservation(ApiModel):
    name: Optional[str] = None
    value: Optional[JsonValue] = None
    unit: Optional[str] = None

@dataclass
class SteadyMDLabOrderShort(ApiModel):
    guid: Optional[str] = None

@dataclass
class SteadyMDSignedDocument(ApiModel):
    guid: Optional[str] = None
    document_type: Optional[str] = None
    file: Optional[str] = None
    created_at: Optional[str] = None

@dataclass
class SteadyMDEpisode(ApiModel):
    episode_guid: Optional[str] = None
    episode_uri: Optional[str] = None
    patient_guid: Optional[str] = None
    parents_or_guardians: Optional[list[str]] = None
    diagnosis: Optional[list[JsonValue]] = None
    prescriptions: Optional[list[JsonValue]] = None
    requested_pharmacy: Optional[JsonValue] = None
    prescribed_pharmacies: Optional[list[JsonValue]] = None
    notes: Optional[str] = None
    treatment_plan: Optional[str] = None
    lab_orders: Optional[list[JsonValue]] = None
    observations: Optional[list[JsonValue]] = None
    metadata: Optional[JsonValue] = None
    transition_care_location: Optional[str] = None

@dataclass
class SteadyMDLabRequisitionShort(ApiModel):
    guid: Optional[str] = None
    lab_order_code: Optional[str] = None
    lab_order_name: Optional[str] = None
    lab_result_codes: Optional[list[JsonValue]] = None

@dataclass
class SteadyMDLabRequisition(ApiModel):
    guid: Optional[str] = None
    laboratory: Optional[str] = None
    tests: Optional[list[JsonValue]] = None
    icd10_codes: Optional[list[str]] = None
    status: Optional[str] = None
    episode_guid: Optional[str] = None

@dataclass
class SteadyMDExternalLink(ApiModel):
    label: Optional[str] = None
    link: Optional[str] = None
    link_type: Optional[str] = None

@dataclass
class SteadyMDConsultIssueLink(ApiModel):
    href: Optional[str] = None
    title: Optional[str] = None
    description: Optional[str] = None

@dataclass
class SteadyMDConsult(ApiModel):
    guid: Optional[str] = None
    emr_uri: Optional[str] = None
    us_state: Optional[str] = None
    clinician: Optional[str] = None
    clinician_guid: Optional[str] = None
    consult_type: Optional[str] = None
    consult_definition_guid: Optional[str] = None
    episode_guid: Optional[str] = None
    program_name: Optional[str] = None
    program_guid: Optional[str] = None
    visit_status: Optional[str] = None
    created_at: Optional[str] = None
    appointment_timezone: Optional[str] = None
    appointment_starts_at: Optional[str] = None
    appointment_ends_at: Optional[str] = None
    appointment_starts_at_local_time: Optional[str] = None
    appointment_ends_at_local_time: Optional[str] = None
    appointment_scheduled_starts_at: Optional[str] = None
    appointment_scheduled_ends_at: Optional[str] = None
    is_external: Optional[bool] = None
    is_pediatric: Optional[bool] = None
    is_high_priority: Optional[bool] = None
    is_scheduled: Optional[bool] = None
    external_links: Optional[list[JsonValue]] = None
    reason: Optional[str] = None
    reason_slug: Optional[str] = None
    preferred_clinician: Optional[str] = None
    preferred_clinician_guid: Optional[str] = None
    reason_for_visit: Optional[str] = None
    visit_status_set_at: Optional[str] = None
    program_display_name: Optional[str] = None
    metadata: Optional[JsonValue] = None

@dataclass
class SteadyMDConsultListResponse(ApiModel):
    count: Optional[int] = None
    next: Optional[str] = None
    previous: Optional[str] = None
    results: Optional[list[JsonValue]] = None

@dataclass
class SteadyMDConsultPatientUI(ApiModel):
    url: Optional[str] = None

@dataclass
class SteadyMDAvailableAppointment(ApiModel):
    duration_minutes: Optional[int] = None
    availability: Optional[list[str]] = None

@dataclass
class SteadyMDConsultIssue(ApiModel):
    guid: Optional[str] = None
    consult_guid: Optional[str] = None
    chart_addendum_guid: Optional[str] = None
    level: Optional[str] = None
    status: Optional[str] = None
    description: Optional[str] = None
    links: Optional[list[JsonValue]] = None
    exception: Optional[str] = None

@dataclass
class SteadyMDMessage(ApiModel):
    episode_guid: Optional[str] = None
    is_pleasantry: Optional[bool] = None
    guid: Optional[str] = None
    recipient: Optional[str] = None
    text: Optional[str] = None
    clinician_guid: Optional[str] = None
    sent_at: Optional[str] = None
    created_by: Optional[str] = None

@dataclass
class SteadyMDMessageListResponse(ApiModel):
    count: Optional[int] = None
    next: Optional[str] = None
    previous: Optional[str] = None
    results: Optional[list[JsonValue]] = None

@dataclass
class SteadyMDProgram(ApiModel):
    guid: Optional[str] = None
    name: Optional[str] = None
    description: Optional[str] = None
    identity_verification_type: Optional[str] = None
    consult_types: Optional[list[str]] = None

@dataclass
class SteadyMDProgramListResponse(ApiModel):
    count: Optional[int] = None
    next: Optional[str] = None
    previous: Optional[str] = None
    results: Optional[list[JsonValue]] = None

@dataclass
class SteadyMDConsultOption(ApiModel):
    program_guid: Optional[str] = None
    consult_type: Optional[str] = None
    interaction_mode: Optional[str] = None
    emr_uri: Optional[str] = None
    us_state: Optional[str] = None
    external_links: Optional[list[JsonValue]] = None
    metadata: Optional[JsonValue] = None
    preferred_clinician: Optional[str] = None
    is_scheduled: Optional[bool] = None

@dataclass
class SteadyMDProgramLabTest(ApiModel):
    guid: Optional[str] = None
    laboratory: Optional[str] = None
    lab_order_code: Optional[str] = None
    lab_order_name: Optional[str] = None
    loinc: Optional[str] = None
    description: Optional[str] = None
    cpt_codes: Optional[list[str]] = None
    submission_method: Optional[str] = None
    payment_responsibilities: Optional[list[str]] = None

@dataclass
class SteadyMDClinicianType(ApiModel):
    clinician_type: Optional[str] = None
    suffix: Optional[str] = None

@dataclass
class SteadyMDClinicianLanguage(ApiModel):
    language: Optional[str] = None
    hl7_code: Optional[str] = None

@dataclass
class SteadyMDClinicianQualificationType(ApiModel):
    qualification_display: Optional[str] = None
    qualification_code: Optional[str] = None

@dataclass
class SteadyMDClinicianQualification(ApiModel):
    organization: Optional[str] = None
    organization_type: Optional[str] = None
    qualification_type: Optional[JsonValue] = None

@dataclass
class SteadyMDClinician(ApiModel):
    guid: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    clinician_suffixes: Optional[str] = None
    email: Optional[str] = None
    headshot: Optional[str] = None
    clinician_type: Optional[str] = None
    clinician_types: Optional[list[JsonValue]] = None
    clinician_specialties: Optional[list[str]] = None
    supervisor: Optional[str] = None
    bio: Optional[str] = None
    languages_spoken: Optional[list[JsonValue]] = None
    qualifications: Optional[list[JsonValue]] = None
    npi_number: Optional[str] = None
    npi_data: Optional[JsonValue] = None

@dataclass
class SteadyMDClinicianListResponse(ApiModel):
    count: Optional[int] = None
    next: Optional[str] = None
    previous: Optional[str] = None
    results: Optional[list[JsonValue]] = None

@dataclass
class SteadyMDIntakeObservation(ApiModel):
    name: Optional[str] = None
    value: Optional[JsonValue] = None
    unit: Optional[str] = None

@dataclass
class SteadyMDAnswerOption(ApiModel):
    value_string: Optional[str] = None

@dataclass
class SteadyMDQuestionnaireItem(ApiModel):
    id: Optional[str] = None
    question: Optional[str] = None
    answer: Optional[list[JsonValue]] = None
    type: Optional[str] = None
    answer_type: Optional[str] = None
    answer_option: Optional[list[JsonValue]] = None

@dataclass
class SteadyMDIntakeFile(ApiModel):
    created_at: Optional[str] = None
    url: Optional[str] = None
    kind: Optional[str] = None

@dataclass
class SteadyMDIntake(ApiModel):
    episode_guid: Optional[str] = None
    intake_guid: Optional[str] = None
    observations: Optional[list[JsonValue]] = None
    questionnaire: Optional[list[JsonValue]] = None
    files: Optional[list[JsonValue]] = None
    lab_requisition_guid: Optional[str] = None
    is_draft: Optional[bool] = None

@dataclass
class SteadyMDIntakeListResponse(ApiModel):
    count: Optional[int] = None
    next: Optional[str] = None
    previous: Optional[str] = None
    results: Optional[list[JsonValue]] = None

@dataclass
class SteadyMDLabResultCode(ApiModel):
    result_code: Optional[str] = None
    result_name: Optional[str] = None
    loinc_code: Optional[str] = None
    component_name: Optional[str] = None

@dataclass
class SteadyMDLabResultShort(ApiModel):
    guid: Optional[str] = None
    external_id: Optional[str] = None
    version: Optional[str] = None
    released_at: Optional[str] = None

@dataclass
class SteadyMDLabOrder(ApiModel):
    emr_uri: Optional[str] = None
    guid: Optional[str] = None
    episode_guid: Optional[str] = None
    patient_guid: Optional[str] = None
    lab_order_id: Optional[str] = None
    laboratory: Optional[str] = None
    payment_responsibility: Optional[str] = None
    submission_method: Optional[str] = None
    lab_account_id: Optional[str] = None
    lab_reference_id: Optional[str] = None
    lab_requisitions: Optional[list[JsonValue]] = None
    ordering_clinician: Optional[str] = None
    diagnostic_result_id: Optional[str] = None
    lab_results: Optional[list[JsonValue]] = None

@dataclass
class SteadyMDLabOrderListResponse(ApiModel):
    count: Optional[int] = None
    next: Optional[str] = None
    previous: Optional[str] = None
    results: Optional[list[JsonValue]] = None

@dataclass
class SteadyMDFileAttachment(ApiModel):
    guid: Optional[str] = None
    kind: Optional[str] = None
    description: Optional[str] = None
    file: Optional[str] = None
    checksum: Optional[str] = None
    created_at: Optional[str] = None

@dataclass
class SteadyMDLabInterpretation(ApiModel):
    guid: Optional[str] = None
    coding: Optional[str] = None
    text: Optional[str] = None

@dataclass
class SteadyMDLabReferenceRange(ApiModel):
    guid: Optional[str] = None
    low: Optional[float] = None
    high: Optional[float] = None
    unit: Optional[str] = None
    text: Optional[str] = None

@dataclass
class SteadyMDPlaceOfService(ApiModel):
    name: Optional[str] = None
    address1: Optional[str] = None
    address2: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    zip: Optional[str] = None
    phone_number: Optional[str] = None
    director: Optional[str] = None
    license: Optional[str] = None
    code: Optional[str] = None

@dataclass
class SteadyMDLabResultObservation(ApiModel):
    guid: Optional[str] = None
    lab_requisition_guid: Optional[str] = None
    status: Optional[str] = None
    code: Optional[str] = None
    code_text: Optional[str] = None
    value: Optional[str] = None
    unit: Optional[str] = None
    abnormal_flag: Optional[str] = None
    lab_order_code: Optional[str] = None
    lab_order_name: Optional[str] = None
    interpretations: Optional[list[JsonValue]] = None
    reference_ranges: Optional[list[JsonValue]] = None
    effective_at: Optional[str] = None
    issued_at: Optional[str] = None
    collected_at: Optional[str] = None
    received_at: Optional[str] = None
    place_of_service_code: Optional[str] = None
    report_comments: Optional[str] = None

@dataclass
class SteadyMDLabResult(ApiModel):
    guid: Optional[str] = None
    external_id: Optional[str] = None
    status: Optional[str] = None
    accession_number: Optional[str] = None
    version: Optional[str] = None
    released_at: Optional[str] = None
    abnormal_flag: Optional[str] = None
    priority: Optional[str] = None
    observations: Optional[list[JsonValue]] = None
    has_invalid_observations: Optional[bool] = None
    intake_guid: Optional[str] = None
    places_of_service: Optional[list[JsonValue]] = None
    conclusion: Optional[str] = None

@dataclass
class SteadyMDLabResultListResponse(ApiModel):
    count: Optional[int] = None
    next: Optional[str] = None
    previous: Optional[str] = None
    results: Optional[list[JsonValue]] = None

@dataclass
class SteadyMDIdentityClaim(ApiModel):
    claim_type: Optional[str] = None
    claimed_by_name: Optional[str] = None
    episode_guid: Optional[str] = None
    patient_consent_guid: Optional[str] = None
    metadata: Optional[JsonValue] = None
