"""Generated snake_case vendor response models.  Do not edit by hand."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Literal, Optional, Set, Tuple, Union

from ...models.base import ApiModel, JsonValue

@dataclass
class CQNameRequest(ApiModel):
    first_name: Optional[str] = None
    middle_name: Optional[str] = None
    last_name: Optional[str] = None

@dataclass
class CQAddressRequest(ApiModel):
    street: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    zip: Optional[str] = None

@dataclass
class CQPatientDiscoveryRequest(ApiModel):
    member_id: Optional[str] = None
    name: Optional[CQNameRequest] = None
    birth_date: Optional[str] = None
    sex: Optional[str] = None
    ssn: Optional[str] = None
    address: Optional[CQAddressRequest] = None
    home_phone: Optional[str] = None
    work_phone: Optional[str] = None

@dataclass
class CQDocumentQueryRequest(ApiModel):
    patient_id: Optional[str] = None
    home_community_id: Optional[str] = None
    assigning_authority: Optional[str] = None

@dataclass
class CQDocumentMetadata(ApiModel):
    document_id: Optional[str] = None
    home_community_id: Optional[str] = None
    repository_id: Optional[str] = None
    title: Optional[str] = None
    creation_time: Optional[str] = None
    mime_type: Optional[str] = None
    class_code: Optional[str] = None

@dataclass
class CQPatientMatch(ApiModel):
    home_community_id: Optional[str] = None
    patient_id: Optional[str] = None
    assigning_authority: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    date_of_birth: Optional[str] = None
    gender: Optional[str] = None
    organization_name: Optional[str] = None

@dataclass
class CQRetrievedDocument(ApiModel):
    ccda_xml: Optional[str] = None
    metadata: Optional[CQDocumentMetadata] = None
