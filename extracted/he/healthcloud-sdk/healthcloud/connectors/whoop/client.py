from __future__ import annotations

from typing import Literal

from ...models.base import JsonValue
from ..base import ConnectorClient
from .generated_requests import (
    WhoopAddTestDataRequest,
    WhoopBuildAuthorizationUrlRequest,
    WhoopExchangeAuthorizationCodeRequest,
    WhoopGetActivityMappingRequest,
    WhoopGetAllCyclesRequest,
    WhoopGetAllRecoveriesRequest,
    WhoopGetAllSleepsRequest,
    WhoopGetAllWorkoutsRequest,
    WhoopGetCycleRequest,
    WhoopGetCyclesRequest,
    WhoopGetLabRequisitionRequest,
    WhoopGetPartnerTokenRequest,
    WhoopGetRecoveriesRequest,
    WhoopGetRecoveryForCycleRequest,
    WhoopGetServiceRequestRequest,
    WhoopGetSleepForCycleRequest,
    WhoopGetSleepRequest,
    WhoopGetSleepsRequest,
    WhoopGetUserBodyMeasurementRequest,
    WhoopGetUserProfileRequest,
    WhoopGetWorkoutRequest,
    WhoopGetWorkoutsRequest,
    WhoopRefreshAccessTokenRequest,
    WhoopRevokeUserOauthAccessRequest,
    WhoopSubmitVitalsFromDeviceRequest,
    WhoopUpdateServiceRequestStatusRequest,
    WhoopUploadDiagnosticReportResultsRequest,
)
from .models import (
    WhoopAddTestDataResponse,
    WhoopBuildAuthorizationUrlResponse,
    WhoopExchangeAuthorizationCodeResponse,
    WhoopGetActivityMappingResponse,
    WhoopGetAllCyclesResponse,
    WhoopGetAllRecoveriesResponse,
    WhoopGetAllSleepsResponse,
    WhoopGetAllWorkoutsResponse,
    WhoopGetCycleResponse,
    WhoopGetCyclesResponse,
    WhoopGetLabRequisitionResponse,
    WhoopGetPartnerTokenResponse,
    WhoopGetRecoveriesResponse,
    WhoopGetRecoveryForCycleResponse,
    WhoopGetServiceRequestResponse,
    WhoopGetSleepForCycleResponse,
    WhoopGetSleepResponse,
    WhoopGetSleepsResponse,
    WhoopGetUserBodyMeasurementResponse,
    WhoopGetUserProfileResponse,
    WhoopGetWorkoutResponse,
    WhoopGetWorkoutsResponse,
    WhoopRefreshAccessTokenResponse,
    WhoopRevokeUserOauthAccessResponse,
    WhoopSubmitVitalsFromDeviceResponse,
    WhoopUpdateServiceRequestStatusResponse,
    WhoopUploadDiagnosticReportResultsResponse,
)

#: Slug used in every gateway path for this connector.
_SLUG = "whoop"


