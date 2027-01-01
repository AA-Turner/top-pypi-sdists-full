"""Generated snake_case vendor response models.  Do not edit by hand."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Literal, Optional, Set, Tuple, Union

from ...models.base import ApiModel, JsonValue

@dataclass
class ConnectureAuth(ApiModel):
    access_token: Optional[str] = None
    expires_in: Optional[int] = None
    token_type: Optional[str] = None

@dataclass
class ConnectureMemberAddress(ApiModel):
    address1: Optional[str] = None
    address2: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    zip: Optional[str] = None
    county: Optional[str] = None

@dataclass
class ConnectureAgent(ApiModel):
    agent_guid: Optional[str] = None
    agency_guid: Optional[str] = None
    agency_hierarchy: Optional[list[str]] = None
    is_agent: Optional[bool] = None
    has_agency: Optional[bool] = None
    has_agency_hierarchy: Optional[bool] = None
    is_profile_admin: Optional[bool] = None

@dataclass
class ConnectureProfile(ApiModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    email_address: Optional[str] = None
    member_address: Optional[ConnectureMemberAddress] = None
    birthdate: Optional[str] = None
    home_phone: Optional[str] = None
    cell_phone: Optional[str] = None
    gender_id: Optional[int] = None
    marital_status_id: Optional[int] = None
    user_name: Optional[str] = None
    password: Optional[str] = None
    modified_password: Optional[str] = None
    crm_id: Optional[str] = None
    custom_field1: Optional[str] = None
    custom_field2: Optional[str] = None
    custom_field3: Optional[str] = None
    custom_field4: Optional[str] = None
    custom_field5: Optional[str] = None
    part_a_effective_date: Optional[str] = None
    part_b_effective_date: Optional[str] = None
    mbi: Optional[str] = None
    pin: Optional[str] = None
    agent: Optional[ConnectureAgent] = None

@dataclass
class ConnecturePackage(ApiModel):
    package_id: Optional[int] = None
    common_user_quantity: Optional[int] = None
    common_metric_quantity: Optional[int] = None
    package_description: Optional[str] = None
    is_common_package: Optional[bool] = None
    package_size: Optional[int] = None
    package_size_unit_of_measure: Optional[str] = None
    package_quantity: Optional[int] = None
    ndc: Optional[str] = None
    package_full_display_text: Optional[str] = None
    package_display_text: Optional[str] = None

@dataclass
class ConnectureDosage(ApiModel):
    dosage_record_id: Optional[int] = None
    dosage_id: Optional[str] = None
    submitted_ndc: Optional[str] = None
    ndc: Optional[str] = None
    metric_quantity: Optional[int] = None
    user_quantity: Optional[int] = None
    days_of_supply: Optional[int] = None
    label_name: Optional[str] = None
    drug_id: Optional[int] = None
    drug_name: Optional[str] = None
    drug_type_id: Optional[int] = None
    drug_type: Optional[str] = None
    chemical_name: Optional[str] = None
    selected_package_id: Optional[int] = None
    selected_package: Optional[ConnecturePackage] = None
    packages: Optional[list[ConnecturePackage]] = None
    generic_dosage_id: Optional[str] = None
    generic_drug_id: Optional[int] = None
    generic_label_name: Optional[str] = None
    pill_image: Optional[str] = None

@dataclass
class ConnecturePharmacy(ApiModel):
    pharmacy_record_id: Optional[int] = None
    pharmacy_id: Optional[str] = None
    pharmacy_npi: Optional[str] = None
    pharmacy_nabp: Optional[str] = None
    is_mail_order: Optional[bool] = None
    name: Optional[str] = None
    is_primary: Optional[bool] = None
    address1: Optional[str] = None
    address2: Optional[str] = None
    city: Optional[str] = None
    zip: Optional[str] = None
    state: Optional[str] = None
    pharmacy_phone: Optional[str] = None
    pharmacy_id_type: Optional[int] = None
    is_digital: Optional[bool] = None

@dataclass
class ConnectureSessionProvider(ApiModel):
    npi: Optional[str] = None
    address_id: Optional[str] = None
    is_primary: Optional[bool] = None
    is_vbc: Optional[bool] = None
    is_new_patient: Optional[bool] = None
    vbc_organization_name: Optional[str] = None

@dataclass
class ConnectureSessionRequest(ApiModel):
    sso_value: Optional[str] = None
    zip: Optional[str] = None
    fips: Optional[str] = None
    effective_date: Optional[str] = None
    health_status: Optional[int] = None
    birthdate: Optional[str] = None
    subsidy_level: Optional[int] = None
    subsidy_percent: Optional[int] = None
    profile: Optional[ConnectureProfile] = None
    dosages: Optional[list[ConnectureDosage]] = None
    pharmacies: Optional[list[ConnecturePharmacy]] = None
    providers: Optional[list[ConnectureSessionProvider]] = None

@dataclass
class ConnectureSessionResponse(ApiModel):
    session_id: Optional[str] = None
    sso_value: Optional[str] = None
    expires: Optional[str] = None
    status: Optional[str] = None
    dosages: Optional[list[ConnectureDosage]] = None
    pharmacies: Optional[list[ConnecturePharmacy]] = None
    providers: Optional[list[ConnectureSessionProvider]] = None

@dataclass
class ConnectureEligibilityResponse(ApiModel):
    is_medicare_eligible: Optional[bool] = None
    is_dsnp_eligible: Optional[bool] = None
    client_message: Optional[str] = None
    error_message: Optional[str] = None
    is_error: Optional[bool] = None
    log_message: Optional[str] = None

@dataclass
class ConnecturePlanSubtype(ApiModel):
    subtype: Optional[str] = None
    count: Optional[int] = None

@dataclass
class ConnecturePlanCount(ApiModel):
    plan_type: Optional[int] = None
    count: Optional[int] = None
    snp_count: Optional[int] = None
    subtypes: Optional[list[ConnecturePlanSubtype]] = None

@dataclass
class ConnectureHRA(ApiModel):
    has_hra: Optional[bool] = None
    user_type: Optional[int] = None
    complete_within_days: Optional[int] = None

@dataclass
class ConnectureRange(ApiModel):
    range_max: Optional[float] = None
    range_min: Optional[float] = None
    amount: Optional[float] = None
    amount_type: Optional[int] = None

@dataclass
class ConnecturePlanDataField(ApiModel):
    name: Optional[str] = None
    description: Optional[str] = None
    benefit_category_id: Optional[int] = None
    type: Optional[str] = None
    benefit_id: Optional[int] = None
    range: Optional[list[ConnectureRange]] = None

@dataclass
class ConnectureTierInformation(ApiModel):
    description: Optional[str] = None
    amount: Optional[str] = None
    tier_number: Optional[int] = None

@dataclass
class ConnecturePlanTier(ApiModel):
    pharmacy_type: Optional[int] = None
    tier_information: Optional[list[ConnectureTierInformation]] = None
    days_supply: Optional[int] = None

@dataclass
class ConnectureCostDetail(ApiModel):
    full_cost: Optional[float] = None
    member_cost: Optional[float] = None
    phase: Optional[str] = None
    label_name: Optional[str] = None

@dataclass
class ConnectureMonthlyCost(ApiModel):
    month_id: Optional[int] = None
    total_monthly_cost: Optional[float] = None
    cost_phases: Optional[str] = None
    cost_detail: Optional[list[ConnectureCostDetail]] = None

@dataclass
class ConnectureDrugFootnote(ApiModel):
    number: Optional[int] = None
    letter: Optional[str] = None
    description: Optional[str] = None

@dataclass
class ConnectureDrugCost(ApiModel):
    label_name: Optional[str] = None
    quantity: Optional[int] = None
    full_cost: Optional[float] = None
    deductible: Optional[float] = None
    before_gap: Optional[float] = None
    gap: Optional[float] = None
    after_gap: Optional[float] = None
    drug_footnotes: Optional[list[ConnectureDrugFootnote]] = None

@dataclass
class ConnecturePharmacyCost(ApiModel):
    pharmacy_type: Optional[int] = None
    specified_pharmacy: Optional[bool] = None
    pharmacy_id: Optional[str] = None
    is_preferred: Optional[bool] = None
    monthly_costs: Optional[list[ConnectureMonthlyCost]] = None
    drug_costs: Optional[list[ConnectureDrugCost]] = None
    is_network: Optional[bool] = None
    has_ceiling_price: Optional[bool] = None
    is_digital: Optional[bool] = None

@dataclass
class ConnectureDocumentType(ApiModel):
    name: Optional[str] = None

@dataclass
class ConnectureDocument(ApiModel):
    types: Optional[list[ConnectureDocumentType]] = None
    name: Optional[str] = None
    url: Optional[str] = None
    link_name: Optional[str] = None
    is_external: Optional[bool] = None

@dataclass
class ConnectureTag(ApiModel):
    name: Optional[str] = None
    value: Optional[str] = None

@dataclass
class ConnectureSectionDetail(ApiModel):
    description: Optional[str] = None
    detail_id: Optional[int] = None
    file_size: Optional[str] = None
    is_enroll_link: Optional[bool] = None
    is_external_link: Optional[bool] = None
    is_out_of_network: Optional[bool] = None
    is_pharmacy_doc: Optional[bool] = None
    is_value_added_benefit: Optional[bool] = None
    link_name: Optional[str] = None
    number_of_pages: Optional[str] = None
    tags: Optional[list[ConnectureTag]] = None
    types: Optional[list[ConnectureDocumentType]] = None
    type_id: Optional[int] = None
    value: Optional[str] = None
    value_type_id: Optional[int] = None

@dataclass
class ConnectureExtendedPlanDetail(ApiModel):
    header_type: Optional[int] = None
    section_details: Optional[list[ConnectureSectionDetail]] = None
    section_id: Optional[int] = None

@dataclass
class ConnectureExtraData(ApiModel):
    name: Optional[str] = None
    value: Optional[str] = None

@dataclass
class ConnecturePlanDrugCoverage(ApiModel):
    tier_number: Optional[int] = None
    tier_description: Optional[str] = None
    condition_id: Optional[int] = None
    condition_name: Optional[str] = None
    has_quantity_limit: Optional[bool] = None
    has_step_therapy: Optional[bool] = None
    has_prior_authorization: Optional[bool] = None
    quantity_limit_amount: Optional[int] = None
    quantity_limit_days: Optional[int] = None
    quantity_limit_description: Optional[str] = None
    label_name: Optional[str] = None
    ndc: Optional[str] = None
    limited_access: Optional[bool] = None
    has_potential_alternatives: Optional[bool] = None
    drug_id: Optional[str] = None
    drug_name: Optional[str] = None
    drug_type: Optional[str] = None
    drug_flag: Optional[str] = None
    pharmacy_nabp: Optional[str] = None
    pharmacy_type: Optional[int] = None
    drug_footnotes: Optional[list[ConnectureDrugFootnote]] = None
    full_cost: Optional[float] = None
    before_gap: Optional[float] = None
    deductible: Optional[float] = None
    gap: Optional[float] = None
    after_gap_price: Optional[float] = None
    drug_dosage_id: Optional[str] = None

@dataclass
class ConnectureCopayPrice(ApiModel):
    cost: Optional[float] = None
    cost_type: Optional[int] = None
    is_mail_order: Optional[bool] = None
    is_preferred_pharmacy: Optional[bool] = None
    days_of_supply: Optional[int] = None
    default_benefit: Optional[bool] = None
    max_amount: Optional[float] = None

@dataclass
class ConnectureFormularyTier(ApiModel):
    tier_description: Optional[str] = None
    tier_number: Optional[int] = None
    formulary_id: Optional[int] = None
    covered_dosages: Optional[int] = None
    is_exception_tier: Optional[bool] = None
    copay_prices: Optional[list[ConnectureCopayPrice]] = None

@dataclass
class ConnecturePartnerRider(ApiModel):
    is_merge_partner: Optional[bool] = None
    merged_rider_id: Optional[int] = None
    partner_rider_id: Optional[int] = None

@dataclass
class ConnectureRiderBenefit(ApiModel):
    plan_id: Optional[str] = None
    monthly_premium: Optional[float] = None
    benefit_amount: Optional[str] = None
    benefit_description: Optional[str] = None
    benefit_note: Optional[str] = None

@dataclass
class ConnectureRider(ApiModel):
    plan_id: Optional[str] = None
    plan_name: Optional[str] = None
    plan_type: Optional[int] = None
    plan_sub_type: Optional[str] = None
    calculated_medical_premium: Optional[float] = None
    application_fee: Optional[float] = None
    calculated_medical_premium_refresh_date: Optional[str] = None
    has_calculated_medical_premium: Optional[bool] = None
    extended_plan_details: Optional[list[ConnectureExtendedPlanDetail]] = None
    plan_type_abbreviation: Optional[str] = None
    plan_type_description: Optional[str] = None
    can_be_merged: Optional[bool] = None
    is_merged_rider: Optional[bool] = None
    is_required_rider: Optional[bool] = None
    is_waiver_state_rider: Optional[bool] = None
    medical_premium: Optional[float] = None
    merged_rider_ids: Optional[list[int]] = None
    partner_riders: Optional[list[ConnecturePartnerRider]] = None
    valid_additional_rider_ids: Optional[str] = None
    benefits: Optional[list[ConnectureRiderBenefit]] = None

@dataclass
class ConnectureLanguage(ApiModel):
    name: Optional[str] = None
    iso6392_code: Optional[str] = None

@dataclass
class ConnectureGroupAffiliation(ApiModel):
    name: Optional[str] = None

@dataclass
class ConnecturePlanProvider(ApiModel):
    address_id: Optional[str] = None
    in_network: Optional[bool] = None
    carrier_provider_id: Optional[str] = None
    provider_id: Optional[str] = None
    in_network_addresses: Optional[list[str]] = None
    is_pcp_eligible: Optional[bool] = None
    accepting_new_patients: Optional[bool] = None
    languages: Optional[list[ConnectureLanguage]] = None
    is_vbc: Optional[bool] = None
    vbc_organization_name: Optional[str] = None
    group_affiliations: Optional[list[ConnectureGroupAffiliation]] = None
    npi: Optional[str] = None

@dataclass
class ConnectureCostBenefitBreakdown(ApiModel):
    benefit_category_name: Optional[str] = None
    benefit_category_id: Optional[int] = None
    occurrences: Optional[int] = None
    duration: Optional[int] = None
    contribution_to_cost: Optional[float] = None
    benefit_name: Optional[str] = None
    estimated_cost: Optional[float] = None

@dataclass
class ConnectureRateFactor(ApiModel):
    question_id: Optional[int] = None
    label: Optional[str] = None
    applied: Optional[bool] = None

@dataclass
class ConnectureFee(ApiModel):
    label: Optional[str] = None
    type: Optional[str] = None
    amount: Optional[float] = None
    is_included_in_monthly_premium: Optional[bool] = None

@dataclass
class ConnectureBenefitHighlight(ApiModel):
    benefit_category_id: Optional[int] = None
    label: Optional[str] = None
    covered: Optional[bool] = None

@dataclass
class ConnectureSessionPlan(ApiModel):
    id: Optional[str] = None
    contract_id: Optional[str] = None
    plan_id: Optional[str] = None
    client_plan_id: Optional[str] = None
    segment_id: Optional[str] = None
    plan_type: Optional[int] = None
    plan_sub_type: Optional[str] = None
    plan_year: Optional[str] = None
    plan_name: Optional[str] = None
    carrier_name: Optional[str] = None
    carrier_id: Optional[str] = None
    plan_rating: Optional[float] = None
    medical_rating: Optional[float] = None
    drug_rating: Optional[float] = None
    annual_plan_premium: Optional[float] = None
    annual_calculated_plan_premium: Optional[float] = None
    estimated_annual_drug_cost: Optional[float] = None
    estimated_annual_medical_cost: Optional[float] = None
    mail_order_annual_cost: Optional[float] = None
    drug_deductible: Optional[float] = None
    drug_premium: Optional[float] = None
    maximum_out_of_pocket_cost: Optional[float] = None
    maximum_out_of_pocket_out_of_network_cost: Optional[float] = None
    medical_deductible: Optional[float] = None
    medical_premium: Optional[float] = None
    initial_coverage_limit: Optional[float] = None
    hra: Optional[ConnectureHRA] = None
    plan_data_fields: Optional[list[ConnecturePlanDataField]] = None
    plan_tiers: Optional[list[ConnecturePlanTier]] = None
    pharmacy_costs: Optional[list[ConnecturePharmacyCost]] = None
    documents: Optional[list[ConnectureDocument]] = None
    estimated_annual_drug_cost_partial_year: Optional[float] = None
    estimated_annual_mail_order_drug_cost_partial_year: Optional[float] = None
    model_drug_program: Optional[bool] = None
    estimated_annual_medical_cost_partial_year: Optional[float] = None
    allow_cost_sharing_reduction: Optional[bool] = None
    application_fee: Optional[float] = None
    brand_name: Optional[str] = None
    catastrophic_limit: Optional[float] = None
    co_insurance: Optional[float] = None
    combined_deductible_combined: Optional[float] = None
    combined_deductible_in_network: Optional[float] = None
    combined_deductible_out_of_network: Optional[float] = None
    csr_level: Optional[int] = None
    effective_end_date: Optional[str] = None
    is_plan_network_available: Optional[bool] = None
    effective_start_date: Optional[str] = None
    extended_plan_details: Optional[list[ConnectureExtendedPlanDetail]] = None
    external_id: Optional[str] = None
    external_plan_id: Optional[str] = None
    external_segment_id: Optional[str] = None
    extra_data: Optional[list[ConnectureExtraData]] = None
    has_drug_coverage: Optional[bool] = None
    has_mail_drug_benefits: Optional[bool] = None
    has_preferred_mail_pharmacy_network: Optional[bool] = None
    has_preferred_pharmacy_network: Optional[bool] = None
    has_preferred_retail_pharmacy_network: Optional[bool] = None
    is_available_nationwide: Optional[bool] = None
    is_hsa_qualified_plan: Optional[bool] = None
    metal_id: Optional[int] = None
    metal_name: Optional[str] = None
    modified_date: Optional[str] = None
    organization_name: Optional[str] = None
    plan_type_abbreviation: Optional[str] = None
    plan_type_description: Optional[str] = None
    product_name: Optional[str] = None
    provider_url: Optional[str] = None
    rating_area: Optional[str] = None
    formulary_external_id: Optional[str] = None
    formulary_version: Optional[str] = None
    plan_drug_coverage: Optional[list[ConnecturePlanDrugCoverage]] = None
    contribution_type: Optional[int] = None
    calculated_medical_premium: Optional[float] = None
    external_source_description: Optional[str] = None
    external_source_id: Optional[int] = None
    formulary_tiers: Optional[list[ConnectureFormularyTier]] = None
    logo_url: Optional[str] = None
    phone_member: Optional[str] = None
    phone_member_tty: Optional[str] = None
    phone_non_member: Optional[str] = None
    phone_non_member_tty: Optional[str] = None
    riders: Optional[list[ConnectureRider]] = None
    preference_match: Optional[int] = None
    providers: Optional[list[ConnecturePlanProvider]] = None
    non_licensed_plan: Optional[bool] = None
    snp_type: Optional[int] = None
    snp_description: Optional[str] = None
    is_select_plan: Optional[bool] = None
    marketing_name: Optional[str] = None
    days_covered: Optional[str] = None
    benefit_amount: Optional[str] = None
    estimated_annual_medical_cost_benefit_breakdown: Optional[list[ConnectureCostBenefitBreakdown]] = None
    rate_factors: Optional[list[ConnectureRateFactor]] = None
    fees: Optional[list[ConnectureFee]] = None
    benefit_highlights: Optional[list[ConnectureBenefitHighlight]] = None
    is_defined_standard_benefit_plan: Optional[bool] = None
    commissionable: Optional[bool] = None
    cpid: Optional[str] = None

@dataclass
class ConnectureSessionPlansResponse(ApiModel):
    medicare_plans: Optional[list[ConnectureSessionPlan]] = None
    medigap_plans: Optional[list[ConnectureSessionPlan]] = None
    commercial_plans: Optional[list[ConnectureSessionPlan]] = None
    ancillary_plans: Optional[list[ConnectureSessionPlan]] = None

@dataclass
class ConnectureHealthcarePlansResponse(ApiModel):
    medicare_plans: Optional[list[ConnectureSessionPlan]] = None
    ancillary_plans: Optional[list[ConnectureSessionPlan]] = None

@dataclass
class ConnectureStoringData(ApiModel):
    agent_npn: Optional[str] = None
    agent_first_name: Optional[str] = None
    agent_last_name: Optional[str] = None

@dataclass
class ConnectureCustomInternal(ApiModel):
    storing_data: Optional[ConnectureStoringData] = None

@dataclass
class ConnectureEnroller(ApiModel):
    partner_id: Optional[str] = None
    broker_id: Optional[str] = None
    aid: Optional[str] = None
    channel_id: Optional[str] = None
    user_type: Optional[str] = None
    bl_user_name: Optional[str] = None
    agent_first_name: Optional[str] = None
    agent_last_name: Optional[str] = None
    agent_npn: Optional[str] = None
    ca_license_number: Optional[str] = None

@dataclass
class ConnectureEnrollmentProvider(ApiModel):
    pcp_name: Optional[str] = None
    pcp_first_name: Optional[str] = None
    pcp_last_name: Optional[str] = None
    pcp_npi: Optional[str] = None
    pcp_id: Optional[str] = None
    pcp_carrier_provider_id: Optional[str] = None

@dataclass
class ConnectureEnrollee(ApiModel):
    title: Optional[str] = None
    first_name: Optional[str] = None
    middle_initial: Optional[str] = None
    last_name: Optional[str] = None
    address1: Optional[str] = None
    address2: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    zip: Optional[str] = None
    county_fips: Optional[str] = None
    date_of_birth: Optional[str] = None
    gender: Optional[str] = None
    phone_number: Optional[str] = None
    email: Optional[str] = None
    mbi: Optional[str] = None
    effective_date: Optional[str] = None
    part_a_effective_date: Optional[str] = None
    part_b_effective_date: Optional[str] = None
    crm_id: Optional[str] = None
    provider: Optional[ConnectureEnrollmentProvider] = None

@dataclass
class ConnectureEnrollmentRequest(ApiModel):
    custom_internal: Optional[ConnectureCustomInternal] = None
    enroller: Optional[ConnectureEnroller] = None
    enrollee: Optional[ConnectureEnrollee] = None

@dataclass
class ConnectureEnrollmentResponse(ApiModel):
    url: Optional[str] = None
    parameters: Optional[str] = None
    message: Optional[str] = None
    enroll_action_type: Optional[int] = None
    integration_type: Optional[int] = None
    internal_plan_id: Optional[int] = None
    form_id: Optional[str] = None
    method: Optional[str] = None
