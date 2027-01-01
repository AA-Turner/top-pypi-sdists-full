"""Generated snake_case vendor response models.  Do not edit by hand."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Literal, Optional, Set, Tuple, Union

from ...models.base import ApiModel, JsonValue

@dataclass
class SalesforceAddress(ApiModel):
    street: Optional[str] = None
    city: Optional[str] = None
    postal_code: Optional[str] = None
    state_code: Optional[str] = None
    country_code: Optional[str] = None

@dataclass
class SalesforceAccountAssets(ApiModel):
    id: Optional[str] = None
    primery_color: Optional[str] = None
    accent_color: Optional[str] = None
    background_color: Optional[str] = None
    text_color: Optional[str] = None
    logo_url: Optional[str] = None
    square_logo_url: Optional[str] = None
    favicon_url: Optional[str] = None

@dataclass
class SalesforceAccount(ApiModel):
    id: Optional[str] = None
    name: Optional[str] = None
    environment: Optional[str] = None
    tenant_id: Optional[str] = None
    is_active: Optional[bool] = None
    is_locked_integration: Optional[bool] = None
    senaite_id: Optional[str] = None
    ehr_practice_id: Optional[str] = None
    ehr_department_id: Optional[str] = None
    ehr_provider_id: Optional[str] = None
    telehealth_vendor_id: Optional[str] = None
    type: Optional[str] = None
    custom_domain: Optional[str] = None
    created_date: Optional[str] = None
    last_modified_date: Optional[str] = None
    patient_integration: Optional[str] = None
    account_data: Optional[str] = None
    patient_app_agent_id: Optional[str] = None
    default_region: Optional[str] = None
    health_concierge_enabled: Optional[bool] = None
    vitals_device_integration: Optional[list[str]] = None
    assets: Optional[SalesforceAccountAssets] = None
    address: Optional[SalesforceAddress] = None
    stripe_secret_key: Optional[str] = None
    stripe_publishable_key: Optional[str] = None

@dataclass
class SalesforceAgentInfo(ApiModel):
    id: Optional[str] = None
    type: Optional[str] = None
    name: Optional[str] = None
    vendor: Optional[str] = None
    vendor_agent_id: Optional[str] = None

@dataclass
class SalesforceCampaign(ApiModel):
    id: Optional[str] = None
    name: Optional[str] = None
    environment: Optional[str] = None
    tenant_id: Optional[str] = None
    type: Optional[str] = None
    status: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    description: Optional[str] = None
    phone: Optional[str] = None
    healthcare_organization: Optional[str] = None
    healthcare_organization_name: Optional[str] = None
    phone_agents_ids: Optional[list[str]] = None
    phone_agents: Optional[list[SalesforceAgentInfo]] = None

@dataclass
class SalesforceAgeRange(ApiModel):
    min: Optional[int] = None
    max: Optional[int] = None

@dataclass
class SalesforceCodeNamePair(ApiModel):
    name: Optional[str] = None
    code: Optional[str] = None

@dataclass
class SalesforceFilterCriteria(ApiModel):
    age: Optional[SalesforceAgeRange] = None
    gender: Optional[list[str]] = None
    conditions: Optional[list[SalesforceCodeNamePair]] = None
    medications: Optional[list[SalesforceCodeNamePair]] = None
    procedures: Optional[list[SalesforceCodeNamePair]] = None
    zip_code: Optional[list[SalesforceCodeNamePair]] = None
    health_plan: Optional[list[SalesforceCodeNamePair]] = None
    family_disease: Optional[list[SalesforceCodeNamePair]] = None
    smokes: Optional[bool] = None
    alcohol: Optional[bool] = None
    cannabis: Optional[bool] = None
    cocaine: Optional[bool] = None

@dataclass
class SalesforceFilterCriteriaWrapper(ApiModel):
    include_filters: SalesforceFilterCriteria = field(default_factory=SalesforceFilterCriteria)
    exclude_filters: SalesforceFilterCriteria = field(default_factory=SalesforceFilterCriteria)

@dataclass
class SalesforceSegment(ApiModel):
    id: Optional[str] = None
    name: Optional[str] = None
    environment: Optional[str] = None
    tenant_id: Optional[str] = None
    campaign: Optional[str] = None
    campaign_name: Optional[str] = None
    category: Optional[str] = None
    category_name: Optional[str] = None
    healthcare_organization: Optional[str] = None
    healthcare_organization_name: Optional[str] = None
    filters: Optional[SalesforceFilterCriteriaWrapper] = None

@dataclass
class SalesforceContact(ApiModel):
    id: Optional[str] = None
    environment: Optional[str] = None
    first_name: Optional[str] = None
    middle_name: Optional[str] = None
    last_name: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    mailing_country: Optional[str] = None
    mailing_city: Optional[str] = None
    mailing_state: Optional[str] = None
    mailing_postal_code: Optional[str] = None
    mailing_street: Optional[str] = None
    birthdate: Optional[str] = None
    gender_identity: Optional[str] = None

@dataclass
class SalesforcePatient(ApiModel):
    id: Optional[str] = None
    name: Optional[str] = None
    environment: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    middle_name: Optional[str] = None
    tenant_id: Optional[str] = None
    contact: Optional[str] = None
    ehr_id: Optional[str] = None
    ehr_system: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    summary: Optional[str] = None
    additional_data: Optional[str] = None
    healthcare_organization: Optional[str] = None
    healthcare_organization_name: Optional[str] = None
    include: Optional[list[str]] = None
    birthdate: Optional[str] = None
    gender: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    street_address: Optional[str] = None
    address_extension: Optional[str] = None
    zip_code: Optional[str] = None

@dataclass
class SalesforceCase(ApiModel):
    id: Optional[str] = None
    case_number: Optional[str] = None
    account_id: Optional[str] = None
    environment: Optional[str] = None
    contact_id: Optional[str] = None
    subject: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None
    priority: Optional[str] = None
    type: Optional[str] = None
    origin: Optional[str] = None
    supplied_name: Optional[str] = None
    supplied_email: Optional[str] = None
    supplied_phone: Optional[str] = None
    supplied_company: Optional[str] = None
    created_date: Optional[str] = None
    last_modified_date: Optional[str] = None
    tenant_id: Optional[str] = None
    app_version: Optional[str] = None
    system_version: Optional[str] = None
    system_name: Optional[str] = None
    app_platform: Optional[str] = None

@dataclass
class SalesforceCallLog(ApiModel):
    id: Optional[str] = None
    name: Optional[str] = None
    environment: Optional[str] = None
    created_date: Optional[str] = None
    vendor: Optional[str] = None
    notes: Optional[str] = None
    type: Optional[str] = None
    started: Optional[str] = None
    caller: Optional[str] = None
    called: Optional[str] = None
    call_type: Optional[str] = None
    status: Optional[str] = None
    campaign: Optional[str] = None
    campaign_name: Optional[str] = None
    patient_engagement_segment: Optional[str] = None
    patient_engagement_segment_name: Optional[str] = None
    conversation_id: Optional[str] = None
    transcription: Optional[str] = None
    call_duration_formatted: Optional[str] = None
    termination_reason: Optional[str] = None
    call_duration: Optional[int] = None
    cost: Optional[int] = None

@dataclass
class SalesforceEvent(ApiModel):
    id: Optional[str] = None
    environment: Optional[str] = None
    what_id: Optional[str] = None
    subject: Optional[str] = None
    location: Optional[str] = None
    start_date_time: Optional[str] = None
    end_date_time: Optional[str] = None
    description: Optional[str] = None
    campaign: Optional[str] = None
    campaign_name: Optional[str] = None
    event_patient: Optional[str] = None
    event_account: Optional[str] = None
    is_available_slot: bool = True
    contact_name: Optional[str] = None

@dataclass
class SalesforceConfiguration(ApiModel):
    accounts: list[SalesforceAccount] = field(default_factory=list)
    campaigns: list[SalesforceCampaign] = field(default_factory=list)
    segments: list[SalesforceSegment] = field(default_factory=list)
