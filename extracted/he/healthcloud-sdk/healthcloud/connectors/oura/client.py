from __future__ import annotations

from typing import Literal

from ...models.base import JsonValue
from ..base import ConnectorClient
from .generated_requests import (
    OuraBuildAuthorizationUrlRequest,
    OuraExchangeAuthorizationCodeRequest,
    OuraGetAllSleepsRequest,
    OuraGetDailyActivitiesRequest,
    OuraGetDailyActivityRequest,
    OuraGetDailyCardiovascularAgeRequest,
    OuraGetDailyReadinessByIdRequest,
    OuraGetDailyReadinessRequest,
    OuraGetDailyResilienceRequest,
    OuraGetDailySleepRequest,
    OuraGetDailySleepsRequest,
    OuraGetDailySpo2Request,
    OuraGetDailyStressRequest,
    OuraGetEnhancedTagsRequest,
    OuraGetHeartRatesRequest,
    OuraGetPersonalInfoRequest,
    OuraGetRestModePeriodsRequest,
    OuraGetRingConfigurationsRequest,
    OuraGetSessionsRequest,
    OuraGetSleepRequest,
    OuraGetSleepsRequest,
    OuraGetSleepTimesRequest,
    OuraGetTagsRequest,
    OuraGetVo2MaxRequest,
    OuraGetWorkoutRequest,
    OuraGetWorkoutsRequest,
    OuraRefreshAccessTokenRequest,
)
from .models import (
    OuraBuildAuthorizationUrlResponse,
    OuraExchangeAuthorizationCodeResponse,
    OuraGetAllSleepsResponse,
    OuraGetDailyActivitiesResponse,
    OuraGetDailyActivityResponse,
    OuraGetDailyCardiovascularAgeResponse,
    OuraGetDailyReadinessByIdResponse,
    OuraGetDailyReadinessResponse,
    OuraGetDailyResilienceResponse,
    OuraGetDailySleepResponse,
    OuraGetDailySleepsResponse,
    OuraGetDailySpo2Response,
    OuraGetDailyStressResponse,
    OuraGetEnhancedTagsResponse,
    OuraGetHeartRatesResponse,
    OuraGetPersonalInfoResponse,
    OuraGetRestModePeriodsResponse,
    OuraGetRingConfigurationsResponse,
    OuraGetSessionsResponse,
    OuraGetSleepResponse,
    OuraGetSleepsResponse,
    OuraGetSleepTimesResponse,
    OuraGetTagsResponse,
    OuraGetVo2MaxResponse,
    OuraGetWorkoutResponse,
    OuraGetWorkoutsResponse,
    OuraRefreshAccessTokenResponse,
)

#: Slug used in every gateway path for this connector.
_SLUG = "oura"


