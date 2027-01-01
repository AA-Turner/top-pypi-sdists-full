"""HealthCloud SDK package.

Every public name is re-exported through :func:`__getattr__` (the same lazy
pattern this package already uses for ``models.openapi``), so touching one name
imports only the module that defines it. A CLI invocation that needs the AMS
admin client therefore no longer pays for all 43 vendor connectors and every
generated model in the SDK -- that eager import graph cost ~1.7s of CPU per
`hc` process, which is what pushed the installed CLI journey suite past its
900s timeout budget.

``import *`` advertises the full public surface through ``__all__``.
``dir(healthcloud)`` also lists the submodules available on demand.
"""

from __future__ import annotations

import re
from importlib import import_module, metadata
from pathlib import Path
from typing import Any

from .errors import HealthCloudError, HealthCloudHTTPError, HealthCloudNetworkError, HTTPErrorMetadata

# name -> module that defines it (relative to this package). Names that used to
# arrive through ``from .models.generated import *`` are not listed here: the
# fallback in ``__getattr__`` resolves them from that package, which is lazy too.
_LAZY_EXPORTS: dict[str, str] = {
    "AddNotificationRequest": ".models.openapi_generated.patient.models.add_notification_request",
    "AddNotificationResponse": ".models.openapi_generated.patient.models.add_notification_response",
    "DeleteDeviceResponse": ".models.openapi_generated.patient.models.delete_device_response",
    "DeviceRegistrationRequest": ".models.openapi_generated.patient.models.device_registration_request",
    "ListDevicesResponse": ".models.openapi_generated.patient.models.list_devices_response",
    "PushConsentRequest": ".models.openapi_generated.patient.models.push_consent_request",
    "PushConsentResponse": ".models.openapi_generated.patient.models.push_consent_response",
    "RegisterDeviceResponse": ".models.openapi_generated.patient.models.register_device_response",
    "DeviceResponse": ".models.openapi_generated.patient.models.device_response",
    "PushRequestStatus": ".models.openapi_generated.patient.models.push_request_status",
    "CheckInsuranceNetworkRequest": ".models.openapi_generated.patient.models.check_insurance_network_request",
    "CheckInsuranceNetworkResponse": ".models.openapi_generated.patient.models.check_insurance_network_response",
    "NetworkPlan": ".models.openapi_generated.patient.models.network_plan",
    "NetworkEvidence": ".models.openapi_generated.patient.models.network_evidence",
    "CoverageChoice": ".models.openapi_generated.patient.models.coverage_choice",
    "StediClaimStatusRequest": ".models.openapi_generated.patient.models.stedi_claim_status_request",
    "StediClaimStatusResponse": ".models.openapi_generated.patient.models.stedi_claim_status_response",
    "BookedSymptomsOperationReceipt": ".models.openapi_generated.patient.models.booked_symptoms_operation_receipt",
    "SubmitBookedSymptomsOperationRequest": ".models.openapi_generated.patient.models.submit_booked_symptoms_operation_request",
    "SubmitEncounterOperationRequest": ".models.openapi_generated.patient.models.submit_encounter_operation_request",
    "EncounterClinicalState": ".models.openapi_generated.patient.models.encounter_clinical_state",
    "EncounterOperationResponse": ".models.openapi_generated.patient.models.encounter_operation_response",
    "SubmitIntakeOperationRequest": ".models.openapi_generated.patient.models.submit_intake_operation_request",
    "IntakeOperationResponse": ".models.openapi_generated.patient.models.intake_operation_response",
    "ObservedIntakeResponse": ".models.openapi_generated.patient.models.observed_intake_response",
    "ApplyPatientFlagsRequest": ".models.openapi_generated.patient.models.apply_patient_flags_request",
    "FlagOperationReceipt": ".models.openapi_generated.patient.models.flag_operation_receipt",
    "AddPatientIntakeRequest": ".models.openapi_generated.patient.models.add_patient_intake_request",
    "AddPatientIntakeResponse": ".models.openapi_generated.patient.models.add_patient_intake_response",
    "AmsClient": ".clients",
    "OidcSignIn": ".oidc",
    "OidcError": ".oidc",
    "AnthropicMessageRequest": ".connectors.anthropic.generated_requests",
    "AnthropicMessageResponse": ".connectors.anthropic.models",
    "AppleAuthDecodeTokenRequest": ".connectors.models",
    "AppleAuthExchangeCodeRequest": ".connectors.models",
    "AthenaCreateAppointmentRequest": ".connectors.models",
    "AthenaCreatePatientRequest": ".connectors.models",
    "AthenaCreateVitalRequest": ".connectors.models",
    "AthenaSearchPatientsRequest": ".connectors.models",
    "CMSSearchHealthPlansRequest": ".connectors.models",
    "CalCreateBookingRequest": ".connectors.models",
    "CalGetAvailableSlotsRequest": ".connectors.models",
    "CancelTestOrderResponse": ".models.openapi_generated.patient.models.cancel_test_order_response",
    "CareQualityDiscoverPatientRequest": ".connectors.models",
    "ConnectorListResponse": ".connectors.models",
    "ConnectorResponse": ".connectors.models",
    "ConnectorsNamespace": ".connectors.namespace",
    "ConnectureCreateSessionRequest": ".connectors.models",
    "CreateDeliveryOrderRequest": ".models.openapi_generated.patient.models.create_delivery_order_request",
    "DeliveryContact": ".models.openapi_generated.patient.models.delivery_contact",
    "DeliveryOrder": ".models.openapi_generated.patient.models.delivery_order",
    "DeliveryPharmacy": ".models.openapi_generated.patient.models.delivery_pharmacy",
    "ElevenLabsSynthesizeRequest": ".connectors.models",
    "Environment": ".config",
    "FedexCreateShipmentRequest": ".connectors.models",
    "FedexTrackShipmentRequest": ".connectors.models",
    "GetTestOrderResponse": ".models.openapi_generated.patient.models.get_test_order_response",
    "GoogleAIEmbedRequest": ".connectors.models",
    "GoogleAIGenerateRequest": ".connectors.models",
    "GooglePlacesNearbySearchRequest": ".connectors.google_places.generated_requests",
    "GooglePlacesNearbySearchResponse": ".connectors.google_places.models",
    "GooglePlacesPlaceDetailsRequest": ".connectors.google_places.generated_requests",
    "GooglePlacesPlaceDetailsResponse": ".connectors.google_places.models",
    "GooglePlacesTextSearchRequest": ".connectors.google_places.generated_requests",
    "GooglePlacesTextSearchResponse": ".connectors.google_places.models",
    "GrokRequest": ".connectors.models",
    "HCSDK": ".sdk",
    "HCSDKConfig": ".config",
    "HealthCloudApiClient": ".core.client",
    "HealthCloudApiError": ".core.client",
    "HealthieCreateAppointmentRequest": ".connectors.models",
    "HealthieCreatePatientRequest": ".connectors.models",
    "ImpiloCreatePatientRequest": ".connectors.models",
    "ImpiloRecordBloodGlucoseRequest": ".connectors.models",
    "ImpiloRecordBloodPressureRequest": ".connectors.models",
    "JunctionOrderTestkitRequest": ".connectors.models",
    "ListDeliveryOrdersResponse": ".models.openapi_generated.patient.models.list_delivery_orders_response",
    "ListOrderItemsResponse": ".models.openapi_generated.patient.models.list_order_items_response",
    "ListTestOrdersResponse": ".models.openapi_generated.patient.models.list_test_orders_response",
    "NPPESSearchProvidersRequest": ".connectors.models",
    "NPPESVerifyProviderRequest": ".connectors.models",
    "OpenAICreateAssistantRequest": ".connectors.models",
    "OpenAIRunAssistantRequest": ".connectors.models",
    "OrderItem": ".models.openapi_generated.patient.models.order_item",
    "OuraBuildAuthUrlRequest": ".connectors.models",
    "OuraGetDataRequest": ".connectors.models",
    "PatientIntakeRequest": ".models.openapi_generated.patient.models.patient_intake_request",
    "PatientIntakeResponse": ".models.openapi_generated.patient.models.patient_intake_response",
    "PlaceTestOrderRequest": ".models.openapi_generated.patient.models.place_test_order_request",
    "PlaceTestOrderResponse": ".models.openapi_generated.patient.models.place_test_order_response",
    "PlaidCreateIdentityVerificationRequest": ".connectors.models",
    "QuestGetResultsRequest": ".connectors.models",
    "QuestPlaceOrderRequest": ".connectors.models",
    "SalesforceCreateCallLogRequest": ".connectors.models",
    "SalesforceCreateCaseRequest": ".connectors.models",
    "ScrapflyScrapeRequest": ".connectors.models",
    "SenaiteCreateClientRequest": ".connectors.models",
    "SenaiteCreateSampleRequest": ".connectors.models",
    "SendgridListTemplatesRequest": ".connectors.sendgrid.models",
    "SendgridListTemplatesResponse": ".connectors.sendgrid.models",
    "SendgridSendEmailRequest": ".connectors.sendgrid.models",
    "SendgridSendEmailResponse": ".connectors.sendgrid.models",
    "ServiceName": ".config",
    "SteadyMDCreateEpisodeRequest": ".connectors.models",
    "SteadyMDCreatePatientRequest": ".connectors.models",
    "StediCheckEligibilityRequest": ".connectors.models",
    "StripeCreateChargeRequest": ".connectors.models",
    "StripeCreateCustomerRequest": ".connectors.models",
    "StripeCreatePaymentIntentRequest": ".connectors.models",
    "StripeCreateSubscriptionRequest": ".connectors.models",
    "TwilioMakeCallRequest": ".connectors.models",
    "TwilioSendSMSRequest": ".connectors.models",
    "UberCreateRiderRequest": ".connectors.models",
    "UberCreateTripRequest": ".connectors.models",
    "WhoopBuildAuthUrlRequest": ".connectors.models",
    "WhoopGetDataRequest": ".connectors.models",
    "ZocdocBookAppointmentRequest": ".connectors.models",
    "ZocdocSearchProvidersRequest": ".connectors.models",
    "ZusCreatePatientRequest": ".connectors.models",
    "ZusGetPatientsRequest": ".connectors.models",
    "openapi_models": ".models",
    "resolve_base_url": ".config",
}

