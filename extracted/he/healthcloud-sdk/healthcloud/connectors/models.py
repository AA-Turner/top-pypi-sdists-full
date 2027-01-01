"""Typed response and request models for connector clients.

All connector gateway responses are wrapped in ConnectorResponse (single object)
or ConnectorListResponse (collection).  Per-connector request models are defined
below for the primary operations of each connector.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import ClassVar

from ..models.base import ApiModel, JsonValue

# ---------------------------------------------------------------------------
# Shared envelope models
# ---------------------------------------------------------------------------


@dataclass
class ConnectorResponse(ApiModel):
    """Generic envelope for a single-object connector gateway response."""

    data: JsonValue | None = None
    payload_type: ClassVar[type[ApiModel] | None] = None

    def __post_init__(self) -> None:
        if self.payload_type is not None and isinstance(self.data, dict):
            self.data = self.payload_type.from_dict(self.data)  # type: ignore[assignment]

    @classmethod
    def from_dict(cls, data: JsonValue) -> ConnectorResponse:  # type: ignore[override]
        if isinstance(data, dict):
            return cls(data=data)
        return cls(data=data)

    def to_dict(self) -> dict[str, JsonValue]:
        return {"data": self.data}


@dataclass
class ConnectorListResponse(ApiModel):
    """Generic envelope for a collection connector gateway response."""

    items: list[JsonValue] = field(default_factory=list)
    item_type: ClassVar[type[ApiModel] | None] = None

    def __post_init__(self) -> None:
        if self.item_type is not None:
            self.items = [self.item_type.from_dict(item) if isinstance(item, dict) else item for item in self.items]  # type: ignore[assignment]

    @classmethod
    def from_dict(cls, data: JsonValue) -> ConnectorListResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            # Support {"items": [...]} or {"data": [...]} shaped responses
            for key in ("items", "data", "results", "records"):
                if key in data and isinstance(data[key], list):
                    return cls(items=data[key])
        return cls(items=[data] if data is not None else [])

    def to_dict(self) -> dict[str, JsonValue]:
        return {"items": self.items}


# ---------------------------------------------------------------------------
# Apple Auth
# ---------------------------------------------------------------------------


@dataclass
class AppleAuthExchangeCodeRequest(ApiModel):
    authorization_code: str = ""
    mode: str = "sandbox"


@dataclass
class AppleAuthDecodeTokenRequest(ApiModel):
    id_token: str = ""
    mode: str = "sandbox"


# ---------------------------------------------------------------------------
# Athena Health
# ---------------------------------------------------------------------------


@dataclass
class AthenaSearchPatientsRequest(ApiModel):
    first_name: str = ""
    last_name: str = ""
    department_id: str = ""
    provider_id: str = ""
    dob: str | None = None
    gender: str | None = None
    home_phone: str | None = None
    mobile_phone: str | None = None
    ssn: str | None = None
    email: str | None = None
    limit: int = 30


@dataclass
class AthenaCreatePatientRequest(ApiModel):
    first_name: str = ""
    last_name: str = ""
    date_of_birth: str = ""
    sex_at_birth: str = ""
    department_id: str | None = None
    email: str | None = None
    home_phone: str | None = None
    mobile_phone: str | None = None
    ssn: str | None = None
    street_address: str | None = None
    city: str | None = None
    state: str | None = None
    zip_code: str | None = None


@dataclass
class AthenaCreateAppointmentRequest(ApiModel):
    patient_id: str = ""
    appointment_type_id: str = ""
    appointment_time: str = ""
    date: str = ""
    department_id: str | None = None
    provider_id: str | None = None


@dataclass
class AthenaCreateVitalRequest(ApiModel):
    patient_id: str = ""
    readings: list[JsonValue] = field(default_factory=list)
    source: str | None = None
    department_id: str | None = None


# ---------------------------------------------------------------------------
# Cal.com
# ---------------------------------------------------------------------------


@dataclass
class CalCreateBookingRequest(ApiModel):
    booking: dict[str, JsonValue] = field(default_factory=dict)
    mode: str = "sandbox"


@dataclass
class CalGetAvailableSlotsRequest(ApiModel):
    start_date: JsonValue = None
    end_date: JsonValue = None
    mode: str = "sandbox"
    event_type_id: int | None = None


# ---------------------------------------------------------------------------
# CareQuality
# ---------------------------------------------------------------------------


@dataclass
class CareQualityDiscoverPatientRequest(ApiModel):
    mode: str = "sandbox"
    member_id: str | None = None
    first_name: str | None = None
    middle_name: str | None = None
    last_name: str | None = None
    birth_date: str | None = None
    sex: str | None = None
    ssn: str | None = None
    street: str | None = None
    city: str | None = None
    state: str | None = None
    zip_code: str | None = None
    home_phone: str | None = None
    work_phone: str | None = None


# ---------------------------------------------------------------------------
# CMS
# ---------------------------------------------------------------------------


@dataclass
class CMSSearchHealthPlansRequest(ApiModel):
    state: str = ""
    zip_code: str = ""
    county_fips: str = ""
    mode: str = "sandbox"
    year: int | None = None
    market: str | None = None
    order: str | None = None
    offset: int | None = None
    limit: int | None = None


# ---------------------------------------------------------------------------
# ElevenLabs
# ---------------------------------------------------------------------------


@dataclass
class ElevenLabsSynthesizeRequest(ApiModel):
    voice_id: str = ""
    text: str = ""
    mode: str = "sandbox"
    model_id: str | None = None
    voice_settings: dict[str, JsonValue] | None = None
    output_format: str | None = None
    language_code: str | None = None
    seed: int | None = None


# ---------------------------------------------------------------------------
# FedEx
# ---------------------------------------------------------------------------


@dataclass
class FedexCreateShipmentRequest(ApiModel):
    name: str = ""
    phone: str = ""
    street_address: str = ""
    zip: str = ""
    city: str = ""
    state: str = ""


@dataclass
class FedexTrackShipmentRequest(ApiModel):
    tracking_number: str = ""


# ---------------------------------------------------------------------------
# Google AI
# ---------------------------------------------------------------------------


@dataclass
class GoogleAIGenerateRequest(ApiModel):
    mode: str = "sandbox"
    prompt: str = ""
    model: str | None = None
    contents: list[JsonValue] | None = None


@dataclass
class GoogleAIEmbedRequest(ApiModel):
    text: str = ""
    mode: str = "sandbox"
    model: str | None = None


# ---------------------------------------------------------------------------
# Grok
# ---------------------------------------------------------------------------


@dataclass
class GrokRequest(ApiModel):
    """Request model for Grok AI operations.

    ``mode`` defaults to ``"sandbox"``; the backend defaults to sandbox when
    omitted.  Pass ``mode="live"`` only to target the live Grok API.
    """

    content: str = ""
    mode: str = "sandbox"
    model: str | None = None
    max_tokens: int | None = None
    temperature: float | None = None


# ---------------------------------------------------------------------------
# Healthie
# ---------------------------------------------------------------------------


@dataclass
class HealthieCreatePatientRequest(ApiModel):
    input: dict[str, JsonValue] = field(default_factory=dict)
    mode: str = "sandbox"
    healthie_context: dict[str, JsonValue] | None = None


@dataclass
class HealthieCreateAppointmentRequest(ApiModel):
    input: dict[str, JsonValue] = field(default_factory=dict)
    mode: str = "sandbox"
    auth_context: dict[str, JsonValue] | None = None


# ---------------------------------------------------------------------------
# Impilo
# ---------------------------------------------------------------------------


@dataclass
class ImpiloCreatePatientRequest(ApiModel):
    first_name: str = ""
    last_name: str = ""
    mode: str = "sandbox"


@dataclass
class ImpiloRecordBloodPressureRequest(ApiModel):
    reading_timestamp: str = ""
    systolic: float = 0.0
    diastolic: float = 0.0
    mode: str = "sandbox"


@dataclass
class ImpiloRecordBloodGlucoseRequest(ApiModel):
    reading_timestamp: str = ""
    glucose: float = 0.0
    mode: str = "sandbox"


# ---------------------------------------------------------------------------
# NPPES
# ---------------------------------------------------------------------------


@dataclass
class NPPESSearchProvidersRequest(ApiModel):
    mode: str = "sandbox"
    first_name: str | None = None
    last_name: str | None = None
    organization_name: str | None = None
    taxonomy_description: str | None = None
    city: str | None = None
    state: str | None = None
    postal_code: str | None = None
    enumeration_type: str | None = None
    limit: int = 10


@dataclass
class NPPESVerifyProviderRequest(ApiModel):
    npi: str = ""
    provider_type: str = "1"
    mode: str = "sandbox"


# ---------------------------------------------------------------------------
# OpenAI
# ---------------------------------------------------------------------------


@dataclass
class OpenAIRunAssistantRequest(ApiModel):
    """Request model for running an OpenAI assistant.

    ``mode`` defaults to ``"sandbox"``; the backend defaults to sandbox when
    omitted.  Pass ``mode="live"`` to target the live OpenAI API.
    """

    assistant_id: str = ""
    messages: list[JsonValue] = field(default_factory=list)
    environment: str = "dev"
    mode: str = "sandbox"
    tools: list[JsonValue] | None = None
    mcp_urls: list[JsonValue] | None = None


@dataclass
class OpenAICreateAssistantRequest(ApiModel):
    """Request model for creating an OpenAI assistant.

    ``mode`` defaults to ``"sandbox"``; the backend defaults to sandbox when
    omitted.  Pass ``mode="live"`` to target the live OpenAI API.
    """

    name: str = ""
    environment: str = "dev"
    mode: str = "sandbox"
    description: str | None = None
    model: str | None = None
    tools: list[JsonValue] | None = None
    mcp_urls: list[JsonValue] | None = None


# ---------------------------------------------------------------------------
# Oura
# ---------------------------------------------------------------------------


@dataclass
class OuraGetDataRequest(ApiModel):
    access_token: str = ""
    start_date: str | None = None
    end_date: str | None = None


@dataclass
class OuraBuildAuthUrlRequest(ApiModel):
    redirect_uri: str = ""
    scopes: list[JsonValue] | None = None
    state: str | None = None


# ---------------------------------------------------------------------------
# Plaid
# ---------------------------------------------------------------------------


@dataclass
class PlaidCreateIdentityVerificationRequest(ApiModel):
    client_user_id: str = ""
    email_address: str | None = None
    phone_number: str | None = None
    date_of_birth: str | None = None
    given_name: str | None = None
    family_name: str | None = None
    street: str | None = None
    city: str | None = None
    region: str | None = None
    postal_code: str | None = None
    country: str | None = None
    is_shareable: bool = True
    gave_consent: bool = True


# ---------------------------------------------------------------------------
# Quest
# ---------------------------------------------------------------------------


@dataclass
class QuestPlaceOrderRequest(ApiModel):
    hl7_message: str = ""


@dataclass
class QuestGetResultsRequest(ApiModel):
    patient_id: str | None = None
    start_date: str | None = None
    end_date: str | None = None


# ---------------------------------------------------------------------------
# Salesforce
# ---------------------------------------------------------------------------


@dataclass
class SalesforceCreateCaseRequest(ApiModel):
    """Request model for creating a Salesforce case.

    ``mode`` defaults to ``"sandbox"``; the backend defaults to sandbox when
    omitted.  Pass ``mode="live"`` to target the live Salesforce org.
    """

    environment: str = "dev"


@dataclass
class SalesforceCreateCallLogRequest(ApiModel):
    """Request model for creating a Salesforce call log.

    ``mode`` defaults to ``"sandbox"``; the backend defaults to sandbox when
    omitted.  Pass ``mode="live"`` to target the live Salesforce org.
    """

    environment: str = "dev"


# ---------------------------------------------------------------------------
# Scrapfly
# ---------------------------------------------------------------------------


@dataclass
class ScrapflyScrapeRequest(ApiModel):
    url: str = ""
    mode: str = "sandbox"
    render_js: bool = True
    asp: bool = True
    rendering_wait: int | None = None


# ---------------------------------------------------------------------------
# Senaite
# ---------------------------------------------------------------------------


@dataclass
class SenaiteCreateClientRequest(ApiModel):
    title: str = ""
    name: str = ""
    client_id: str = ""
    email_address: str = ""
    username: str = ""
    mode: str = "sandbox"
    phone: str = ""


@dataclass
class SenaiteCreateSampleRequest(ApiModel):
    client_uid: str = ""
    contact_uid: str = ""
    sample_type_uid: str = ""
    date_sampled: str = ""
    username: str = ""
    mode: str = "sandbox"
    priority: str = "Normal"
    analyses_uids: list[JsonValue] | None = None


# ---------------------------------------------------------------------------
# SteadyMD
# ---------------------------------------------------------------------------


@dataclass
class SteadyMDCreatePatientRequest(ApiModel):
    first_name: str = ""
    last_name: str = ""
    dob: str = ""
    gender: str = ""
    email: str = ""
    phone: str = ""
    state: str = ""
    mode: str = "sandbox"
    program_id: str | None = None


@dataclass
class SteadyMDCreateEpisodeRequest(ApiModel):
    patient_id: str = ""
    mode: str = "sandbox"
    program_id: str | None = None


# ---------------------------------------------------------------------------
# Stedi
# ---------------------------------------------------------------------------


@dataclass
class StediCheckEligibilityRequest(ApiModel):
    trading_partner_service_id: str = ""
    member_id: str = ""
    first_name: str = ""
    last_name: str = ""
    date_of_birth: str = ""
    mode: str = "sandbox"
    service_type_codes: list[JsonValue] | None = None
    npi: str | None = None
    provider_first_name: str | None = None
    provider_last_name: str | None = None
    organization_name: str | None = None


# ---------------------------------------------------------------------------
# Stripe
# ---------------------------------------------------------------------------


@dataclass
class StripeCreateCustomerRequest(ApiModel):
    mode: str = "sandbox"
    email: str | None = None
    name: str | None = None
    phone: str | None = None


@dataclass
class StripeCreateChargeRequest(ApiModel):
    amount: int = 0
    currency: str = "usd"
    mode: str = "sandbox"
    source: str | None = None
    customer: str | None = None
    description: str | None = None


@dataclass
class StripeCreatePaymentIntentRequest(ApiModel):
    amount: int = 0
    currency: str = "usd"
    mode: str = "sandbox"
    customer: str | None = None
    payment_method: str | None = None
    confirm: bool | None = None


@dataclass
class StripeCreateSubscriptionRequest(ApiModel):
    customer: str = ""
    items: list[JsonValue] = field(default_factory=list)
    mode: str = "sandbox"
    default_payment_method: str | None = None


# ---------------------------------------------------------------------------
# Twilio
# ---------------------------------------------------------------------------


@dataclass
class TwilioSendSMSRequest(ApiModel):
    to: str = ""
    body: str = ""
    from_number: str = ""
    mode: str = "sandbox"
    from_: str | None = None


@dataclass
class TwilioMakeCallRequest(ApiModel):
    to: str = ""
    twiml: str = ""
    from_number: str = ""
    mode: str = "sandbox"
    from_: str | None = None


# ---------------------------------------------------------------------------
# Uber
# ---------------------------------------------------------------------------


@dataclass
class UberCreateTripRequest(ApiModel):
    rider_id: str = ""
    start_latitude: float = 0.0
    start_longitude: float = 0.0
    end_latitude: float = 0.0
    end_longitude: float = 0.0
    start_address: str | None = None
    end_address: str | None = None
    pickup_time: str | None = None
    patient_note: str | None = None


@dataclass
class UberCreateRiderRequest(ApiModel):
    first_name: str = ""
    last_name: str = ""
    phone_number: str = ""
    email: str | None = None


# ---------------------------------------------------------------------------
# WHOOP
# ---------------------------------------------------------------------------


@dataclass
class WhoopGetDataRequest(ApiModel):
    access_token: str = ""
    start: str | None = None
    end: str | None = None
    next_token: str | None = None


@dataclass
class WhoopBuildAuthUrlRequest(ApiModel):
    redirect_uri: str = ""
    scopes: list[JsonValue] | None = None
    state: str | None = None


# ---------------------------------------------------------------------------
# Zocdoc
# ---------------------------------------------------------------------------


@dataclass
class ZocdocSearchProvidersRequest(ApiModel):
    mode: str = "sandbox"
    insurance_id: str | None = None
    specialty: str | None = None
    address: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    radius_in_miles: int | None = None
    gender: str | None = None
    patient_type: str | None = None
    start_date: str | None = None
    page: int | None = None
    page_size: int | None = None


@dataclass
class ZocdocBookAppointmentRequest(ApiModel):
    slot_id: str = ""
    patient_info: dict[str, JsonValue] = field(default_factory=dict)
    mode: str = "sandbox"
    appointment_type: str | None = None
    notes: str | None = None


# ---------------------------------------------------------------------------
# Zus
# ---------------------------------------------------------------------------


@dataclass
class ZusGetPatientsRequest(ApiModel):
    pass


@dataclass
class ZusCreatePatientRequest(ApiModel):
    pass


# ---------------------------------------------------------------------------
# Junction
# ---------------------------------------------------------------------------


@dataclass
class JunctionOrderTestkitRequest(ApiModel):
    mode: str = "sandbox"


# ---------------------------------------------------------------------------
# Connecture
# ---------------------------------------------------------------------------


@dataclass
class ConnectureCreateSessionRequest(ApiModel):
    mode: str = "sandbox"
    sessions: list[JsonValue] | None = None
    session: dict[str, JsonValue] | None = None
    token: str | None = None


__all__ = [
    "ConnectorResponse",
    "ConnectorListResponse",
    # Apple Auth
    "AppleAuthExchangeCodeRequest",
    "AppleAuthDecodeTokenRequest",
    # Athena
    "AthenaSearchPatientsRequest",
    "AthenaCreatePatientRequest",
    "AthenaCreateAppointmentRequest",
    "AthenaCreateVitalRequest",
    # Cal
    "CalCreateBookingRequest",
    "CalGetAvailableSlotsRequest",
    # CareQuality
    "CareQualityDiscoverPatientRequest",
    # CMS
    "CMSSearchHealthPlansRequest",
    # ElevenLabs
    "ElevenLabsSynthesizeRequest",
    # FedEx
    "FedexCreateShipmentRequest",
    "FedexTrackShipmentRequest",
    # Google AI
    "GoogleAIGenerateRequest",
    "GoogleAIEmbedRequest",
    # Grok
    "GrokRequest",
    # Healthie
    "HealthieCreatePatientRequest",
    "HealthieCreateAppointmentRequest",
    # Impilo
    "ImpiloCreatePatientRequest",
    "ImpiloRecordBloodPressureRequest",
    "ImpiloRecordBloodGlucoseRequest",
    # NPPES
    "NPPESSearchProvidersRequest",
    "NPPESVerifyProviderRequest",
    # OpenAI
    "OpenAIRunAssistantRequest",
    "OpenAICreateAssistantRequest",
    # Oura
    "OuraGetDataRequest",
    "OuraBuildAuthUrlRequest",
    # Plaid
    "PlaidCreateIdentityVerificationRequest",
    # Quest
    "QuestPlaceOrderRequest",
    "QuestGetResultsRequest",
    # Salesforce
    "SalesforceCreateCaseRequest",
    "SalesforceCreateCallLogRequest",
    # Scrapfly
    "ScrapflyScrapeRequest",
    # Senaite
    "SenaiteCreateClientRequest",
    "SenaiteCreateSampleRequest",
    # SteadyMD
    "SteadyMDCreatePatientRequest",
    "SteadyMDCreateEpisodeRequest",
    # Stedi
    "StediCheckEligibilityRequest",
    # Stripe
    "StripeCreateCustomerRequest",
    "StripeCreateChargeRequest",
    "StripeCreatePaymentIntentRequest",
    "StripeCreateSubscriptionRequest",
    # Twilio
    "TwilioSendSMSRequest",
    "TwilioMakeCallRequest",
    # Uber
    "UberCreateTripRequest",
    "UberCreateRiderRequest",
    # WHOOP
    "WhoopGetDataRequest",
    "WhoopBuildAuthUrlRequest",
    # Zocdoc
    "ZocdocSearchProvidersRequest",
    "ZocdocBookAppointmentRequest",
    # Zus
    "ZusGetPatientsRequest",
    "ZusCreatePatientRequest",
    # Junction
    "JunctionOrderTestkitRequest",
    # Connecture
    "ConnectureCreateSessionRequest",
]


# Compatibility aliases for older model imports.
VendorResponse = ConnectorResponse
VendorListResponse = ConnectorListResponse
