"""Generated snake_case vendor response models.  Do not edit by hand."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Literal, Optional, Set, Tuple, Union

from ...models.base import ApiModel, JsonValue

@dataclass
class NPPESAddress(ApiModel):
    country_code: Optional[str] = None
    country_name: Optional[str] = None
    address_purpose: Optional[str] = None
    address_type: Optional[str] = None
    address_1: Optional[str] = None
    address_2: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    postal_code: Optional[str] = None
    telephone_number: Optional[str] = None
    fax_number: Optional[str] = None

@dataclass
class NPPESBasic(ApiModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    middle_name: Optional[str] = None
    credential: Optional[str] = None
    sole_proprietor: Optional[str] = None
    gender: Optional[str] = None
    enumeration_date: Optional[str] = None
    last_updated: Optional[str] = None
    status: Optional[str] = None
    name_prefix: Optional[str] = None
    name_suffix: Optional[str] = None
    organization_name: Optional[str] = None

@dataclass
class NPPESTaxonomy(ApiModel):
    code: Optional[str] = None
    taxonomy_group: Optional[str] = None
    desc: Optional[str] = None
    state: Optional[str] = None
    license: Optional[str] = None
    primary: Optional[JsonValue] = None

@dataclass
class NPPESProvider(ApiModel):
    number: Optional[str] = None
    enumeration_type: Optional[str] = None
    created_epoch: Optional[str] = None
    last_updated_epoch: Optional[str] = None
    basic: Optional[NPPESBasic] = None
    addresses: Optional[list[NPPESAddress]] = None
    taxonomies: Optional[list[NPPESTaxonomy]] = None
    practice_locations: Optional[list[JsonValue]] = None
    identifiers: Optional[list[JsonValue]] = None
    endpoints: Optional[list[JsonValue]] = None
    other_names: Optional[list[JsonValue]] = None
