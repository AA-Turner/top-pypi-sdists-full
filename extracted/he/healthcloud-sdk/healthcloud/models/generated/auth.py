from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Literal, Optional

from ..base import ApiModel, JsonValue
from ..openapi_generated.patient.models.drivers_license_submission import DriversLicenseSubmission
from ..openapi_generated.patient.models.login_request import LoginRequest


SexAtBirth = Literal["male", "female", "intersex", "unknown"]


@dataclass
class RegisterPatientRequest(ApiModel):
    first_name: str
    last_name: str
    email: str
    password: str
    date_of_birth: str
    # Optional per the backend contract (not in the `required` list).
    sex_at_birth: Optional[SexAtBirth] = None
    created_by: Optional[str] = None
    # Recognized key: AUTO_VERIFY_EMAIL — if true, skips email OTP
    # verification and auto-logs the patient in.
    flags: Optional[Dict[str, bool]] = None
    attributes: Optional[Dict[str, JsonValue]] = None
    # Optional driver's license captured during pre-registration ID scan.
    drivers_license: Optional[DriversLicenseSubmission] = None
    # A practice's invite code: a valid, unused code makes the patient that practice's patient (practice_id). An
    # invalid, expired or used code rejects the registration (400, code invalid_invite / invite_expired / invite_used).
    invite_code: Optional[str] = None


@dataclass
class RegisterFieldAgentRequest(ApiModel):
    first_name: str
    last_name: str
    email: str
    password: str
    badge_number: Optional[str] = None
    department: Optional[str] = None


@dataclass
class RefreshTokenRequest(ApiModel):
    refresh_token: str


@dataclass
class VerifyOtpRequest(ApiModel):
    email: str
    otp: str


@dataclass
class VerifyOtpResponse(ApiModel):
    verified: bool


# ─── Patient Reset / Confirm Password ─────────────────────────────

# ─── Resend Email Verification Code ────────────────────────────────

