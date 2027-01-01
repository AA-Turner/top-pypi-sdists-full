"""Client for the HealthCloud Core HTTP API."""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Mapping
from http.client import HTTPConnection, HTTPSConnection
from urllib.parse import SplitResult, quote, urlencode, urlsplit
from uuid import UUID

from pydantic import BaseModel, TypeAdapter

from healthcloud.models.openapi_generated.core_api.models import (
    AppointmentVideoToken,
    ApprovalAttempt,
    ApprovalReview,
    CreateDraft,
    CreateNotificationRequest,
    DeleteDeviceResponse,
    DeviceRegistrationRequest,
    DraftPage,
    DraftResponse,
    EditDraft,
    EncounterStatusListResponse,
    ListDevicesResponse,
    ListEncounterMessagesResponse,
    ListNotificationsResponse,
    MarkNotificationReadRequest,
    MedicationLookupResponse,
    NotificationRecord,
    OrderReceipt,
    PatientIdentityResponse,
    PatientOrderStatus,
    PhotonAvailability,
    PhotonPharmacy,
    PlatformPhotonPrescriberStatus,
    PractitionerIdentityResponse,
    PrescriberAvailability,
    ProviderSelfProfile,
    ProviderSelfProfilePatch,
    ProviderSymptomReport,
    ProviderSymptomReportList,
    PushConsentRequest,
    PushConsentResponse,
    RegisterDeviceResponse,
    ReserveApproval,
    ScheduledVideoAppointments,
    SelfPrescriberConnection,
    SendEncounterMessageRequest,
    SendEncounterMessageResponse,
    SubmitOrder,
    VerifiedApproval,
    VerifyApproval,
)

_PHOTON_TOKEN = re.compile(r"[\x21-\x7e]{1,8192}")
_BEARER = re.compile(r"[A-Za-z0-9._~+/-]+=*")
_LOOPBACK = frozenset({"localhost", "127.0.0.1", "::1"})


class HealthCloudApiError(Exception):
    """Safe SDK diagnostics for an unsuccessful Core call."""

    def __init__(self, code: str, status_code: int | None = None) -> None:
        self.code = code
        self.status_code = status_code
        super().__init__(code if status_code is None else f"{code} (HTTP {status_code})")


def _trusted_origin(value: str) -> SplitResult:
    try:
        url = urlsplit(value)
        safe_protocol = url.scheme == "https" or (url.scheme == "http" and url.hostname in _LOOPBACK)
        if (
            safe_protocol
            and url.hostname
            and url.username is None
            and url.password is None
            and url.path in ("", "/")
            and not url.query
            and not url.fragment
            and (url.port is None or url.port > 0)
        ):
            return url
    except TypeError, ValueError:
        # URL parsing errors can contain the caller's original input.
        pass
    raise HealthCloudApiError("invalid_origin")


def _core_path(
    template: str,
    path_params: Mapping[str, str] | None,
    query: Mapping[str, str | int | bool | None] | None,
) -> str:
    try:
        if path_params:
            if any(
                not isinstance(value, str) or not value.strip() or value in (".", "..")
                for value in path_params.values()
            ):
                raise ValueError
            template = template.format_map({key: quote(value, safe="") for key, value in path_params.items()})
        query_string = urlencode(
            {
                key: str(value).lower() if isinstance(value, bool) else value
                for key, value in (query or {}).items()
                if value is not None
            }
        )
        return f"{template}?{query_string}" if query_string else template
    except Exception:
        pass
    raise HealthCloudApiError("invalid_request")


