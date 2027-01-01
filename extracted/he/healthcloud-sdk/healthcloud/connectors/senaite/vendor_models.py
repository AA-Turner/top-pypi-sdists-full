"""Generated snake_case vendor response models.  Do not edit by hand."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Literal, Optional, Set, Tuple, Union

from ...models.base import ApiModel, JsonValue

@dataclass
class SenaiteLoginResponse(ApiModel):
    username: Optional[str] = None
    authenticated: Optional[bool] = None
    last_login_time: Optional[str] = None
    roles: Optional[List[str]] = None
    url: Optional[str] = None
    email: Optional[str] = None
    groups: Optional[List[str]] = None
    fullname: Optional[str] = None
    id: Optional[str] = None
    login_time: Optional[str] = None

@dataclass
class SenaiteUser(ApiModel):
    username: Optional[str] = None
    authenticated: Optional[bool] = None
    fullname: Optional[str] = None
    email: Optional[str] = None
    roles: Optional[List[str]] = None
    groups: Optional[List[str]] = None
    uid: Optional[str] = None
    id: Optional[str] = None
    url: Optional[str] = None
    last_login_time: Optional[str] = None
    login_time: Optional[str] = None

@dataclass
class SenaiteObject(ApiModel):
    uid: Optional[str] = None
    url: Optional[str] = None
    api_url: Optional[str] = None

@dataclass
class SenaiteClient(ApiModel):
    uid: Optional[str] = None
    id: Optional[str] = None
    title: Optional[str] = None
    name: Optional[str] = None
    client_id: Optional[str] = None
    email_address: Optional[str] = None
    phone: Optional[str] = None
    fax: Optional[str] = None
    api_url: Optional[str] = None
    path: Optional[str] = None
    portal_type: Optional[str] = None
    created: Optional[str] = None
    modified: Optional[str] = None
    review_state: Optional[str] = None

@dataclass
class SenaiteClientRequest(ApiModel):
    title: Optional[str] = None
    name: Optional[str] = None
    client_id: Optional[str] = None
    email_address: Optional[str] = None
    phone: Optional[str] = None

@dataclass
class SenaiteRemark(ApiModel):
    content: Optional[str] = None
    user_id: Optional[str] = None
    user_name: Optional[str] = None
    created: Optional[str] = None
    id: Optional[str] = None

@dataclass
class SenaiteSample(ApiModel):
    uid: Optional[str] = None
    id: Optional[str] = None
    title: Optional[str] = None
    client_sample_id: Optional[str] = None
    sample_type_title: Optional[str] = None
    sample_type: Optional[dict] = None
    contact: Optional[dict] = None
    contact_full_name: Optional[str] = None
    date_sampled: Optional[str] = None
    date_received: Optional[str] = None
    priority: Optional[str] = None
    client_id: Optional[str] = None
    client: Optional[dict] = None
    api_url: Optional[str] = None
    path: Optional[str] = None
    portal_type: Optional[str] = None
    review_state: Optional[str] = None
    analyses: Optional[List[dict]] = None
    remarks: Optional[List[dict]] = None

@dataclass
class SenaiteSampleRequest(ApiModel):
    contact_uid: Optional[str] = None
    sample_type_uid: Optional[str] = None
    date_sampled: Optional[str] = None
    priority: Optional[str] = None
    analyses_uids: Optional[List[str]] = None

@dataclass
class SenaiteAnalysis(ApiModel):
    uid: Optional[str] = None
    title: Optional[str] = None
    keyword: Optional[str] = None
    result: Optional[str] = None
    unit: Optional[str] = None
    review_state: Optional[str] = None

@dataclass
class SenaiteContact(ApiModel):
    uid: Optional[str] = None
    id: Optional[str] = None
    firstname: Optional[str] = None
    surname: Optional[str] = None
    fullname: Optional[str] = None
    email_address: Optional[str] = None
    business_phone: Optional[str] = None
    mobile_phone: Optional[str] = None
    job_title: Optional[str] = None
    department: Optional[str] = None
    username: Optional[str] = None
    api_url: Optional[str] = None
    path: Optional[str] = None
    portal_type: Optional[str] = None

@dataclass
class SenaiteContactRequest(ApiModel):
    firstname: Optional[str] = None
    surname: Optional[str] = None
    email_address: Optional[str] = None
    business_phone: Optional[str] = None
    mobile_phone: Optional[str] = None
    job_title: Optional[str] = None
    department: Optional[str] = None
    username: Optional[str] = None

@dataclass
class SenaiteRetentionPeriod(ApiModel):
    days: int = 0
    hours: int = 0
    minutes: int = 0

@dataclass
class SenaiteSampleType(ApiModel):
    uid: Optional[str] = None
    id: Optional[str] = None
    title: Optional[str] = None
    description: Optional[str] = None
    hazardous: Optional[bool] = None
    prefix: Optional[str] = None
    minimum_volume: Optional[str] = None
    api_url: Optional[str] = None
    path: Optional[str] = None
    portal_type: Optional[str] = None

@dataclass
class SenaiteSampleTypeRequest(ApiModel):
    title: Optional[str] = None
    description: Optional[str] = None
    hazardous: bool = False
    prefix: Optional[str] = None
    minimum_volume: Optional[str] = None
    retention_period: Optional[SenaiteRetentionPeriod] = None

@dataclass
class SenaiteAnalysisService(ApiModel):
    uid: Optional[str] = None
    id: Optional[str] = None
    title: Optional[str] = None
    short_title: Optional[str] = None
    keyword: Optional[str] = None
    point_of_capture: Optional[str] = None
    category: Optional[dict] = None
    department: Optional[dict] = None
    unit: Optional[str] = None
    price: Optional[str] = None
    vat: Optional[str] = None
    api_url: Optional[str] = None
    path: Optional[str] = None
    portal_type: Optional[str] = None

@dataclass
class SenaiteAnalysisServiceRequest(ApiModel):
    title: Optional[str] = None
    short_title: Optional[str] = None
    keyword: Optional[str] = None
    point_of_capture: Optional[str] = None
    category_uid: Optional[str] = None
    department_uid: Optional[str] = None
    unit: Optional[str] = None
    price: Optional[str] = None
    vat: Optional[str] = None

@dataclass
class SenaiteDepartment(ApiModel):
    uid: Optional[str] = None
    id: Optional[str] = None
    title: Optional[str] = None
    description: Optional[str] = None
    manager: Optional[dict] = None
    department_id: Optional[str] = None
    api_url: Optional[str] = None
    path: Optional[str] = None
    portal_type: Optional[str] = None

@dataclass
class SenaiteDepartmentRequest(ApiModel):
    title: Optional[str] = None
    description: Optional[str] = None
    manager_uid: Optional[str] = None
    department_id: Optional[str] = None

@dataclass
class SenaiteAnalysisCategory(ApiModel):
    uid: Optional[str] = None
    id: Optional[str] = None
    title: Optional[str] = None
    description: Optional[str] = None
    department: Optional[dict] = None
    api_url: Optional[str] = None
    path: Optional[str] = None
    portal_type: Optional[str] = None

@dataclass
class SenaiteAnalysisCategoryRequest(ApiModel):
    title: Optional[str] = None
    description: Optional[str] = None
    department_uid: Optional[str] = None

@dataclass
class SenaiteCatalog(ApiModel):
    id: Optional[str] = None
    catalog_schema: Optional[List[str]] = None
    portal_types: Optional[List[str]] = None
    indexes: Optional[List[str]] = None

@dataclass
class SenaiteItemsResponse(ApiModel):
    count: int = 0
    pagesize: int = 0
    items: List[JsonValue] = field(default_factory=list)
    page: int = 1
    pages: int = 1
    next: Optional[str] = None
    previous: Optional[str] = None