# Keep direct package attributes lazy, just like the named re-exports. Include
# the remaining top-level modules that do not define a re-exported name.
_SUBMODULES = frozenset({path.split(".")[1] for path in _LAZY_EXPORTS.values()} | {"enums", "errors", "http"})


def __getattr__(name: str) -> Any:
    """Import the defining module on first access, then cache the value."""
    module_path = _LAZY_EXPORTS.get(name)
    if module_path is not None:
        value = getattr(import_module(module_path, __name__), name)
    elif name in _SUBMODULES:
        value = import_module(f".{name}", __name__)
    else:
        # The eager star-export of ``models.generated`` is preserved this way: an
        # unknown name is looked up there, and that package resolves it lazily.
        value = getattr(import_module(".models.generated", __name__), name)
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    return sorted(set(globals()) | set(__all__) | _SUBMODULES)


def _read_version() -> str:
    pyproject_path = Path(__file__).resolve().parent.parent / "pyproject.toml"
    if pyproject_path.exists():
        pyproject_text = pyproject_path.read_text(encoding="utf-8")
        match = re.search(r'^version\s*=\s*"([^"]+)"', pyproject_text, re.MULTILINE)
        if match:
            return match.group(1)

    try:
        return metadata.version("healthcloud-sdk")
    except metadata.PackageNotFoundError:
        return "0.0.0"


__version__ = _read_version()

__all__ = [
    *_LAZY_EXPORTS,
    "AmsApplicationAgentsResponse",
    "HealthCloudError",
    "HealthCloudHTTPError",
    "HTTPErrorMetadata",
    "HealthCloudNetworkError",
]