class WhoopClient(ConnectorClient):
    """SDK client for the Whoop connector."""

    def __init__(
        self,
        gateway_url: str,
        *,
        client_id: str,
        client_secret: str,
        mode: Literal["sandbox", "live"] = "sandbox",
        access_token: str | None = None,
        timeout: float = 30.0,
    ) -> None:
        super().__init__(gateway_url, access_token=access_token, timeout=timeout)
        self._require_credentials("whoop", client_id=client_id, client_secret=client_secret)
        self._validate_mode(mode)
        self._creds: dict[str, JsonValue] = {"client_id": client_id, "client_secret": client_secret, "mode": mode}

    def build_authorization_url(self, request: WhoopBuildAuthorizationUrlRequest) -> WhoopBuildAuthorizationUrlResponse:
        redirect_uri = request.redirect_uri
        scopes = request.scopes
        state = request.state
        body = self._merge(self._creds, {"redirect_uri": redirect_uri, "scopes": scopes, "state": state})
        raw = self._post_raw(self._make_path(_SLUG, "build-authorization-url"), body)
        return WhoopBuildAuthorizationUrlResponse.from_dict(raw)

    def exchange_authorization_code(
        self, request: WhoopExchangeAuthorizationCodeRequest
    ) -> WhoopExchangeAuthorizationCodeResponse:
        code = request.code
        redirect_uri = request.redirect_uri
        body = self._merge(self._creds, {"code": code, "redirect_uri": redirect_uri})
        raw = self._post_raw(self._make_path(_SLUG, "exchange-authorization-code"), body)
        return WhoopExchangeAuthorizationCodeResponse.from_dict(raw)

    def refresh_access_token(self, request: WhoopRefreshAccessTokenRequest) -> WhoopRefreshAccessTokenResponse:
        refresh_token = request.refresh_token
        body = self._merge(self._creds, {"refresh_token": refresh_token})
        raw = self._post_raw(self._make_path(_SLUG, "refresh-access-token"), body)
        return WhoopRefreshAccessTokenResponse.from_dict(raw)

    def get_partner_token(self, request: WhoopGetPartnerTokenRequest) -> WhoopGetPartnerTokenResponse:
        scope = request.scope
        body = self._merge(self._creds, {"scope": scope})
        raw = self._post_raw(self._make_path(_SLUG, "get-partner-token"), body)
        return WhoopGetPartnerTokenResponse.from_dict(raw)

    def revoke_user_oauth_access(
        self, request: WhoopRevokeUserOauthAccessRequest
    ) -> WhoopRevokeUserOauthAccessResponse:
        user_access_token = request.user_access_token
        body = self._merge(self._creds, {"user_access_token": user_access_token})
        raw = self._post_raw(self._make_path(_SLUG, "revoke-user-oauth-access"), body)
        return WhoopRevokeUserOauthAccessResponse.from_dict(raw)

    def get_user_profile(self, request: WhoopGetUserProfileRequest) -> WhoopGetUserProfileResponse:
        user_access_token = request.user_access_token
        body = self._merge(self._creds, {"user_access_token": user_access_token})
        raw = self._post_raw(self._make_path(_SLUG, "get-user-profile"), body)
        return WhoopGetUserProfileResponse.from_dict(raw)

    def get_user_body_measurement(
        self, request: WhoopGetUserBodyMeasurementRequest
    ) -> WhoopGetUserBodyMeasurementResponse:
        user_access_token = request.user_access_token
        body = self._merge(self._creds, {"user_access_token": user_access_token})
        raw = self._post_raw(self._make_path(_SLUG, "get-user-body-measurement"), body)
        return WhoopGetUserBodyMeasurementResponse.from_dict(raw)

    def get_cycle(self, request: WhoopGetCycleRequest) -> WhoopGetCycleResponse:
        cycle_id = request.cycle_id
        user_access_token = request.user_access_token
        body = self._merge(self._creds, {"cycle_id": cycle_id, "user_access_token": user_access_token})
        raw = self._post_raw(self._make_path(_SLUG, "get-cycle"), body)
        return WhoopGetCycleResponse.from_dict(raw)

    def get_cycles(self, request: WhoopGetCyclesRequest) -> WhoopGetCyclesResponse:
        user_access_token = request.user_access_token
        limit = request.limit
        start = request.start
        end = request.end
        next_token = request.next_token
        body = self._merge(
            self._creds,
            {
                "user_access_token": user_access_token,
                "limit": limit,
                "start": start,
                "end": end,
                "next_token": next_token,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-cycles"), body)
        return WhoopGetCyclesResponse.from_dict(raw)

    def get_all_cycles(self, request: WhoopGetAllCyclesRequest) -> WhoopGetAllCyclesResponse:
        user_access_token = request.user_access_token
        start = request.start
        end = request.end
        body = self._merge(self._creds, {"user_access_token": user_access_token, "start": start, "end": end})
        raw = self._post_raw(self._make_path(_SLUG, "get-all-cycles"), body)
        return WhoopGetAllCyclesResponse.from_dict(raw)

    def get_sleep(self, request: WhoopGetSleepRequest) -> WhoopGetSleepResponse:
        sleep_id = request.sleep_id
        user_access_token = request.user_access_token
        body = self._merge(self._creds, {"sleep_id": sleep_id, "user_access_token": user_access_token})
        raw = self._post_raw(self._make_path(_SLUG, "get-sleep"), body)
        return WhoopGetSleepResponse.from_dict(raw)

    def get_sleep_for_cycle(self, request: WhoopGetSleepForCycleRequest) -> WhoopGetSleepForCycleResponse:
        cycle_id = request.cycle_id
        user_access_token = request.user_access_token
        body = self._merge(self._creds, {"cycle_id": cycle_id, "user_access_token": user_access_token})
        raw = self._post_raw(self._make_path(_SLUG, "get-sleep-for-cycle"), body)
        return WhoopGetSleepForCycleResponse.from_dict(raw)

    def get_sleeps(self, request: WhoopGetSleepsRequest) -> WhoopGetSleepsResponse:
        user_access_token = request.user_access_token
        limit = request.limit
        start = request.start
        end = request.end
        next_token = request.next_token
        body = self._merge(
            self._creds,
            {
                "user_access_token": user_access_token,
                "limit": limit,
                "start": start,
                "end": end,
                "next_token": next_token,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-sleeps"), body)
        return WhoopGetSleepsResponse.from_dict(raw)

    def get_all_sleeps(self, request: WhoopGetAllSleepsRequest) -> WhoopGetAllSleepsResponse:
        user_access_token = request.user_access_token
        start = request.start
        end = request.end
        body = self._merge(self._creds, {"user_access_token": user_access_token, "start": start, "end": end})
        raw = self._post_raw(self._make_path(_SLUG, "get-all-sleeps"), body)
        return WhoopGetAllSleepsResponse.from_dict(raw)

    def get_recovery_for_cycle(self, request: WhoopGetRecoveryForCycleRequest) -> WhoopGetRecoveryForCycleResponse:
        cycle_id = request.cycle_id
        user_access_token = request.user_access_token
        body = self._merge(self._creds, {"cycle_id": cycle_id, "user_access_token": user_access_token})
        raw = self._post_raw(self._make_path(_SLUG, "get-recovery-for-cycle"), body)
        return WhoopGetRecoveryForCycleResponse.from_dict(raw)

    def get_recoveries(self, request: WhoopGetRecoveriesRequest) -> WhoopGetRecoveriesResponse:
        user_access_token = request.user_access_token
        limit = request.limit
        start = request.start
        end = request.end
        next_token = request.next_token
        body = self._merge(
            self._creds,
            {
                "user_access_token": user_access_token,
                "limit": limit,
                "start": start,
                "end": end,
                "next_token": next_token,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-recoveries"), body)
        return WhoopGetRecoveriesResponse.from_dict(raw)

    def get_all_recoveries(self, request: WhoopGetAllRecoveriesRequest) -> WhoopGetAllRecoveriesResponse:
        user_access_token = request.user_access_token
        start = request.start
        end = request.end
        body = self._merge(self._creds, {"user_access_token": user_access_token, "start": start, "end": end})
        raw = self._post_raw(self._make_path(_SLUG, "get-all-recoveries"), body)
        return WhoopGetAllRecoveriesResponse.from_dict(raw)

    def get_workout(self, request: WhoopGetWorkoutRequest) -> WhoopGetWorkoutResponse:
        workout_id = request.workout_id
        user_access_token = request.user_access_token
        body = self._merge(self._creds, {"workout_id": workout_id, "user_access_token": user_access_token})
        raw = self._post_raw(self._make_path(_SLUG, "get-workout"), body)
        return WhoopGetWorkoutResponse.from_dict(raw)

    def get_workouts(self, request: WhoopGetWorkoutsRequest) -> WhoopGetWorkoutsResponse:
        user_access_token = request.user_access_token
        limit = request.limit
        start = request.start
        end = request.end
        next_token = request.next_token
        body = self._merge(
            self._creds,
            {
                "user_access_token": user_access_token,
                "limit": limit,
                "start": start,
                "end": end,
                "next_token": next_token,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-workouts"), body)
        return WhoopGetWorkoutsResponse.from_dict(raw)

    def get_all_workouts(self, request: WhoopGetAllWorkoutsRequest) -> WhoopGetAllWorkoutsResponse:
        user_access_token = request.user_access_token
        start = request.start
        end = request.end
        body = self._merge(self._creds, {"user_access_token": user_access_token, "start": start, "end": end})
        raw = self._post_raw(self._make_path(_SLUG, "get-all-workouts"), body)
        return WhoopGetAllWorkoutsResponse.from_dict(raw)

    def get_activity_mapping(self, request: WhoopGetActivityMappingRequest) -> WhoopGetActivityMappingResponse:
        activity_v1_id = request.activity_v1_id
        partner_access_token = request.partner_access_token
        body = self._merge(
            self._creds, {"activity_v1_id": activity_v1_id, "partner_access_token": partner_access_token}
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-activity-mapping"), body)
        return WhoopGetActivityMappingResponse.from_dict(raw)

    def get_lab_requisition(self, request: WhoopGetLabRequisitionRequest) -> WhoopGetLabRequisitionResponse:
        requisition_id = request.requisition_id
        partner_access_token = request.partner_access_token
        body = self._merge(
            self._creds, {"requisition_id": requisition_id, "partner_access_token": partner_access_token}
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-lab-requisition"), body)
        return WhoopGetLabRequisitionResponse.from_dict(raw)

    def get_service_request(self, request: WhoopGetServiceRequestRequest) -> WhoopGetServiceRequestResponse:
        service_request_id = request.service_request_id
        partner_access_token = request.partner_access_token
        body = self._merge(
            self._creds, {"service_request_id": service_request_id, "partner_access_token": partner_access_token}
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-service-request"), body)
        return WhoopGetServiceRequestResponse.from_dict(raw)

    def update_service_request_status(
        self, request: WhoopUpdateServiceRequestStatusRequest
    ) -> WhoopUpdateServiceRequestStatusResponse:
        service_request_id = request.service_request_id
        task_business_status = request.task_business_status
        partner_access_token = request.partner_access_token
        reason = request.reason
        body = self._merge(
            self._creds,
            {
                "service_request_id": service_request_id,
                "task_business_status": task_business_status,
                "partner_access_token": partner_access_token,
                "reason": reason,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "update-service-request-status"), body)
        return WhoopUpdateServiceRequestStatusResponse.from_dict(raw)

    def upload_diagnostic_report_results(
        self, request: WhoopUploadDiagnosticReportResultsRequest
    ) -> WhoopUploadDiagnosticReportResultsResponse:
        service_request_id = request.service_request_id
        status = request.status
        observations = request.observations
        partner_access_token = request.partner_access_token
        body = self._merge(
            self._creds,
            {
                "service_request_id": service_request_id,
                "status": status,
                "observations": observations,
                "partner_access_token": partner_access_token,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "upload-diagnostic-report-results"), body)
        return WhoopUploadDiagnosticReportResultsResponse.from_dict(raw)

    def add_test_data(self, request: WhoopAddTestDataRequest) -> WhoopAddTestDataResponse:
        partner_access_token = request.partner_access_token
        body = self._merge(self._creds, {"partner_access_token": partner_access_token})
        raw = self._post_raw(self._make_path(_SLUG, "add-test-data"), body)
        return WhoopAddTestDataResponse.from_dict(raw)

    def submit_vitals_from_device(
        self, request: WhoopSubmitVitalsFromDeviceRequest
    ) -> WhoopSubmitVitalsFromDeviceResponse:
        code = request.code
        redirect_uri = request.redirect_uri
        user_email = request.user_email
        tenant_id = request.tenant_id
        body = self._merge(
            self._creds, {"code": code, "redirect_uri": redirect_uri, "user_email": user_email, "tenant_id": tenant_id}
        )
        raw = self._post_raw(self._make_path(_SLUG, "submit-vitals-from-device"), body)
        return WhoopSubmitVitalsFromDeviceResponse.from_dict(raw)