class OuraClient(ConnectorClient):
    """SDK client for the Oura connector."""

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
        self._require_credentials("oura", client_id=client_id, client_secret=client_secret)
        self._validate_mode(mode)
        self._creds: dict[str, JsonValue] = {"client_id": client_id, "client_secret": client_secret, "mode": mode}

    def build_authorization_url(self, request: OuraBuildAuthorizationUrlRequest) -> OuraBuildAuthorizationUrlResponse:
        redirect_uri = request.redirect_uri
        scopes = request.scopes
        state = request.state
        body = self._merge(self._creds, {"redirect_uri": redirect_uri, "scopes": scopes, "state": state})
        raw = self._post_raw(self._make_path(_SLUG, "build-authorization-url"), body)
        return OuraBuildAuthorizationUrlResponse.from_dict(raw)

    def exchange_authorization_code(
        self, request: OuraExchangeAuthorizationCodeRequest
    ) -> OuraExchangeAuthorizationCodeResponse:
        code = request.code
        redirect_uri = request.redirect_uri
        body = self._merge(self._creds, {"code": code, "redirect_uri": redirect_uri})
        raw = self._post_raw(self._make_path(_SLUG, "exchange-authorization-code"), body)
        return OuraExchangeAuthorizationCodeResponse.from_dict(raw)

    def refresh_access_token(self, request: OuraRefreshAccessTokenRequest) -> OuraRefreshAccessTokenResponse:
        refresh_token = request.refresh_token
        body = self._merge(self._creds, {"refresh_token": refresh_token})
        raw = self._post_raw(self._make_path(_SLUG, "refresh-access-token"), body)
        return OuraRefreshAccessTokenResponse.from_dict(raw)

    def get_personal_info(self, request: OuraGetPersonalInfoRequest) -> OuraGetPersonalInfoResponse:
        access_token = request.access_token
        body = self._merge(self._creds, {"access_token": access_token})
        raw = self._post_raw(self._make_path(_SLUG, "get-personal-info"), body)
        return OuraGetPersonalInfoResponse.from_dict(raw)

    def get_daily_activities(self, request: OuraGetDailyActivitiesRequest) -> OuraGetDailyActivitiesResponse:
        access_token = request.access_token
        start_date = request.start_date
        end_date = request.end_date
        next_token = request.next_token
        body = self._merge(
            self._creds,
            {"access_token": access_token, "start_date": start_date, "end_date": end_date, "next_token": next_token},
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-daily-activities"), body)
        return OuraGetDailyActivitiesResponse.from_dict(raw)

    def get_daily_activity(self, request: OuraGetDailyActivityRequest) -> OuraGetDailyActivityResponse:
        document_id = request.document_id
        access_token = request.access_token
        body = self._merge(self._creds, {"document_id": document_id, "access_token": access_token})
        raw = self._post_raw(self._make_path(_SLUG, "get-daily-activity"), body)
        return OuraGetDailyActivityResponse.from_dict(raw)

    def get_daily_sleeps(self, request: OuraGetDailySleepsRequest) -> OuraGetDailySleepsResponse:
        access_token = request.access_token
        start_date = request.start_date
        end_date = request.end_date
        next_token = request.next_token
        body = self._merge(
            self._creds,
            {"access_token": access_token, "start_date": start_date, "end_date": end_date, "next_token": next_token},
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-daily-sleeps"), body)
        return OuraGetDailySleepsResponse.from_dict(raw)

    def get_daily_sleep(self, request: OuraGetDailySleepRequest) -> OuraGetDailySleepResponse:
        document_id = request.document_id
        access_token = request.access_token
        body = self._merge(self._creds, {"document_id": document_id, "access_token": access_token})
        raw = self._post_raw(self._make_path(_SLUG, "get-daily-sleep"), body)
        return OuraGetDailySleepResponse.from_dict(raw)

    def get_sleeps(self, request: OuraGetSleepsRequest) -> OuraGetSleepsResponse:
        access_token = request.access_token
        start_date = request.start_date
        end_date = request.end_date
        next_token = request.next_token
        body = self._merge(
            self._creds,
            {"access_token": access_token, "start_date": start_date, "end_date": end_date, "next_token": next_token},
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-sleeps"), body)
        return OuraGetSleepsResponse.from_dict(raw)

    def get_sleep(self, request: OuraGetSleepRequest) -> OuraGetSleepResponse:
        document_id = request.document_id
        access_token = request.access_token
        body = self._merge(self._creds, {"document_id": document_id, "access_token": access_token})
        raw = self._post_raw(self._make_path(_SLUG, "get-sleep"), body)
        return OuraGetSleepResponse.from_dict(raw)

    def get_all_sleeps(self, request: OuraGetAllSleepsRequest) -> OuraGetAllSleepsResponse:
        access_token = request.access_token
        start_date = request.start_date
        end_date = request.end_date
        body = self._merge(self._creds, {"access_token": access_token, "start_date": start_date, "end_date": end_date})
        raw = self._post_raw(self._make_path(_SLUG, "get-all-sleeps"), body)
        return OuraGetAllSleepsResponse.from_dict(raw)

    def get_daily_readiness(self, request: OuraGetDailyReadinessRequest) -> OuraGetDailyReadinessResponse:
        access_token = request.access_token
        start_date = request.start_date
        end_date = request.end_date
        next_token = request.next_token
        body = self._merge(
            self._creds,
            {"access_token": access_token, "start_date": start_date, "end_date": end_date, "next_token": next_token},
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-daily-readiness"), body)
        return OuraGetDailyReadinessResponse.from_dict(raw)

    def get_daily_readiness_by_id(self, request: OuraGetDailyReadinessByIdRequest) -> OuraGetDailyReadinessByIdResponse:
        document_id = request.document_id
        access_token = request.access_token
        body = self._merge(self._creds, {"document_id": document_id, "access_token": access_token})
        raw = self._post_raw(self._make_path(_SLUG, "get-daily-readiness-by-id"), body)
        return OuraGetDailyReadinessByIdResponse.from_dict(raw)

    def get_heart_rates(self, request: OuraGetHeartRatesRequest) -> OuraGetHeartRatesResponse:
        access_token = request.access_token
        start_datetime = request.start_datetime
        end_datetime = request.end_datetime
        next_token = request.next_token
        body = self._merge(
            self._creds,
            {
                "access_token": access_token,
                "start_datetime": start_datetime,
                "end_datetime": end_datetime,
                "next_token": next_token,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-heart-rates"), body)
        return OuraGetHeartRatesResponse.from_dict(raw)

    def get_workouts(self, request: OuraGetWorkoutsRequest) -> OuraGetWorkoutsResponse:
        access_token = request.access_token
        start_date = request.start_date
        end_date = request.end_date
        next_token = request.next_token
        body = self._merge(
            self._creds,
            {"access_token": access_token, "start_date": start_date, "end_date": end_date, "next_token": next_token},
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-workouts"), body)
        return OuraGetWorkoutsResponse.from_dict(raw)

    def get_workout(self, request: OuraGetWorkoutRequest) -> OuraGetWorkoutResponse:
        document_id = request.document_id
        access_token = request.access_token
        body = self._merge(self._creds, {"document_id": document_id, "access_token": access_token})
        raw = self._post_raw(self._make_path(_SLUG, "get-workout"), body)
        return OuraGetWorkoutResponse.from_dict(raw)

    def get_daily_spo2(self, request: OuraGetDailySpo2Request) -> OuraGetDailySpo2Response:
        access_token = request.access_token
        start_date = request.start_date
        end_date = request.end_date
        next_token = request.next_token
        body = self._merge(
            self._creds,
            {"access_token": access_token, "start_date": start_date, "end_date": end_date, "next_token": next_token},
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-daily-spo2"), body)
        return OuraGetDailySpo2Response.from_dict(raw)

    def get_daily_stress(self, request: OuraGetDailyStressRequest) -> OuraGetDailyStressResponse:
        access_token = request.access_token
        start_date = request.start_date
        end_date = request.end_date
        next_token = request.next_token
        body = self._merge(
            self._creds,
            {"access_token": access_token, "start_date": start_date, "end_date": end_date, "next_token": next_token},
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-daily-stress"), body)
        return OuraGetDailyStressResponse.from_dict(raw)

    def get_daily_resilience(self, request: OuraGetDailyResilienceRequest) -> OuraGetDailyResilienceResponse:
        access_token = request.access_token
        start_date = request.start_date
        end_date = request.end_date
        next_token = request.next_token
        body = self._merge(
            self._creds,
            {"access_token": access_token, "start_date": start_date, "end_date": end_date, "next_token": next_token},
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-daily-resilience"), body)
        return OuraGetDailyResilienceResponse.from_dict(raw)

    def get_daily_cardiovascular_age(
        self, request: OuraGetDailyCardiovascularAgeRequest
    ) -> OuraGetDailyCardiovascularAgeResponse:
        access_token = request.access_token
        start_date = request.start_date
        end_date = request.end_date
        next_token = request.next_token
        body = self._merge(
            self._creds,
            {"access_token": access_token, "start_date": start_date, "end_date": end_date, "next_token": next_token},
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-daily-cardiovascular-age"), body)
        return OuraGetDailyCardiovascularAgeResponse.from_dict(raw)

    def get_vo2_max(self, request: OuraGetVo2MaxRequest) -> OuraGetVo2MaxResponse:
        access_token = request.access_token
        start_date = request.start_date
        end_date = request.end_date
        next_token = request.next_token
        body = self._merge(
            self._creds,
            {"access_token": access_token, "start_date": start_date, "end_date": end_date, "next_token": next_token},
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-vo2-max"), body)
        return OuraGetVo2MaxResponse.from_dict(raw)

    def get_ring_configurations(self, request: OuraGetRingConfigurationsRequest) -> OuraGetRingConfigurationsResponse:
        access_token = request.access_token
        next_token = request.next_token
        body = self._merge(self._creds, {"access_token": access_token, "next_token": next_token})
        raw = self._post_raw(self._make_path(_SLUG, "get-ring-configurations"), body)
        return OuraGetRingConfigurationsResponse.from_dict(raw)

    def get_sessions(self, request: OuraGetSessionsRequest) -> OuraGetSessionsResponse:
        access_token = request.access_token
        start_date = request.start_date
        end_date = request.end_date
        next_token = request.next_token
        body = self._merge(
            self._creds,
            {"access_token": access_token, "start_date": start_date, "end_date": end_date, "next_token": next_token},
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-sessions"), body)
        return OuraGetSessionsResponse.from_dict(raw)

    def get_sleep_times(self, request: OuraGetSleepTimesRequest) -> OuraGetSleepTimesResponse:
        access_token = request.access_token
        start_date = request.start_date
        end_date = request.end_date
        next_token = request.next_token
        body = self._merge(
            self._creds,
            {"access_token": access_token, "start_date": start_date, "end_date": end_date, "next_token": next_token},
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-sleep-times"), body)
        return OuraGetSleepTimesResponse.from_dict(raw)

    def get_tags(self, request: OuraGetTagsRequest) -> OuraGetTagsResponse:
        access_token = request.access_token
        start_date = request.start_date
        end_date = request.end_date
        next_token = request.next_token
        body = self._merge(
            self._creds,
            {"access_token": access_token, "start_date": start_date, "end_date": end_date, "next_token": next_token},
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-tags"), body)
        return OuraGetTagsResponse.from_dict(raw)

    def get_enhanced_tags(self, request: OuraGetEnhancedTagsRequest) -> OuraGetEnhancedTagsResponse:
        access_token = request.access_token
        start_date = request.start_date
        end_date = request.end_date
        next_token = request.next_token
        body = self._merge(
            self._creds,
            {"access_token": access_token, "start_date": start_date, "end_date": end_date, "next_token": next_token},
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-enhanced-tags"), body)
        return OuraGetEnhancedTagsResponse.from_dict(raw)

    def get_rest_mode_periods(self, request: OuraGetRestModePeriodsRequest) -> OuraGetRestModePeriodsResponse:
        access_token = request.access_token
        start_date = request.start_date
        end_date = request.end_date
        next_token = request.next_token
        body = self._merge(
            self._creds,
            {"access_token": access_token, "start_date": start_date, "end_date": end_date, "next_token": next_token},
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-rest-mode-periods"), body)
        return OuraGetRestModePeriodsResponse.from_dict(raw)