class HealthCloudApiClient:
    """Use a fresh caller-supplied OIDC bearer for each Core API call."""

    def __init__(self, *, base_url: str, access_token_provider: Callable[[], str]) -> None:
        self._origin = _trusted_origin(base_url)
        self._access_token_provider = access_token_provider

    def get_patient_identity(self) -> PatientIdentityResponse:
        return self._send("GET", "/v1/me/patient-identity", 200, PatientIdentityResponse)

    def get_practitioner_identity(self) -> PractitionerIdentityResponse:
        return self._send("GET", "/v1/me/practitioner-identity", 200, PractitionerIdentityResponse)

    def enroll_practitioner(self) -> PractitionerIdentityResponse:
        return self._send("POST", "/v1/me/practitioner-enrollment", 200, PractitionerIdentityResponse)

    def get_provider_self_profile(self) -> ProviderSelfProfile:
        return self._send("GET", "/v1/provider/me", 200, ProviderSelfProfile)

    def update_provider_self_profile(self, body: ProviderSelfProfilePatch) -> ProviderSelfProfile:
        return self._send("PATCH", "/v1/provider/me", 200, ProviderSelfProfile, body)

    def list_assigned_encounters(
        self, *, limit: int | None = None, offset: int | None = None
    ) -> EncounterStatusListResponse:
        return self._send(
            "GET",
            "/v1/provider/encounters",
            200,
            EncounterStatusListResponse,
            query={"limit": limit, "offset": offset},
        )

    def list_encounter_intake(
        self, encounter_id: str, *, limit: int | None = None, offset: int | None = None
    ) -> ProviderSymptomReportList:
        return self._send(
            "GET",
            "/v1/provider/encounters/{encounter_id}/intake",
            200,
            ProviderSymptomReportList,
            path_params={"encounter_id": encounter_id},
            query={"limit": limit, "offset": offset},
        )

    def get_encounter_intake(self, encounter_id: str, report_id: str) -> ProviderSymptomReport:
        return self._send(
            "GET",
            "/v1/provider/encounters/{encounter_id}/intake/{report_id}",
            200,
            ProviderSymptomReport,
            path_params={"encounter_id": encounter_id, "report_id": report_id},
        )

    def list_push_devices(self) -> ListDevicesResponse:
        return self._send("GET", "/v1/me/push-devices", 200, ListDevicesResponse)

    def register_push_device(self, body: DeviceRegistrationRequest) -> RegisterDeviceResponse:
        return self._send("POST", "/v1/me/push-devices", 201, RegisterDeviceResponse, body)

    def remove_push_device(self, device_id: str | UUID) -> DeleteDeviceResponse:
        try:
            device_id = UUID(str(device_id))
        except Exception:
            device_id = None
        if device_id is None:
            raise HealthCloudApiError("invalid_request")
        return self._send("DELETE", f"/v1/me/push-devices/{device_id}", 200, DeleteDeviceResponse)

    def get_push_consent(self) -> PushConsentResponse:
        return self._send("GET", "/v1/me/push-consent", 200, PushConsentResponse)

    def set_push_consent(self, body: PushConsentRequest) -> PushConsentResponse:
        return self._send("PUT", "/v1/me/push-consent", 200, PushConsentResponse, body)

    def get_patient_prescription_order_status(self, order_id: str) -> PatientOrderStatus:
        return self._send(
            "GET",
            "/v1/me/prescription-orders/{order_id}",
            200,
            PatientOrderStatus,
            path_params={"order_id": order_id},
        )

    def lookup_provider_medications(self, q: str) -> MedicationLookupResponse:
        return self._send("GET", "/v1/provider/medications/lookup", 200, MedicationLookupResponse, query={"q": q})

    def get_provider_photon_availability(
        self,
        encounter_id: str,
        expected_organization_id: str | None = None,
        include_browser_configuration: bool | None = None,
        include_patient_status: bool | None = None,
    ) -> PhotonAvailability:
        return self._send(
            "GET",
            "/v1/provider/encounters/{encounter_id}/photon-availability",
            200,
            PhotonAvailability,
            path_params={"encounter_id": encounter_id},
            query={
                "expected_organization_id": expected_organization_id,
                "include_browser_configuration": include_browser_configuration,
                "include_patient_status": include_patient_status,
            },
        )

    def get_photon_prescriber_availability(self, encounter_id: str) -> PrescriberAvailability:
        return self._send(
            "GET",
            "/v1/provider/encounters/{encounter_id}/photon-prescriber",
            200,
            PrescriberAvailability,
            path_params={"encounter_id": encounter_id},
        )

    def prepare_photon_patient(self, encounter_id: str) -> None:
        """Prepare the encounter's synthetic patient for e-prescribing (DEV)."""
        return self._send(
            "POST",
            "/v1/provider/encounters/{encounter_id}/photon-patient",
            204,
            None,
            path_params={"encounter_id": encounter_id},
        )

    def connect_photon_prescriber(self, encounter_id: str, photon_access_token: str) -> None:
        """Link the caller's e-prescribing account. The token is the one from the e-prescribing sign-in."""
        if not isinstance(photon_access_token, str) or not _PHOTON_TOKEN.fullmatch(photon_access_token):
            raise HealthCloudApiError("invalid_request")
        return self._send(
            "POST",
            "/v1/provider/encounters/{encounter_id}/photon-prescriber",
            204,
            None,
            path_params={"encounter_id": encounter_id},
            headers={"X-Photon-Access-Token": photon_access_token},
        )

    def get_self_photon_prescriber(self) -> SelfPrescriberConnection:
        return self._send("GET", "/v1/provider/me/photon-prescriber", 200, SelfPrescriberConnection)

    def platform_get_photon_prescriber(self, tenant_id: str, practitioner_id: str) -> PlatformPhotonPrescriberStatus:
        return self._send(
            "GET",
            "/provider/platform/providers/{tenant_id}/{practitioner_id}/photon-prescriber",
            200,
            PlatformPhotonPrescriberStatus,
            path_params={"tenant_id": tenant_id, "practitioner_id": practitioner_id},
        )

    def platform_resend_photon_prescriber_invite(self, tenant_id: str, practitioner_id: str, version_id: str) -> None:
        return self._send(
            "POST",
            "/provider/platform/providers/{tenant_id}/{practitioner_id}/photon-prescriber/resend",
            204,
            None,
            path_params={"tenant_id": tenant_id, "practitioner_id": practitioner_id},
            query={"version_id": version_id},
        )

    def list_prescription_drafts(
        self, encounter_id: str, limit: int | None = None, offset: int | None = None
    ) -> DraftPage:
        return self._send(
            "GET",
            "/v1/provider/encounters/{encounter_id}/prescription-drafts",
            200,
            DraftPage,
            path_params={"encounter_id": encounter_id},
            query={"limit": limit, "offset": offset},
        )

    def get_prescription_draft(self, encounter_id: str, draft_id: str) -> DraftResponse:
        return self._send(
            "GET",
            "/v1/provider/encounters/{encounter_id}/prescription-drafts/{draft_id}",
            200,
            DraftResponse,
            path_params={"encounter_id": encounter_id, "draft_id": draft_id},
        )

    def get_current_prescription_approval(self, encounter_id: str, draft_id: str) -> ApprovalAttempt:
        return self._send(
            "GET",
            "/v1/provider/encounters/{encounter_id}/prescription-drafts/{draft_id}/photon-approvals/current",
            200,
            ApprovalAttempt,
            path_params={"encounter_id": encounter_id, "draft_id": draft_id},
        )

    def get_prescription_order(self, encounter_id: str, draft_id: str) -> OrderReceipt:
        return self._send(
            "GET",
            "/v1/provider/encounters/{encounter_id}/prescription-drafts/{draft_id}/photon-orders/current",
            200,
            OrderReceipt,
            path_params={"encounter_id": encounter_id, "draft_id": draft_id},
        )

    def verify_photon_order_readback(self, encounter_id: str, draft_id: str) -> OrderReceipt:
        return self._send(
            "GET",
            "/v1/provider/encounters/{encounter_id}/prescription-drafts/{draft_id}/photon-orders/current/verification",
            200,
            OrderReceipt,
            path_params={"encounter_id": encounter_id, "draft_id": draft_id},
        )

    def search_photon_pickup_pharmacies(self, encounter_id: str, draft_id: str, name: str) -> list[PhotonPharmacy]:
        return self._send(
            "GET",
            "/v1/provider/encounters/{encounter_id}/prescription-drafts/{draft_id}/photon-pharmacies",
            200,
            list[PhotonPharmacy],
            path_params={"encounter_id": encounter_id, "draft_id": draft_id},
            query={"name": name},
        )

    def create_prescription_draft(self, encounter_id: str, body: CreateDraft) -> DraftResponse:
        return self._send(
            "POST",
            "/v1/provider/encounters/{encounter_id}/prescription-drafts",
            (200, 201),
            DraftResponse,
            body,
            path_params={"encounter_id": encounter_id},
        )

    def edit_prescription_draft(self, encounter_id: str, draft_id: str, body: EditDraft) -> DraftResponse:
        return self._send(
            "PATCH",
            "/v1/provider/encounters/{encounter_id}/prescription-drafts/{draft_id}",
            200,
            DraftResponse,
            body,
            path_params={"encounter_id": encounter_id, "draft_id": draft_id},
        )

    def start_prescription_approval(
        self, encounter_id: str, draft_id: str, *, reservation: ReserveApproval | None = None
    ) -> ApprovalReview:
        return self._send(
            "POST",
            "/v1/provider/encounters/{encounter_id}/prescription-drafts/{draft_id}/photon-approvals",
            200,
            ApprovalReview,
            reservation,
            path_params={"encounter_id": encounter_id, "draft_id": draft_id},
        )

    def verify_prescription_approval(
        self, encounter_id: str, draft_id: str, approval_id: str, body: VerifyApproval
    ) -> VerifiedApproval:
        return self._send(
            "PUT",
            "/v1/provider/encounters/{encounter_id}/prescription-drafts/{draft_id}/photon-approvals/{approval_id}/verification",
            200,
            VerifiedApproval,
            body,
            path_params={"encounter_id": encounter_id, "draft_id": draft_id, "approval_id": approval_id},
        )

    def submit_prescription_order(self, encounter_id: str, draft_id: str, body: SubmitOrder) -> OrderReceipt:
        return self._send(
            "POST",
            "/v1/provider/encounters/{encounter_id}/prescription-drafts/{draft_id}/photon-orders",
            200,
            OrderReceipt,
            body,
            path_params={"encounter_id": encounter_id, "draft_id": draft_id},
        )

    def list_encounter_messages(self, encounter_id: str) -> ListEncounterMessagesResponse:
        return self._send(
            "GET",
            "/v1/me/encounters/{encounter_id}/messages",
            200,
            ListEncounterMessagesResponse,
            path_params={"encounter_id": encounter_id},
        )

    def send_encounter_message(
        self, encounter_id: str, body: SendEncounterMessageRequest
    ) -> SendEncounterMessageResponse:
        return self._send(
            "POST",
            "/v1/me/encounters/{encounter_id}/messages",
            (200, 201),
            SendEncounterMessageResponse,
            body,
            path_params={"encounter_id": encounter_id},
        )

    def list_provider_encounter_messages(self, encounter_id: str) -> ListEncounterMessagesResponse:
        return self._send(
            "GET",
            "/v1/provider/encounters/{encounter_id}/messages",
            200,
            ListEncounterMessagesResponse,
            path_params={"encounter_id": encounter_id},
        )

    def send_provider_encounter_message(
        self, encounter_id: str, body: SendEncounterMessageRequest
    ) -> SendEncounterMessageResponse:
        return self._send(
            "POST",
            "/v1/provider/encounters/{encounter_id}/messages",
            (200, 201),
            SendEncounterMessageResponse,
            body,
            path_params={"encounter_id": encounter_id},
        )

    def list_notifications(
        self, limit: int | None = None, unread_only: bool | None = None
    ) -> ListNotificationsResponse:
        return self._send(
            "GET",
            "/v1/me/notifications",
            200,
            ListNotificationsResponse,
            query={"limit": limit, "unread_only": unread_only},
        )

    def add_notification(self, body: CreateNotificationRequest) -> NotificationRecord:
        return self._send(
            "POST",
            "/v1/me/notifications",
            201,
            NotificationRecord,
            body,
        )

    def mark_notification_read(self, notification_id: str, body: MarkNotificationReadRequest) -> NotificationRecord:
        return self._send(
            "PUT",
            "/v1/me/notifications/{notification_id}",
            200,
            NotificationRecord,
            body,
            path_params={"notification_id": notification_id},
        )

    def create_appointment_telehealth_token(self, appointment_id: str) -> AppointmentVideoToken:
        return self._send(
            "POST",
            "/v1/me/appointments/{appointment_id}/telehealth/token",
            200,
            AppointmentVideoToken,
            path_params={"appointment_id": appointment_id},
        )

    def create_provider_appointment_telehealth_token(self, appointment_id: str) -> AppointmentVideoToken:
        return self._send(
            "POST",
            "/v1/provider/appointments/{appointment_id}/telehealth/token",
            200,
            AppointmentVideoToken,
            path_params={"appointment_id": appointment_id},
        )

    def list_provider_video_appointments(self) -> ScheduledVideoAppointments:
        """Find the current Provider's upcoming video visits in Core's bounded schedule window.

        Render each row's offset-qualified start and end in the user's time zone. When the Provider
        selects a row, pass its appointment_id to create_provider_appointment_telehealth_token
        to authorize joining. An empty list means no eligible rows were found in the window.
        A denied or unavailable scheduling authority raises HealthCloudApiError.
        """
        return self._send("GET", "/v1/provider/appointments/telehealth", 200, ScheduledVideoAppointments)

    def _token(self) -> str:
        try:
            supplied = self._access_token_provider()
            if isinstance(supplied, str) and _BEARER.fullmatch(supplied.strip()):
                return supplied.strip()
        except Exception:
            # Supply failures can contain the caller's credentials.
            pass
        raise HealthCloudApiError("token_unavailable")

    def _send[T](
        self,
        method: str,
        path: str,
        status: int | tuple[int, ...],
        model: type[T] | None,
        body: BaseModel | None = None,
        *,
        headers: Mapping[str, str] | None = None,
        path_params: Mapping[str, str] | None = None,
        query: Mapping[str, str | int | bool | None] | None = None,
    ) -> T:
        path = _core_path(path, path_params, query)
        success = (status,) if isinstance(status, int) else status
        headers = {**(headers or {}), "Accept": "application/json", "Authorization": f"Bearer {self._token()}"}
        payload = None
        if body is not None:
            try:
                if method == "PATCH":
                    payload = body.model_dump_json(by_alias=True, exclude_unset=True).encode()
                else:
                    payload = body.model_dump_json(by_alias=True, exclude_none=True).encode()
            except Exception:
                pass
            if payload is None:
                raise HealthCloudApiError("invalid_request")
            headers["Content-Type"] = "application/json"

        connection_type = HTTPSConnection if self._origin.scheme == "https" else HTTPConnection
        response_status = None
        response_body = None
        try:
            # Direct HTTP avoids implicit redirects, cookies and URL logging.
            connection = connection_type(self._origin.hostname, self._origin.port, timeout=30.0)
            try:
                connection.request(method, path, body=payload, headers=headers)
                with connection.getresponse() as response:
                    response_status = response.status
                    if response_status in success:
                        response_body = response.read()
            finally:
                connection.close()
        except Exception:
            # Transport exceptions can retain the request and bearer.
            pass
        if response_status is None:
            raise HealthCloudApiError("transport_error")
        if response_status not in success:
            raise HealthCloudApiError("http_error", response_status)
        if model is None:
            return None
        try:
            if response_body is not None:
                return TypeAdapter(model).validate_python(json.loads(response_body))
        except Exception:
            # JSON and model errors can contain upstream response data.
            pass
        raise HealthCloudApiError("invalid_response", response_status)
