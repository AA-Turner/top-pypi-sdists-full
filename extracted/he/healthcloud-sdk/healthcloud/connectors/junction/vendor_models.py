"""Generated snake_case vendor response models.  Do not edit by hand."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Literal, Optional, Set, Tuple, Union

from ...models.base import ApiModel, JsonValue

@dataclass
class JunctionShippingDetails(ApiModel):
    receiver_name: Optional[str] = None
    street: Optional[str] = None
    street_number: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    zip: Optional[str] = None
    country: Optional[str] = None
    phone_number: Optional[str] = None
    first_line: Optional[str] = None

@dataclass
class JunctionOrderShippingDetails(ApiModel):
    receiver_name: Optional[str] = None
    first_line: Optional[str] = None
    second_line: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    zip: Optional[str] = None
    country: Optional[str] = None
    phone_number: Optional[str] = None

@dataclass
class JunctionPatientDetails(ApiModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    dob: Optional[str] = None
    gender: Optional[str] = None
    phone_number: Optional[str] = None
    email: Optional[str] = None

@dataclass
class JunctionPatientAddress(ApiModel):
    receiver_name: Optional[str] = None
    street: Optional[str] = None
    street_number: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    zip: Optional[str] = None
    country: Optional[str] = None

@dataclass
class JunctionPhysician(ApiModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    npi: Optional[str] = None

@dataclass
class JunctionLab(ApiModel):
    id: Optional[str] = None
    slug: Optional[str] = None
    name: Optional[str] = None
    first_line_address: Optional[str] = None
    city: Optional[str] = None
    zipcode: Optional[str] = None
    collection_methods: Optional[list[JsonValue]] = None
    sample_types: Optional[list[JsonValue]] = None

@dataclass
class JunctionAoeQuestion(ApiModel):
    id: Optional[str] = None
    required: Optional[bool] = None
    code: Optional[str] = None
    value: Optional[JsonValue] = None
    type: Optional[str] = None
    sequence: Optional[int] = None
    answers: Optional[list[JsonValue]] = None
    constraint: Optional[JsonValue] = None
    default: Optional[JsonValue] = None

@dataclass
class JunctionAoe(ApiModel):
    questions: Optional[list[JsonValue]] = None

@dataclass
class JunctionMarker(ApiModel):
    id: Optional[str] = None
    name: Optional[str] = None
    slug: Optional[str] = None
    description: Optional[str] = None
    lab_id: Optional[str] = None
    provider_id: Optional[str] = None
    type: Optional[str] = None
    unit: Optional[str] = None
    price: Optional[str] = None
    aoe: Optional[JsonValue] = None
    a_la_carte_enabled: Optional[bool] = None

@dataclass
class JunctionLabTest(ApiModel):
    id: Optional[str] = None
    slug: Optional[str] = None
    name: Optional[str] = None
    sample_type: Optional[str] = None
    method: Optional[str] = None
    price: Optional[JsonValue] = None
    is_active: Optional[bool] = None
    status: Optional[str] = None
    fasting: Optional[bool] = None
    lab: Optional[JsonValue] = None
    markers: Optional[list[JsonValue]] = None
    is_delegated: Optional[bool] = None
    auto_generated: Optional[bool] = None
    has_collection_instructions: Optional[bool] = None

@dataclass
class JunctionLabTestResponse(ApiModel):
    data: Optional[list[JsonValue]] = None
    next_cursor: Optional[str] = None

@dataclass
class JunctionOrderLabTest(ApiModel):
    id: Optional[str] = None
    slug: Optional[str] = None
    name: Optional[str] = None
    sample_type: Optional[str] = None
    method: Optional[str] = None
    price: Optional[JsonValue] = None
    is_active: Optional[bool] = None
    status: Optional[str] = None
    fasting: Optional[bool] = None
    is_delegated: Optional[bool] = None
    auto_generated: Optional[bool] = None
    has_collection_instructions: Optional[bool] = None

@dataclass
class JunctionOrderEvent(ApiModel):
    id: Optional[str] = None
    created_at: Optional[str] = None
    status: Optional[str] = None

@dataclass
class JunctionShipment(ApiModel):
    id: Optional[str] = None
    outbound_tracking_number: Optional[str] = None
    outbound_tracking_url: Optional[str] = None
    inbound_tracking_number: Optional[str] = None
    inbound_tracking_url: Optional[str] = None
    outbound_courier: Optional[str] = None
    inbound_courier: Optional[str] = None
    notes: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

@dataclass
class JunctionDetailsData(ApiModel):
    id: Optional[str] = None
    shipment: Optional[JsonValue] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

@dataclass
class JunctionDetails(ApiModel):
    type: Optional[str] = None
    data: Optional[JsonValue] = None

@dataclass
class JunctionOrder(ApiModel):
    id: Optional[str] = None
    user_id: Optional[str] = None
    team_id: Optional[str] = None
    status: Optional[str] = None
    sample_id: Optional[str] = None
    notes: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    priority: Optional[bool] = None
    health_insurance_id: Optional[str] = None
    requisition_form_url: Optional[str] = None
    activate_by: Optional[str] = None
    billing_type: Optional[str] = None
    has_abn: Optional[bool] = None
    patient_details: Optional[JsonValue] = None
    patient_address: Optional[JsonValue] = None
    physician: Optional[JsonValue] = None
    lab_test: Optional[JsonValue] = None
    details: Optional[JsonValue] = None
    events: Optional[list[JsonValue]] = None
    shipping_details: Optional[JsonValue] = None
    passthrough: Optional[JsonValue] = None
    icd_codes: Optional[JsonValue] = None
    interpretation: Optional[JsonValue] = None

@dataclass
class JunctionOrderResponse(ApiModel):
    order: Optional[JsonValue] = None
    status: Optional[str] = None
    message: Optional[str] = None

@dataclass
class JunctionOrdersResponse(ApiModel):
    orders: Optional[list[JsonValue]] = None
    total: Optional[int] = None
    page: Optional[int] = None
    size: Optional[int] = None
