"""Generated snake_case vendor response models.  Do not edit by hand."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Literal, Optional, Set, Tuple, Union

from ...models.base import ApiModel, JsonValue

@dataclass
class UberAuth(ApiModel):
    access_token: Optional[str] = None
    token_type: Optional[str] = None
    scope: Optional[str] = None
    expires_in: Optional[str] = None

@dataclass
class UberWaypoint(ApiModel):
    name: Optional[str] = None
    phone_number: Optional[str] = None
    address: Optional[str] = None
    detailed_address: Optional[JsonValue] = None
    notes: Optional[str] = None
    seller_notes: Optional[str] = None
    location: Optional[JsonValue] = None
    status: Optional[str] = None
    verification: Optional[JsonValue] = None

@dataclass
class UberDimensions(ApiModel):
    length: Optional[JsonValue] = None
    height: Optional[JsonValue] = None
    depth: Optional[JsonValue] = None

@dataclass
class UberManifestItem(ApiModel):
    name: Optional[str] = None
    quantity: Optional[JsonValue] = None
    size: Optional[str] = None
    dimensions: Optional[UberDimensions] = None
    price: Optional[JsonValue] = None
    weight: Optional[JsonValue] = None
    vat_percentage: Optional[JsonValue] = None

@dataclass
class UberDelivery(ApiModel):
    id: Optional[str] = None
    quote_id: Optional[str] = None
    status: Optional[str] = None
    complete: Optional[bool] = None
    kind: Optional[str] = None
    external_id: Optional[str] = None
    tracking_url: Optional[str] = None
    fee: Optional[JsonValue] = None
    currency: Optional[str] = None
    currency_type: Optional[str] = None
    pickup: Optional[UberWaypoint] = None
    dropoff: Optional[UberWaypoint] = None
    manifest_items: Optional[list[UberManifestItem]] = None
    pickup_eta: Optional[JsonValue] = None
    dropoff_eta: Optional[JsonValue] = None
    dropoff_deadline: Optional[JsonValue] = None
    pickup_ready: Optional[JsonValue] = None
    pickup_deadline: Optional[JsonValue] = None
    created: Optional[JsonValue] = None
    updated: Optional[JsonValue] = None
    courier: Optional[JsonValue] = None
    courier_imminent: Optional[bool] = None
    uuid: Optional[str] = None
    live_mode: Optional[bool] = None

@dataclass
class UberDeliveryQuote(ApiModel):
    id: Optional[str] = None
    kind: Optional[str] = None
    created: Optional[JsonValue] = None
    expires: Optional[JsonValue] = None
    fee: Optional[JsonValue] = None
    currency: Optional[str] = None
    currency_type: Optional[str] = None
    dropoff_eta: Optional[JsonValue] = None
    duration: Optional[JsonValue] = None
    pickup_duration: Optional[JsonValue] = None
    dropoff_deadline: Optional[JsonValue] = None
    external_store_id: Optional[str] = None

@dataclass
class UberStore(ApiModel):
    id: Optional[str] = None
    name: Optional[str] = None
    external_id: Optional[str] = None
    address: Optional[JsonValue] = None
    location: Optional[JsonValue] = None
    phone_number: Optional[str] = None
    timezone: Optional[str] = None
