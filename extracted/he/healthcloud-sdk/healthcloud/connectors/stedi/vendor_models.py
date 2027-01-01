"""Generated snake_case vendor response models.  Do not edit by hand."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Literal, Optional, Set, Tuple, Union

from ...models.base import ApiModel, JsonValue

@dataclass
class StediProvider(ApiModel):
    organization_name: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    npi: Optional[str] = None
    provider_type: Optional[str] = None
    provider_code: Optional[str] = None
    federal_taxpayers_id_number: Optional[str] = None

@dataclass
class StediSubscriber(ApiModel):
    member_id: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    date_of_birth: Optional[str] = None
    gender: Optional[str] = None
    group_number: Optional[str] = None
    ssn: Optional[str] = None

@dataclass
class StediDependent(ApiModel):
    member_id: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    date_of_birth: Optional[str] = None
    gender: Optional[str] = None
    relationship_to_subscriber_code: Optional[str] = None

@dataclass
class StediEncounter(ApiModel):
    service_type_codes: Optional[list[str]] = None
    date_of_service: Optional[str] = None
    beginning_date_of_service: Optional[str] = None
    end_date_of_service: Optional[str] = None

@dataclass
class StediEligibilityCheckResponse(ApiModel):
    control_number: Optional[str] = None
    reassociation_key: Optional[str] = None
    trading_partner_service_id: Optional[str] = None
    payer: Optional[JsonValue] = None
    provider: Optional[JsonValue] = None
    subscriber: Optional[JsonValue] = None
    dependents: Optional[JsonValue] = None
    plan_information: Optional[JsonValue] = None
    plan_status: Optional[JsonValue] = None
    plan_date_information: Optional[JsonValue] = None
    benefits_information: Optional[JsonValue] = None
    errors: Optional[JsonValue] = None
    x12: Optional[str] = None
