from __future__ import annotations
from typing import Any, Optional

from dataclasses import dataclass, field

from ..base import ApiModel, JsonValue
from ..openapi_generated.person.models.address import Address as PersonAddress
from ..openapi_generated.person.models.update_person_request import UpdatePersonRequest


# ─── Auth (public, no Bearer token) ────────────────────────────────

@dataclass
class RegisterPersonRequest(ApiModel):
    first_name: str
    last_name: str
    email: str
    password: str
    date_of_birth: str
    person_type: str
    sex_at_birth: Optional[str] = None
    tenant_id: Optional[str] = None
    attributes: Optional[dict[str, JsonValue]] = None


@dataclass
class PersonLoginRequest(ApiModel):
    email: str
    password: str
    tenant_id: str


@dataclass
class VerifyPersonEmailRequest(ApiModel):
    # Real backend contract for POST /auth/verify-email is {email, otp, tenant_id}.
    email: str
    otp: str
    tenant_id: str


@dataclass
class ResetPersonPasswordRequest(ApiModel):
    email: str
    tenant_id: str


@dataclass
class ConfirmPersonPasswordRequest(ApiModel):
    email: str
    new_password: str
    confirmation_code: str
    tenant_id: str


@dataclass
class PersonPhoneUpdateRequest(ApiModel):
    phone: str


@dataclass
class PersonSmsVerificationRequest(ApiModel):
    otp: str


@dataclass
class PhoneUpdateResponse(ApiModel):
    sms_otp_sent: bool


# ─── Person CRUD ───────────────────────────────────────────────────

@dataclass
class Person(ApiModel):
    person_id: str
    fhir_id: Optional[str] = None
    idp_subject: Optional[str] = None
    tenant_id: Optional[str] = None
    prefix: Optional[str] = None
    first_name: Optional[str] = None
    middle_name: Optional[str] = None
    last_name: Optional[str] = None
    suffix: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    birth_date: Optional[str] = None
    gender: Optional[str] = None
    person_type: Optional[str] = None
    address: Optional[PersonAddress] = None
    linked_patient_ids: list[str] = field(default_factory=list)
    linked_practitioner_ids: list[str] = field(default_factory=list)
    relationship: Optional[str] = None
    active: Optional[bool] = None
    notes: Optional[str] = None
    photo_binary_id: Optional[str] = None
    attributes: dict[str, JsonValue] = field(default_factory=dict)


# ─── Photo ─────────────────────────────────────────────────────────

@dataclass
class PersonPhotoUploadUrlResponse(ApiModel):
    upload_url: str
    binary_id: Optional[str] = None


@dataclass
class UploadPersonPhotoRequest(ApiModel):
    data: Optional[str] = None
    photo: Optional[str] = None
    content_type: Optional[str] = "image/jpeg"


@dataclass
class UploadPersonPhotoResponse(ApiModel):
    binary_id: Optional[str] = None
