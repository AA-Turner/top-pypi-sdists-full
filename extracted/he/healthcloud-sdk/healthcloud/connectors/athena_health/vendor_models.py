"""Generated snake_case vendor response models.  Do not edit by hand."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Literal, Optional, Set, Tuple, Union

from ...models.base import ApiModel, JsonValue

@dataclass
class AthenaAddress(ApiModel):
    line1: Optional[str] = None
    line2: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    zip: Optional[str] = None
    country: Optional[str] = None

@dataclass
class AthenaAllergyReaction(ApiModel):
    reaction: Optional[str] = None
    snomed_code: Optional[str] = None
    severity: Optional[str] = None
    severity_snomed_code: Optional[str] = None

@dataclass
class AthenaObservation(ApiModel):
    name: Optional[str] = None
    value: Optional[JsonValue] = None
    units: Optional[str] = None
    reference_range: Optional[str] = None
    abnormal_flag: Optional[str] = None
    loinc: Optional[str] = None
    status: Optional[str] = None
    note: Optional[str] = None

@dataclass
class AthenaPolicyholder(ApiModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    sex: Optional[str] = None

@dataclass
class AthenaCareTeamMember(ApiModel):
    name: Optional[str] = None
    role: Optional[str] = None
    provider_id: Optional[str] = None
    clinical_provider_id: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[AthenaAddress] = None

@dataclass
class AthenaFamilyRelative(ApiModel):
    relation: Optional[str] = None
    relation_key_id: Optional[str] = None
    note: Optional[str] = None
    problems: Optional[list[JsonValue]] = None

@dataclass
class AthenaPatient(ApiModel):
    patient_id: Optional[str] = None
    first_name: Optional[str] = None
    middle_name: Optional[str] = None
    last_name: Optional[str] = None
    date_of_birth: Optional[str] = None
    sex: Optional[str] = None
    email: Optional[str] = None
    home_phone: Optional[str] = None
    mobile_phone: Optional[str] = None
    address: Optional[AthenaAddress] = None
    ssn: Optional[str] = None
    race: Optional[JsonValue] = None
    ethnicity: Optional[JsonValue] = None
    department_id: Optional[str] = None
    primary_department_id: Optional[str] = None
    status: Optional[str] = None
    deceased: Optional[JsonValue] = None
    last_updated: Optional[str] = None

@dataclass
class AthenaAppointment(ApiModel):
    appointment_id: Optional[str] = None
    patient_id: Optional[str] = None
    provider_id: Optional[str] = None
    department_id: Optional[str] = None
    date: Optional[str] = None
    start_time: Optional[str] = None
    scheduled_datetime: Optional[str] = None
    duration: Optional[JsonValue] = None
    status: Optional[str] = None
    appointment_type: Optional[str] = None
    appointment_type_id: Optional[str] = None
    patient_appointment_type_name: Optional[str] = None
    copay: Optional[JsonValue] = None
    last_modified: Optional[str] = None

@dataclass
class AthenaAppointmentReason(ApiModel):
    reason_id: Optional[str] = None
    reason: Optional[str] = None
    reason_type: Optional[str] = None
    description: Optional[str] = None

@dataclass
class AthenaAppointmentSlot(ApiModel):
    appointment_id: Optional[str] = None
    department_id: Optional[str] = None
    provider_id: Optional[str] = None
    date: Optional[str] = None
    start_time: Optional[str] = None
    duration: Optional[JsonValue] = None
    appointment_type: Optional[str] = None
    appointment_type_id: Optional[str] = None
    reason_ids: Optional[JsonValue] = None

@dataclass
class AthenaTelehealthDeeplink(ApiModel):
    url: Optional[str] = None
    expiration: Optional[str] = None

@dataclass
class AthenaMedication(ApiModel):
    medication_entry_id: Optional[str] = None
    medication_id: Optional[str] = None
    name: Optional[str] = None
    sig: Optional[str] = None
    is_structured_sig: Optional[JsonValue] = None
    therapeutic_class: Optional[str] = None
    organ_class: Optional[str] = None
    is_safe_to_renew: Optional[JsonValue] = None
    source_name: Optional[str] = None
    created_by: Optional[str] = None
    events: Optional[list[JsonValue]] = None

@dataclass
class AthenaAllergy(ApiModel):
    allergy_id: Optional[str] = None
    allergen_id: Optional[str] = None
    allergen_name: Optional[str] = None
    onset_date: Optional[str] = None
    deactivate_date: Optional[str] = None
    criticality: Optional[str] = None
    note: Optional[str] = None
    categories: Optional[list[JsonValue]] = None
    rxnorm_code: Optional[str] = None
    rxnorm_description: Optional[str] = None
    reactions: Optional[list[AthenaAllergyReaction]] = None
    last_modified: Optional[str] = None
    last_modified_by: Optional[str] = None

@dataclass
class AthenaProblem(ApiModel):
    problem_id: Optional[str] = None
    name: Optional[str] = None
    snomed_code: Optional[str] = None
    icd_codes: Optional[list[JsonValue]] = None
    status: Optional[str] = None
    onset_date: Optional[str] = None
    note: Optional[str] = None
    laterality: Optional[str] = None
    events: Optional[list[JsonValue]] = None

@dataclass
class AthenaVital(ApiModel):
    vital_id: Optional[str] = None
    clinical_element_id: Optional[str] = None
    value: Optional[JsonValue] = None
    units: Optional[str] = None
    reading_taken_datetime: Optional[str] = None
    source_name: Optional[str] = None
    readings: Optional[list[JsonValue]] = None

@dataclass
class AthenaLabResult(ApiModel):
    lab_result_id: Optional[str] = None
    loinc: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None
    priority: Optional[JsonValue] = None
    result_category: Optional[str] = None
    order_type: Optional[str] = None
    document_class: Optional[str] = None
    assigned_to: Optional[str] = None
    department_id: Optional[str] = None
    created_datetime: Optional[str] = None
    last_modified_datetime: Optional[str] = None
    observations: Optional[list[AthenaObservation]] = None

@dataclass
class AthenaLabAnalyte(ApiModel):
    analyte_id: Optional[str] = None
    name: Optional[str] = None
    value: Optional[JsonValue] = None
    units: Optional[str] = None
    reference_range: Optional[str] = None
    abnormal_flag: Optional[str] = None
    loinc: Optional[str] = None
    status: Optional[str] = None
    note: Optional[str] = None

@dataclass
class AthenaImmunization(ApiModel):
    vaccine_id: Optional[str] = None
    cvx: Optional[str] = None
    name: Optional[str] = None
    administered_date: Optional[str] = None
    status: Optional[str] = None
    route: Optional[str] = None
    dose: Optional[JsonValue] = None
    lot_number: Optional[str] = None

@dataclass
class AthenaSocialHistory(ApiModel):
    templates: Optional[list[JsonValue]] = None
    questions: Optional[list[JsonValue]] = None

@dataclass
class AthenaFamilyHistory(ApiModel):
    relatives: Optional[list[AthenaFamilyRelative]] = None

@dataclass
class AthenaProcedure(ApiModel):
    procedure_id: Optional[str] = None
    procedure_code: Optional[str] = None
    procedure_date: Optional[str] = None
    description: Optional[str] = None
    note: Optional[str] = None

@dataclass
class AthenaHealthHistoryQuestion(ApiModel):
    question_id: Optional[str] = None
    question: Optional[str] = None
    answer: Optional[JsonValue] = None
    specialty: Optional[str] = None
    patient_facing: Optional[JsonValue] = None
    input_type: Optional[str] = None

@dataclass
class AthenaGynHistory(ApiModel):
    questions: Optional[list[JsonValue]] = None

@dataclass
class AthenaPerinatalHistory(ApiModel):
    birth_history: Optional[list[JsonValue]] = None
    prenatal_history: Optional[list[JsonValue]] = None

@dataclass
class AthenaGpal(ApiModel):
    gpal_score: Optional[str] = None

@dataclass
class AthenaCancerCase(ApiModel):
    cancer_case_id: Optional[str] = None
    type: Optional[str] = None
    status: Optional[str] = None
    diagnosis_date: Optional[str] = None
    note: Optional[str] = None

@dataclass
class AthenaCareTeam(ApiModel):
    members: Optional[list[AthenaCareTeamMember]] = None

@dataclass
class AthenaDocument(ApiModel):
    document_id: Optional[str] = None
    document_class: Optional[str] = None
    document_subclass: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None
    priority: Optional[JsonValue] = None
    department_id: Optional[str] = None
    assigned_to: Optional[str] = None
    created_datetime: Optional[str] = None
    pages: Optional[list[JsonValue]] = None

@dataclass
class AthenaPrescription(ApiModel):
    prescription_id: Optional[str] = None
    medication: Optional[str] = None
    sig: Optional[str] = None
    quantity: Optional[JsonValue] = None
    refills: Optional[JsonValue] = None
    status: Optional[str] = None
    provider_id: Optional[str] = None
    created_date: Optional[str] = None

@dataclass
class AthenaReferral(ApiModel):
    referral_id: Optional[str] = None
    status: Optional[str] = None
    specialty: Optional[str] = None
    provider_id: Optional[str] = None
    clinical_provider_id: Optional[str] = None
    created_date: Optional[str] = None
    note: Optional[str] = None

@dataclass
class AthenaInsurance(ApiModel):
    insurance_id: Optional[str] = None
    package_id: Optional[str] = None
    plan_name: Optional[str] = None
    member_id: Optional[str] = None
    type: Optional[str] = None
    sequence_number: Optional[JsonValue] = None
    eligibility_status: Optional[str] = None
    relationship_to_insured: Optional[str] = None
    irc_name: Optional[str] = None
    policyholder: Optional[AthenaPolicyholder] = None
    created: Optional[str] = None
    last_updated: Optional[str] = None

@dataclass
class AthenaConsent(ApiModel):
    patient_signature: Optional[JsonValue] = None
    insured_signature: Optional[JsonValue] = None
    privacy_notice: Optional[JsonValue] = None
    checkboxes_configured: Optional[JsonValue] = None
    patient_id: Optional[str] = None

@dataclass
class AthenaPortalAccess(ApiModel):
    status: Optional[str] = None
    registered: Optional[JsonValue] = None
    family_registered: Optional[JsonValue] = None
    terms_accepted: Optional[JsonValue] = None
    blocked_failed_logins: Optional[JsonValue] = None
    family_blocked_failed_logins: Optional[JsonValue] = None
    entity_to_display: Optional[JsonValue] = None
    no_portal: Optional[JsonValue] = None

@dataclass
class AthenaImage(ApiModel):
    image: Optional[str] = None

@dataclass
class AthenaPharmacy(ApiModel):
    clinical_provider_id: Optional[str] = None
    name: Optional[str] = None
    address: Optional[AthenaAddress] = None
    phone: Optional[str] = None
    fax: Optional[str] = None
    accept_fax: Optional[JsonValue] = None
    default: Optional[JsonValue] = None

@dataclass
class AthenaClinicalProvider(ApiModel):
    clinical_provider_id: Optional[str] = None
    name: Optional[str] = None
    address: Optional[AthenaAddress] = None
    phone: Optional[str] = None
    fax: Optional[str] = None
    has_compendium: Optional[JsonValue] = None
    npi: Optional[str] = None

@dataclass
class AthenaMessage(ApiModel):
    message_id: Optional[str] = None
    thread_id: Optional[str] = None
    subject: Optional[str] = None
    body: Optional[str] = None
    from_: Optional[str] = None
    to: Optional[str] = None
    priority: Optional[JsonValue] = None
    status: Optional[str] = None
    created_datetime: Optional[str] = None

@dataclass
class AthenaEncounter(ApiModel):
    encounter_id: Optional[str] = None
    chart_id: Optional[str] = None
    appointment_id: Optional[str] = None
    patient_id: Optional[str] = None
    department_id: Optional[str] = None
    provider_id: Optional[str] = None
    provider_first_name: Optional[str] = None
    provider_phone: Optional[str] = None
    encounter_date: Optional[str] = None
    encounter_type: Optional[str] = None
    encounter_visit_name: Optional[str] = None
    stage: Optional[str] = None
    status: Optional[str] = None
    patient_status: Optional[str] = None
    patient_status_id: Optional[str] = None
    patient_location: Optional[str] = None
    appointment_start_date: Optional[str] = None
    last_updated: Optional[str] = None
    diagnoses: Optional[list[JsonValue]] = None

@dataclass
class AthenaEncounterDiagnosis(ApiModel):
    diagnosis_id: Optional[str] = None
    snomed_code: Optional[str] = None
    description: Optional[str] = None
    note: Optional[str] = None
    ranking: Optional[JsonValue] = None
    icd_codes: Optional[list[JsonValue]] = None
    supports_laterality: Optional[JsonValue] = None
    imo_diagnosis_list: Optional[list[JsonValue]] = None

@dataclass
class AthenaEncounterReasons(ApiModel):
    reasons: Optional[list[dict[str, JsonValue]]] = None
    note: Optional[str] = None
    note_last_modified_datetime: Optional[str] = None
    note_last_modified_user: Optional[str] = None

@dataclass
class AthenaHpi(ApiModel):
    summary_text: Optional[str] = None
    questions: Optional[list[JsonValue]] = None
    templates: Optional[list[JsonValue]] = None

@dataclass
class AthenaReviewOfSystems(ApiModel):
    summary_text: Optional[str] = None
    well_child_summary_text: Optional[str] = None
    questions: Optional[list[JsonValue]] = None

@dataclass
class AthenaQuestionnaireScreener(ApiModel):
    screener_id: Optional[str] = None
    name: Optional[str] = None
    score: Optional[JsonValue] = None
    document_ids: Optional[list[JsonValue]] = None
    administered_datetime: Optional[str] = None
    questions: Optional[list[JsonValue]] = None

@dataclass
class AthenaProvider(ApiModel):
    provider_id: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    display_name: Optional[str] = None
    scheduling_name: Optional[str] = None
    username: Optional[str] = None
    specialty: Optional[str] = None
    specialty_id: Optional[str] = None
    provider_type: Optional[str] = None
    provider_type_id: Optional[str] = None
    npi: Optional[str] = None
    entity_type: Optional[str] = None
    billable: Optional[JsonValue] = None
    home_department: Optional[str] = None

@dataclass
class AthenaDepartment(ApiModel):
    department_id: Optional[str] = None
    name: Optional[str] = None
    address: Optional[AthenaAddress] = None
    phone: Optional[str] = None
    timezone_name: Optional[str] = None
    timezone_offset: Optional[JsonValue] = None
    place_of_service_type_id: Optional[str] = None
    place_of_service_type_name: Optional[str] = None
    provider_group_id: Optional[str] = None
    provider_group_name: Optional[str] = None
    latitude: Optional[JsonValue] = None
    longitude: Optional[JsonValue] = None

@dataclass
class AthenaPractice(ApiModel):
    practice_id: Optional[str] = None
    name: Optional[str] = None
    experience_mode: Optional[str] = None
    go_live_date: Optional[str] = None
    has_clinicals: Optional[JsonValue] = None
    has_collector: Optional[JsonValue] = None
    has_communicator: Optional[JsonValue] = None
    ccm_enabled: Optional[JsonValue] = None
    nsa_enabled: Optional[JsonValue] = None

@dataclass
class AthenaClaim(ApiModel):
    claim_id: Optional[str] = None
    patient_id: Optional[str] = None
    provider_id: Optional[str] = None
    department_id: Optional[str] = None
    status: Optional[str] = None
    service_date: Optional[str] = None
    total_charge: Optional[JsonValue] = None
    balance: Optional[JsonValue] = None

@dataclass
class AthenaSubscription(ApiModel):
    status: Optional[str] = None
    subscriptions: Optional[list[JsonValue]] = None
    department_ids: Optional[list[JsonValue]] = None

@dataclass
class AthenaFhirBundle(ApiModel):
    resource_type: Optional[str] = None
    id: Optional[str] = None
    type: Optional[str] = None
    total: Optional[JsonValue] = None
    link: Optional[list[JsonValue]] = None
    entries: Optional[list[JsonValue]] = None

@dataclass
class AthenaReferenceItem(ApiModel):
    code: Optional[str] = None
    name: Optional[str] = None
    description: Optional[str] = None

@dataclass
class AthenaOperationResult(ApiModel):
    success: Optional[bool] = None
    error: Optional[str] = None
    ids: Optional[dict[str, JsonValue]] = None
    raw: Optional[dict[str, JsonValue]] = None
