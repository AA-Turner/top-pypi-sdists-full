"""Generated snake_case vendor response models.  Do not edit by hand."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Literal, Optional, Set, Tuple, Union

from ...models.base import ApiModel, JsonValue

@dataclass
class HealthieMessage(ApiModel):
    field: Optional[str] = None
    message: Optional[str] = None

@dataclass
class HealthieLocation(ApiModel):
    id: Optional[str] = None
    name: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    zip: Optional[str] = None
    line1: Optional[str] = None
    line2: Optional[str] = None
    country: Optional[str] = None

@dataclass
class HealthieIcdCode(ApiModel):
    id: Optional[str] = None
    code: Optional[str] = None
    description: Optional[str] = None

@dataclass
class HealthieDiagnosis(ApiModel):
    id: Optional[str] = None
    active: Optional[bool] = None
    primary: Optional[bool] = None
    display_name: Optional[str] = None
    end_date: Optional[str] = None
    first_symptom_date: Optional[str] = None
    icd_code: Optional[HealthieIcdCode] = None
    icd_code_id: Optional[str] = None
    custom_module_id: Optional[str] = None
    icd_codes_cms1500s_id: Optional[str] = None
    icd_codes_super_bill_id: Optional[str] = None
    updated_at: Optional[str] = None
    user_id: Optional[str] = None
    code: Optional[str] = None
    description: Optional[str] = None

@dataclass
class HealthieProblem(ApiModel):
    id: Optional[str] = None
    code: Optional[str] = None
    name: Optional[str] = None
    requires_consolidation: Optional[bool] = None

@dataclass
class HealthieImmunization(ApiModel):
    id: Optional[str] = None
    additional_notes: Optional[str] = None
    cvx_code: Optional[str] = None
    received_at: Optional[str] = None
    status: Optional[str] = None
    user_id: Optional[str] = None
    vaccine_name: Optional[str] = None

@dataclass
class HealthiePharmacy(ApiModel):
    id: Optional[str] = None
    name: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    zip: Optional[str] = None
    line1: Optional[str] = None
    line2: Optional[str] = None
    phone_number: Optional[str] = None
    latitude: Optional[str] = None
    longitude: Optional[str] = None

@dataclass
class HealthieInsurancePlan(ApiModel):
    id: Optional[str] = None
    payer_name: Optional[str] = None
    payer_id: Optional[str] = None
    name_and_id: Optional[str] = None
    is_accepted: Optional[bool] = None

@dataclass
class HealthiePolicy(ApiModel):
    id: Optional[str] = None
    insurance_plan: Optional[HealthieInsurancePlan] = None
    holder_relationship: Optional[str] = None
    group_num: Optional[str] = None
    num: Optional[str] = None
    insurance_billing_method: Optional[str] = None
    copay_value: Optional[str] = None
    coinsurance_value: Optional[str] = None

@dataclass
class HealthieTag(ApiModel):
    id: Optional[str] = None
    name: Optional[str] = None
    tagged_users: Optional[list['HealthieUser']] = None
    user: Optional['HealthieUser'] = None

@dataclass
class HealthieUser(ApiModel):
    id: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    name: Optional[str] = None
    full_name: Optional[str] = None
    email: Optional[str] = None
    skipped_email: Optional[bool] = None
    phone_number: Optional[str] = None
    dietitian_id: Optional[str] = None
    user_group_id: Optional[str] = None
    record_identifier: Optional[str] = None
    additional_record_identifier: Optional[str] = None
    height: Optional[str] = None
    dob: Optional[str] = None
    sex: Optional[str] = None
    gender: Optional[str] = None
    location: Optional[HealthieLocation] = None
    locations: Optional[list[HealthieLocation]] = None
    active_tags: Optional[list[HealthieTag]] = None
    policies: Optional[list[HealthiePolicy]] = None
    diagnoses: Optional[list[HealthieDiagnosis]] = None
    problems: Optional[list[HealthieProblem]] = None
    next_appt_date: Optional[str] = None
    set_password_link: Optional[str] = None
    has_api_access: Optional[bool] = None
    active_status: Optional[str] = None
    legal_name: Optional[str] = None
    gender_identity: Optional[str] = None
    is_patient: Optional[bool] = None
    is_owner: Optional[bool] = None
    third_party_source: Optional[str] = None
    immunizations: Optional[list[HealthieImmunization]] = None
    default_pharmacy: Optional[HealthiePharmacy] = None

@dataclass
class HealthieApiKeyObject(ApiModel):
    id: Optional[str] = None
    created_at: Optional[str] = None
    displayable_key: Optional[str] = None
    name: Optional[str] = None

@dataclass
class HealthieAppointmentType(ApiModel):
    id: Optional[str] = None
    name: Optional[str] = None
    length: Optional[str] = None
    is_group: Optional[bool] = None
    bookable_by_groups: Optional[bool] = None
    bookable_without_group: Optional[bool] = None
    available_contact_types: Optional[list[str]] = None
    is_waitlist_enabled: Optional[bool] = None
    clients_can_book: Optional[bool] = None
    insurance_billing_enabled: Optional[bool] = None

@dataclass
class HealthieAppointmentLocation(ApiModel):
    id: Optional[str] = None
    location: Optional[str] = None

@dataclass
class HealthieAppointmentSetting(ApiModel):
    id: Optional[str] = None
    buffer: Optional[str] = None
    minimum_advance_cancel_time: Optional[str] = None
    minimum_advance_reschedule_time: Optional[str] = None
    minimum_advance_schedule_time: Optional[str] = None
    end_reminder_one_hour_before: Optional[bool] = None
    ask_clients_to_confirm: Optional[bool] = None
    allow_clients_to_cancel_appt: Optional[bool] = None
    allow_clients_to_reschedule_appt: Optional[bool] = None
    allow_past_appointment_rescheduling: Optional[bool] = None
    confirm_by_default: Optional[bool] = None
    auto_invoicing: Optional[bool] = None
    calendar_interval: Optional[str] = None
    cant_cancel_message: Optional[str] = None
    cant_reschedule_message: Optional[str] = None
    appointment_locations: Optional[list[HealthieAppointmentLocation]] = None

@dataclass
class HealthieRecurringAppointment(ApiModel):
    id: Optional[str] = None
    repeat_interval: Optional[str] = None
    repeat_times: Optional[str] = None
    join_all: Optional[bool] = None
    previous_recurring_appointment_id: Optional[str] = None

@dataclass
class HealthieAppointmentAttendee(ApiModel):
    id: Optional[str] = None
    full_name: Optional[str] = None
    first_name: Optional[str] = None
    avatar_url: Optional[str] = None
    phone_number: Optional[str] = None
    user: Optional[HealthieUser] = None
    confirmed: Optional[bool] = None

@dataclass
class HealthieAppointment(ApiModel):
    id: Optional[str] = None
    date: Optional[str] = None
    start: Optional[str] = None
    end: Optional[str] = None
    length: Optional[str] = None
    contact_type: Optional[str] = None
    location: Optional[str] = None
    status: Optional[str] = None
    pm_status: Optional[str] = None
    appointment_type: Optional[HealthieAppointmentType] = None
    appointment_type_id: Optional[str] = None
    provider: Optional[HealthieUser] = None
    user: Optional[HealthieUser] = None
    attendees: Optional[list[HealthieAppointmentAttendee]] = None
    zoom_meeting_id: Optional[str] = None
    zoom_join_url: Optional[str] = None
    notes: Optional[str] = None
    form_answer_group: Optional[JsonValue] = None
    filled_embed_form: Optional[JsonValue] = None
    recurring_appointment_id: Optional[str] = None
    current_position_in_recurring_series: Optional[str] = None
    recurring_appointment: Optional[HealthieRecurringAppointment] = None

@dataclass
class HealthieAvailability(ApiModel):
    id: Optional[str] = None
    day_of_week: Optional[str] = None
    duration_string: Optional[str] = None
    is_repeating: Optional[bool] = None
    range_start: Optional[str] = None
    range_end: Optional[str] = None
    resource_id: Optional[str] = None
    timezone_abbr: Optional[str] = None
    user: Optional[HealthieUser] = None

@dataclass
class HealthiePotentialAppointmentSlot(ApiModel):
    user_id: Optional[str] = None
    date: Optional[str] = None
    appointment_id: Optional[str] = None
    is_fully_booked: Optional[bool] = None
    has_waitlist_enabled: Optional[bool] = None

@dataclass
class HealthieAppointmentBookingWarning(ApiModel):
    category: Optional[str] = None
    subtitle: Optional[str] = None
    potential_issues: Optional[list[str]] = None
    potential_issue_ids: Optional[list[str]] = None

@dataclass
class HealthieBillingItem(ApiModel):
    id: Optional[str] = None
    amount_paid: Optional[str] = None
    currency: Optional[str] = None
    note: Optional[str] = None
    created_at: Optional[str] = None
    failure_reason: Optional[str] = None
    payment_medium: Optional[str] = None
    sender: Optional[HealthieUser] = None
    recipient: Optional[HealthieUser] = None
    provider: Optional[HealthieUser] = None

@dataclass
class HealthieInvoice(ApiModel):
    id: Optional[str] = None
    price: Optional[str] = None
    status: Optional[str] = None
    invoice_id: Optional[str] = None
    details: Optional[str] = None
    currency: Optional[str] = None
    invoice_type: Optional[str] = None
    debt: Optional[str] = None
    notes: Optional[str] = None
    is_manually_paid: Optional[bool] = None
    date_to_show: Optional[str] = None
    billing_item_id: Optional[str] = None
    billing_items: Optional[list[HealthieBillingItem]] = None
    recipient: Optional[HealthieUser] = None
    sender: Optional[HealthieUser] = None
    requested_payer: Optional[HealthieUser] = None

@dataclass
class HealthieOfferingIncludes(ApiModel):
    id: Optional[str] = None
    quantity: Optional[str] = None
    is_repeating: Optional[bool] = None
    appointment_type: Optional[HealthieAppointmentType] = None

@dataclass
class HealthieOffering(ApiModel):
    id: Optional[str] = None
    name: Optional[str] = None
    price: Optional[str] = None
    currency: Optional[str] = None
    billing_frequency: Optional[str] = None
    first_time_payment: Optional[str] = None
    initial_payment_amount: Optional[str] = None
    initial_price_with_taxes: Optional[str] = None
    repeat_times: Optional[str] = None
    show_offering: Optional[bool] = None
    archived: Optional[bool] = None
    visibility_status: Optional[str] = None
    offering_includes: Optional[list[HealthieOfferingIncludes]] = None

@dataclass
class HealthieInsurancePayment(ApiModel):
    id: Optional[str] = None
    paid_date: Optional[str] = None
    paid_amount: Optional[str] = None
    payer_name: Optional[str] = None
    npi: Optional[str] = None
    ach_check_number: Optional[str] = None
    deposit_status: Optional[str] = None
    source: Optional[str] = None
    era_id: Optional[str] = None
    created_by_id: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

@dataclass
class HealthieInsurancePaymentPageInfo(ApiModel):
    has_next_page: Optional[bool] = None
    end_cursor: Optional[str] = None

@dataclass
class HealthieInsurancePaymentConnection(ApiModel):
    page_info: Optional[HealthieInsurancePaymentPageInfo] = None
    total_count: Optional[str] = None
    nodes: Optional[list[HealthieInsurancePayment]] = None

@dataclass
class HealthieStripeCustomerDetail(ApiModel):
    id: Optional[str] = None
    card_type_label: Optional[str] = None
    is_default: Optional[bool] = None

@dataclass
class HealthieAcceptedInsurancePlan(ApiModel):
    id: Optional[str] = None
    insurance_plan: Optional[HealthieInsurancePlan] = None

@dataclass
class HealthieSuperBill(ApiModel):
    id: Optional[str] = None
    provider_name: Optional[str] = None
    patient_name: Optional[str] = None
    amount_paid: Optional[str] = None
    balance_due: Optional[str] = None
    total_fee: Optional[str] = None
    status: Optional[str] = None
    service_date: Optional[str] = None
    provider: Optional[HealthieUser] = None
    patient: Optional[HealthieUser] = None

@dataclass
class HealthieCms1500(ApiModel):
    id: Optional[str] = None
    orig_ref_number: Optional[str] = None
    primary_plan_name: Optional[str] = None
    amount_paid: Optional[str] = None
    amount_reimbursed: Optional[str] = None
    status: Optional[str] = None
    patient: Optional[HealthieUser] = None
    service_location_id: Optional[str] = None
    client_sig_on_file: Optional[bool] = None

@dataclass
class HealthieCustomModule(ApiModel):
    id: Optional[str] = None
    label: Optional[str] = None
    sublabel: Optional[str] = None
    hipaa_name: Optional[str] = None
    options: Optional[str] = None
    options_array: Optional[list[str]] = None
    mod_type: Optional[str] = None
    required: Optional[bool] = None

@dataclass
class HealthieCustomModuleForm(ApiModel):
    id: Optional[str] = None
    name: Optional[str] = None
    has_matrix_field: Optional[bool] = None
    prefill: Optional[bool] = None
    is_video: Optional[bool] = None
    use_for_charting: Optional[bool] = None
    use_for_program: Optional[bool] = None
    has_non_readonly_modules: Optional[bool] = None
    is_archived: Optional[bool] = None
    uploaded_by_healthie_team: Optional[bool] = None
    custom_modules: Optional[list[HealthieCustomModule]] = None

@dataclass
class HealthieFormAnswer(ApiModel):
    id: Optional[str] = None
    custom_module_id: Optional[str] = None
    label: Optional[str] = None
    answer: Optional[str] = None
    displayed_answer: Optional[str] = None
    mod_type: Optional[str] = None
    user_id: Optional[str] = None
    custom_module: Optional[HealthieCustomModule] = None

@dataclass
class HealthieFormAnswerGroup(ApiModel):
    id: Optional[str] = None
    custom_module_form: Optional[HealthieCustomModuleForm] = None
    form_answers: Optional[list[HealthieFormAnswer]] = None
    name: Optional[str] = None
    created_at: Optional[str] = None
    user: Optional[HealthieUser] = None

@dataclass
class HealthieOnboardingItem(ApiModel):
    id: Optional[str] = None
    item_type: Optional[str] = None
    item_id: Optional[str] = None
    display_name: Optional[str] = None
    is_skippable: Optional[bool] = None
    row_order: Optional[str] = None
    onboarding_flow: Optional['HealthieOnboardingFlow'] = None

@dataclass
class HealthieOnboardingFlow(ApiModel):
    id: Optional[str] = None
    name: Optional[str] = None
    has_forms_after_welcome: Optional[bool] = None
    is_multiple_providers: Optional[bool] = None
    onboarding_items: Optional[list[HealthieOnboardingItem]] = None

@dataclass
class HealthieCompletedOnboardingItem(ApiModel):
    id: Optional[str] = None
    item_type: Optional[str] = None
    item_id: Optional[str] = None
    onboarding_item_id: Optional[str] = None
    skipped: Optional[bool] = None
    user: Optional[HealthieUser] = None

@dataclass
class HealthieRequestedFormCompletion(ApiModel):
    id: Optional[str] = None
    item_type: Optional[str] = None
    status: Optional[str] = None
    custom_module_form: Optional[HealthieCustomModuleForm] = None
    recipient: Optional[HealthieUser] = None
    sender: Optional[HealthieUser] = None
    form_answer_group: Optional[HealthieFormAnswerGroup] = None

@dataclass
class HealthieDocumentOpen(ApiModel):
    id: Optional[str] = None

@dataclass
class HealthieDocument(ApiModel):
    id: Optional[str] = None
    display_name: Optional[str] = None
    friendly_type: Optional[str] = None
    created_at: Optional[str] = None
    file_content_type: Optional[str] = None
    rel_user: Optional[HealthieUser] = None
    owner: Optional[HealthieUser] = None
    users: Optional[list[HealthieUser]] = None
    opens: Optional[list[HealthieDocumentOpen]] = None
    description: Optional[str] = None

@dataclass
class HealthieNote(ApiModel):
    id: Optional[str] = None
    content: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    user_id: Optional[str] = None
    creator: Optional[HealthieUser] = None
    user: Optional[HealthieUser] = None

@dataclass
class HealthieConversationMembership(ApiModel):
    id: Optional[str] = None
    conversation_id: Optional[str] = None
    display_name: Optional[str] = None
    archived: Optional[bool] = None
    viewed: Optional[bool] = None
    convo: Optional['HealthieConversation'] = None
    user_id: Optional[str] = None

@dataclass
class HealthieConversation(ApiModel):
    id: Optional[str] = None
    name: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    conversation_memberships_count: Optional[str] = None
    includes_multiple_clients: Optional[bool] = None
    owner: Optional[HealthieUser] = None
    notes: Optional[list['HealthieNote']] = None
    conversation_memberships: Optional[list[HealthieConversationMembership]] = None

@dataclass
class HealthieSentFax(ApiModel):
    id: Optional[str] = None
    destination_number: Optional[str] = None
    status: Optional[str] = None
    status_display_string: Optional[str] = None
    resendable: Optional[bool] = None
    cursor: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    parsed_form_answer_group_ids: Optional[str] = None
    sender: Optional[HealthieUser] = None
    patient: Optional[HealthieUser] = None

@dataclass
class HealthieReceivedFax(ApiModel):
    id: Optional[str] = None
    archived: Optional[bool] = None
    comments: Optional[str] = None
    from_number: Optional[str] = None
    referring_provider_name: Optional[str] = None
    viewed_by_current_user: Optional[bool] = None
    cursor: Optional[str] = None
    created_at: Optional[str] = None

@dataclass
class HealthieEntry(ApiModel):
    id: Optional[str] = None
    type: Optional[str] = None
    name: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    emotions: Optional[str] = None
    created_at: Optional[str] = None
    viewed: Optional[bool] = None
    healthiness_info_hex_value: Optional[str] = None
    has_subentries: Optional[bool] = None
    previous_water_intake_stat: Optional[str] = None
    default_water_intake_for_entry_user: Optional[str] = None
    metric_stat: Optional[str] = None
    poster: Optional[HealthieUser] = None
    added_by_user: Optional[HealthieUser] = None

@dataclass
class HealthieGoal(ApiModel):
    id: Optional[str] = None
    name: Optional[str] = None
    description: Optional[str] = None
    repeat: Optional[str] = None
    due_date: Optional[str] = None
    start_on: Optional[str] = None
    is_completed_for_date: Optional[bool] = None
    user: Optional[HealthieUser] = None

@dataclass
class HealthieGoalHistory(ApiModel):
    id: Optional[str] = None
    name: Optional[str] = None
    completed_on: Optional[str] = None
    goal: Optional[HealthieGoal] = None

@dataclass
class HealthieTaskReminder(ApiModel):
    id: Optional[str] = None
    interval_type: Optional[str] = None
    interval_value: Optional[str] = None
    is_enabled: Optional[bool] = None

@dataclass
class HealthieTask(ApiModel):
    id: Optional[str] = None
    content: Optional[str] = None
    priority: Optional[str] = None
    position: Optional[str] = None
    complete: Optional[bool] = None
    completed_at: Optional[str] = None
    created_at: Optional[str] = None
    due_date: Optional[str] = None
    seen: Optional[bool] = None
    hidden: Optional[bool] = None
    client: Optional[HealthieUser] = None
    user: Optional[HealthieUser] = None
    creator: Optional[HealthieUser] = None
    reminder: Optional[HealthieTaskReminder] = None

@dataclass
class HealthieRecommendation(ApiModel):
    id: Optional[str] = None
    recommendation_body: Optional[str] = None
    recommendation_type: Optional[str] = None
    sanitized_body: Optional[str] = None

@dataclass
class HealthieCarePlan(ApiModel):
    id: Optional[str] = None
    name: Optional[str] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None
    is_hidden: Optional[bool] = None
    is_template: Optional[bool] = None
    patient: Optional[HealthieUser] = None
    recommendations: Optional[list[HealthieRecommendation]] = None

@dataclass
class HealthieCourseItem(ApiModel):
    id: Optional[str] = None
    scheduled_release: Optional[str] = None
    category: Optional[str] = None
    item_type: Optional[str] = None
    item_id: Optional[str] = None

@dataclass
class HealthieCourse(ApiModel):
    id: Optional[str] = None
    name: Optional[str] = None
    description: Optional[str] = None
    created_at: Optional[str] = None
    course_memberships_count: Optional[str] = None
    course_type: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    late_enroll: Optional[bool] = None
    course_items: Optional[list[HealthieCourseItem]] = None

@dataclass
class HealthieChartingNote(ApiModel):
    id: Optional[str] = None
    form_id: Optional[str] = None

@dataclass
class HealthiePatientEncounter(ApiModel):
    id: Optional[str] = None
    appointment: Optional['HealthieAppointment'] = None
    charting_notes: Optional[list[HealthieChartingNote]] = None
    cms1500: Optional[HealthieCms1500] = None
    patient: Optional[HealthieUser] = None
    requested_payments: Optional[list['HealthieInvoice']] = None

@dataclass
class HealthieEpisodeOfCare(ApiModel):
    id: Optional[str] = None
    diagnosis: Optional[HealthieDiagnosis] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    patient: Optional[HealthieUser] = None
    provider: Optional[HealthieUser] = None
    patient_encounters: Optional[list[HealthiePatientEncounter]] = None

@dataclass
class HealthieLinkEncounterResult(ApiModel):
    patient_encounter_id: Optional[str] = None
    episode_of_care_id: Optional[str] = None
    success: Optional[bool] = None
    failed_reason: Optional[str] = None

@dataclass
class HealthieParseCcdaDocumentResult(ApiModel):
    user: Optional[HealthieUser] = None
    xml_file_name: Optional[str] = None
    messages: Optional[list[HealthieMessage]] = None

@dataclass
class HealthieCompleteCcdaReconciliationResult(ApiModel):
    user: Optional[HealthieUser] = None
    messages: Optional[list[HealthieMessage]] = None

@dataclass
class HealthieFamilyHistoryCondition(ApiModel):
    id: Optional[str] = None
    name: Optional[str] = None
    relationship: Optional[str] = None
    user_id: Optional[str] = None

@dataclass
class HealthieMedication(ApiModel):
    id: Optional[str] = None
    name: Optional[str] = None
    active: Optional[bool] = None
    comment: Optional[str] = None
    directions: Optional[str] = None
    dosage: Optional[str] = None
    code: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None

@dataclass
class HealthieLabObservationResult(ApiModel):
    id: Optional[str] = None
    units: Optional[str] = None
    reference_range: Optional[str] = None
    qualitative_result: Optional[str] = None
    quantitative_result: Optional[str] = None
    abnormal_flag: Optional[str] = None

@dataclass
class HealthieLabObservationRequest(ApiModel):
    id: Optional[str] = None
    lab_analyte: Optional[str] = None
    lab_observation_results: Optional[list[HealthieLabObservationResult]] = None

@dataclass
class HealthieLabResult(ApiModel):
    id: Optional[str] = None
    created_at: Optional[str] = None
    interpretation: Optional[str] = None
    lab_order_id: Optional[str] = None
    ordering_physician: Optional[HealthieUser] = None
    patient: Optional[HealthieUser] = None
    result_type: Optional[str] = None
    status_flag: Optional[str] = None
    document: Optional['HealthieDocument'] = None
    lab_observation_requests: Optional[list[HealthieLabObservationRequest]] = None

@dataclass
class HealthieLabOrder(ApiModel):
    id: Optional[str] = None
    lab: Optional[str] = None
    lab_company: Optional[str] = None
    status: Optional[str] = None
    normalized_status: Optional[str] = None
    integration: Optional[str] = None
    test_date: Optional[str] = None
    patient: Optional[HealthieUser] = None
    orderer: Optional[HealthieUser] = None
    lab_results: Optional[list[HealthieLabResult]] = None

@dataclass
class HealthieOrganizationMembership(ApiModel):
    id: Optional[str] = None
    user: Optional[HealthieUser] = None
    org_role: Optional[str] = None
    can_see_calendar: Optional[bool] = None
    can_edit_forms: Optional[bool] = None
    can_see_billing: Optional[bool] = None
    sees_all_billing: Optional[bool] = None
    can_add_members: Optional[bool] = None
    can_edit_members: Optional[bool] = None
    active: Optional[bool] = None

@dataclass
class HealthieOrganization(ApiModel):
    id: Optional[str] = None
    name: Optional[str] = None
    phone_number: Optional[str] = None
    tax_id: Optional[str] = None
    tax_id_type: Optional[str] = None
    npi: Optional[str] = None
    location: Optional[HealthieLocation] = None
    organization_memberships: Optional[list[HealthieOrganizationMembership]] = None

@dataclass
class HealthieUserGroup(ApiModel):
    id: Optional[str] = None
    name: Optional[str] = None
    users_count: Optional[str] = None
    invite_code: Optional[str] = None
    onboarding_flow_id: Optional[str] = None
