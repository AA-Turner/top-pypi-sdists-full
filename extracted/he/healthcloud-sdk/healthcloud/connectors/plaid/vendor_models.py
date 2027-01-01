"""Generated snake_case vendor response models.  Do not edit by hand."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Literal, Optional, Set, Tuple, Union

from ...models.base import ApiModel, JsonValue

@dataclass
class PlaidUserName(ApiModel):
    given_name: Optional[str] = None
    family_name: Optional[str] = None

@dataclass
class PlaidUserAddress(ApiModel):
    street: Optional[str] = None
    city: Optional[str] = None
    region: Optional[str] = None
    postal_code: Optional[str] = None
    country: Optional[str] = None

@dataclass
class PlaidUser(ApiModel):
    email_address: Optional[str] = None
    phone_number: Optional[str] = None
    date_of_birth: Optional[str] = None
    name: Optional[dict[str, JsonValue]] = None
    address: Optional[dict[str, JsonValue]] = None

@dataclass
class PlaidIdentityVerification(ApiModel):
    id: Optional[str] = None
    status: Optional[str] = None
    created_at: Optional[str] = None
    completed_at: Optional[str] = None
    previous_attempt_id: Optional[str] = None
    shareable_url: Optional[str] = None
    template_id: Optional[str] = None
    client_user_id: Optional[str] = None
    user: Optional[dict[str, JsonValue]] = None
