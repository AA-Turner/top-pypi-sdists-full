"""Generated snake_case vendor response models.  Do not edit by hand."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Literal, Optional, Set, Tuple, Union

from ...models.base import ApiModel, JsonValue

@dataclass
class CMSCounty(ApiModel):
    zipcode: Optional[str] = None
    name: Optional[str] = None
    fips: Optional[str] = None
    state: Optional[str] = None

@dataclass
class CMSAddress(ApiModel):
    street1: Optional[str] = None
    street2: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    zipcode: Optional[str] = None

@dataclass
class CMSCostSharing(ApiModel):
    coinsurance_rate: Optional[str] = None
    coinsurance_options: Optional[str] = None
    copay_amount: Optional[str] = None
    copay_options: Optional[str] = None
    network_tier: Optional[str] = None
    csr: Optional[str] = None
    display_string: Optional[str] = None
    benefit_before_deductible: Optional[str] = None

@dataclass
class CMSDeductible(ApiModel):
    type: Optional[str] = None
    amount: Optional[str] = None
    csr: Optional[str] = None
    network_tier: Optional[str] = None
    family_cost: Optional[str] = None
    individual: Optional[JsonValue] = None
    family: Optional[JsonValue] = None
    display_string: Optional[str] = None

@dataclass
class CMSBenefit(ApiModel):
    type: Optional[str] = None
    name: Optional[str] = None
    covered: Optional[JsonValue] = None
    cost_sharings: Optional[list[CMSCostSharing]] = None
    explanation: Optional[str] = None
    exclusions: Optional[str] = None
    has_limits: Optional[JsonValue] = None
    limit_unit: Optional[str] = None
    limit_quantity: Optional[str] = None

@dataclass
class CMSIssuer(ApiModel):
    id: Optional[str] = None
    name: Optional[str] = None
    eligible_dependents: Optional[list[JsonValue]] = None
    address: Optional[CMSAddress] = None
    state: Optional[str] = None
    individual_url: Optional[str] = None
    shop_url: Optional[str] = None
    toll_free: Optional[str] = None
    tty: Optional[str] = None

@dataclass
class CMSQualityRating(ApiModel):
    available: Optional[JsonValue] = None
    year: Optional[str] = None
    global_rating: Optional[str] = None
    clinical_quality_management_rating: Optional[str] = None
    enrollee_experience_rating: Optional[str] = None
    plan_efficiency_rating: Optional[str] = None
    global_not_rated_reason: Optional[str] = None
    clinical_quality_management_not_rated_reason: Optional[str] = None
    enrollee_experience_not_rated_reason: Optional[str] = None
    plan_efficiency_not_rated_reason: Optional[str] = None

@dataclass
class CMSHealthPlan(ApiModel):
    id: Optional[str] = None
    name: Optional[str] = None
    premium: Optional[str] = None
    premium_w_credit: Optional[str] = None
    ehb_premium: Optional[str] = None
    pediatric_ehb_premium: Optional[str] = None
    aptc_eligible_premium: Optional[str] = None
    metal_level: Optional[str] = None
    type: Optional[str] = None
    design_type: Optional[str] = None
    is_standardized_plan: Optional[JsonValue] = None
    state: Optional[str] = None
    benefits: Optional[list[CMSBenefit]] = None
    deductibles: Optional[list[CMSDeductible]] = None
    tiered_deductibles: Optional[list[CMSDeductible]] = None
    disease_mgmt_programs: Optional[list[JsonValue]] = None
    has_national_network: Optional[JsonValue] = None
    market: Optional[str] = None
    max_age_child: Optional[str] = None
    moops: Optional[list[CMSMoop]] = None
    tiered_moops: Optional[list[CMSMoop]] = None
    product_division: Optional[str] = None
    benefits_url: Optional[str] = None
    brochure_url: Optional[str] = None
    formulary_url: Optional[str] = None
    network_url: Optional[str] = None
    issuer: Optional[CMSIssuer] = None
    hsa_eligible: Optional[JsonValue] = None
    insurance_market: Optional[str] = None
    specialist_referral_required: Optional[JsonValue] = None
    oopc: Optional[str] = None
    tobacco_lookback: Optional[str] = None
    suppression_state: Optional[str] = None
    guaranteed_rate: Optional[JsonValue] = None
    simple_choice: Optional[JsonValue] = None
    quality_rating: Optional[CMSQualityRating] = None
    is_ineligible: Optional[JsonValue] = None
    rx_3mo_mail_order: Optional[JsonValue] = None
    covers_nonhyde_abortion: Optional[JsonValue] = None
    service_area_id: Optional[str] = None

@dataclass
class CMSSearchPlace(ApiModel):
    state: Optional[str] = None
    zipcode: Optional[str] = None
    countyfips: Optional[str] = None

@dataclass
class CMSSearchInput(ApiModel):
    market: Optional[str] = None
    place: Optional[CMSSearchPlace] = None
    year: Optional[JsonValue] = None
    limit: Optional[JsonValue] = None
    offset: Optional[JsonValue] = None
    order: Optional[str] = None
