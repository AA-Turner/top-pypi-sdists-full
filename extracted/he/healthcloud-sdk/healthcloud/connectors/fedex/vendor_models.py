"""Generated snake_case vendor response models.  Do not edit by hand."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Literal, Optional, Set, Tuple, Union

from ...models.base import ApiModel, JsonValue

@dataclass
class FedexAuth(ApiModel):
    access_token: Optional[str] = None
    token_type: Optional[str] = None
    scope: Optional[str] = None
    expires_in: Optional[str] = None

@dataclass
class FedexScanLocation(ApiModel):
    city: Optional[str] = None
    state_or_province_code: Optional[str] = None
    country_code: Optional[str] = None
    country_name: Optional[str] = None

@dataclass
class FedexDateAndTime(ApiModel):
    type: Optional[str] = None
    date_time: Optional[str] = None

@dataclass
class FedexLatestStatusDetail(ApiModel):
    code: Optional[str] = None
    derived_code: Optional[str] = None
    status_by_locale: Optional[str] = None
    description: Optional[str] = None
    scan_location: Optional[FedexScanLocation] = None

@dataclass
class FedexScanEvent(ApiModel):
    date: Optional[str] = None
    event_type: Optional[str] = None
    event_description: Optional[str] = None
    derived_status: Optional[str] = None
    scan_location: Optional[FedexScanLocation] = None

@dataclass
class FedexPackageDetails(ApiModel):
    packaging_description: Optional[str] = None
    count: Optional[str] = None
    weight: Optional[list[JsonValue]] = None

@dataclass
class FedexDeliveryDetails(ApiModel):
    actual_delivery_address: Optional[JsonValue] = None
    delivery_attempts: Optional[str] = None
    received_by_name: Optional[str] = None
    delivery_option_eligibility_details: Optional[JsonValue] = None

@dataclass
class FedexTrackResult(ApiModel):
    tracking_number: Optional[str] = None
    carrier_code: Optional[str] = None
    tracking_number_unique_id: Optional[str] = None
    service_detail: Optional[str] = None
    latest_status_detail: Optional[FedexLatestStatusDetail] = None
    date_and_times: Optional[list[FedexDateAndTime]] = None
    scan_events: Optional[list[FedexScanEvent]] = None
    package_details: Optional[FedexPackageDetails] = None
    delivery_details: Optional[FedexDeliveryDetails] = None

@dataclass
class FedexShipment(ApiModel):
    transaction_id: Optional[str] = None
    tracking_number: Optional[str] = None
    service_type: Optional[str] = None
    label_url: Optional[str] = None
