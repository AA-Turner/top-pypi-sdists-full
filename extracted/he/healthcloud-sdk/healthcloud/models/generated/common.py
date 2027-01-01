from __future__ import annotations
from typing import Optional

from dataclasses import dataclass

from ..base import ApiModel


@dataclass
class ConnectResponse(ApiModel):
    status: str
    service: str
    environment: Optional[str] = None


@dataclass
class UpdatedResponse(ApiModel):
    updated: bool


@dataclass
class ProfileUpdateResponse(ApiModel):
    """Response for profile-update endpoints that mirror onto an EHR vendor
    (``PUT /patients/address``, ``PUT /patients/race``,
    ``PUT /patients/demographics``). FHIR is primary; the vendor mirror is
    best-effort and surfaced as ``linked`` / ``failed`` / ``skipped_no_<vendor>``
    (``skipped_no_mappable_field`` when the payload touches only fields with no
    confirmed vendor mapping, e.g. ethnicity/gender_identity on demographics)."""
    updated: bool
    athena_status: Optional[str] = None
    openloop_status: Optional[str] = None
    steadymd_status: Optional[str] = None


@dataclass
class FhirIdResponse(ApiModel):
    fhir_id: str


@dataclass
class PhoneUpdateResponse(ApiModel):
    sms_otp_sent: bool
