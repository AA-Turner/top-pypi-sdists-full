from __future__ import annotations

from ...models.base import JsonValue
from ..base import ConnectorClient
from .generated_requests import (
    ConnectureCheckEligibilityRequest,
    ConnectureCreateSessionRequest,
    ConnectureEnrollRequest,
    ConnectureGetSessionRequest,
    ConnectureLookupPlansRequest,
    ConnecturePlanCountRequest,
    ConnectureSessionPlanByIdRequest,
    ConnectureSessionPlansRequest,
    ConnectureUpdateSessionRequest,
)
from .models import (
    ConnectureCheckEligibilityResponse,
    ConnectureCreateSessionResponse,
    ConnectureEnrollResponse,
    ConnectureGetAccessTokenResponse,
    ConnectureGetSessionResponse,
    ConnectureLookupPlansResponse,
    ConnecturePlanCountResponse,
    ConnectureSessionPlanByIdResponse,
    ConnectureSessionPlansResponse,
    ConnectureUpdateSessionResponse,
)

#: Slug used in every gateway path for this connector.
_SLUG = "connecture"


class ConnectureClient(ConnectorClient):
    """SDK client for the Connecture connector."""

    def __init__(
        self,
        gateway_url: str,
        *,
        basic_token: str,
        client_key: str,
        client_secret: str,
        access_token: str | None = None,
        timeout: float = 30.0,
    ) -> None:
        super().__init__(gateway_url, access_token=access_token, timeout=timeout)
        self._require_credentials(
            "connecture", basic_token=basic_token, client_key=client_key, client_secret=client_secret
        )
        self._creds: dict[str, JsonValue] = {
            "basic_token": basic_token,
            "client_key": client_key,
            "client_secret": client_secret,
        }

    def get_access_token(self) -> ConnectureGetAccessTokenResponse:
        body = dict(self._creds)
        raw = self._post_raw(self._make_path(_SLUG, "get-access-token"), body)
        return ConnectureGetAccessTokenResponse.from_dict(raw)

    def create_session(self, request: ConnectureCreateSessionRequest) -> ConnectureCreateSessionResponse:
        sessions = request.sessions
        session = request.session
        token = request.token
        body = self._merge(self._creds, {"sessions": sessions, "session": session, "token": token})
        raw = self._post_raw(self._make_path(_SLUG, "create-session"), body)
        return ConnectureCreateSessionResponse.from_dict(raw)

    def get_session(self, request: ConnectureGetSessionRequest) -> ConnectureGetSessionResponse:
        session_id = request.session_id
        body = self._merge(self._creds, {"session_id": session_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-session"), body)
        return ConnectureGetSessionResponse.from_dict(raw)

    def update_session(self, request: ConnectureUpdateSessionRequest) -> ConnectureUpdateSessionResponse:
        session_id = request.session_id
        session = request.session
        body = self._merge(self._creds, {"session_id": session_id, "session": session})
        raw = self._post_raw(self._make_path(_SLUG, "update-session"), body)
        return ConnectureUpdateSessionResponse.from_dict(raw)

    def check_eligibility(self, request: ConnectureCheckEligibilityRequest) -> ConnectureCheckEligibilityResponse:
        session_id = request.session_id
        effective_date = request.effective_date
        body = self._merge(self._creds, {"session_id": session_id, "effective_date": effective_date})
        raw = self._post_raw(self._make_path(_SLUG, "check-eligibility"), body)
        return ConnectureCheckEligibilityResponse.from_dict(raw)

    def plan_count(self, request: ConnecturePlanCountRequest) -> ConnecturePlanCountResponse:
        session_id = request.session_id
        zip_code = request.zip_code
        fips = request.fips
        year = request.year
        effective_date = request.effective_date
        body = self._merge(
            self._creds,
            {
                "session_id": session_id,
                "zip_code": zip_code,
                "fips": fips,
                "year": year,
                "effective_date": effective_date,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "plan-count"), body)
        return ConnecturePlanCountResponse.from_dict(raw)

    def session_plans(self, request: ConnectureSessionPlansRequest) -> ConnectureSessionPlansResponse:
        session_id = request.session_id
        zip_code = request.zip_code
        fips = request.fips
        year = request.year
        body = self._merge(self._creds, {"session_id": session_id, "zip_code": zip_code, "fips": fips, "year": year})
        raw = self._post_raw(self._make_path(_SLUG, "session-plans"), body)
        return ConnectureSessionPlansResponse.from_dict(raw)

    def session_plan_by_id(self, request: ConnectureSessionPlanByIdRequest) -> ConnectureSessionPlanByIdResponse:
        session_id = request.session_id
        plan_id = request.plan_id
        zip_code = request.zip_code
        fips = request.fips
        token = request.token
        body = self._merge(
            self._creds,
            {"session_id": session_id, "plan_id": plan_id, "zip_code": zip_code, "fips": fips, "token": token},
        )
        raw = self._post_raw(self._make_path(_SLUG, "session-plan-by-id"), body)
        return ConnectureSessionPlanByIdResponse.from_dict(raw)

    def enroll(self, request: ConnectureEnrollRequest) -> ConnectureEnrollResponse:
        session_id = request.session_id
        plan_id = request.plan_id
        enrollment = request.enrollment
        is_hra = request.is_hra
        confirmation_number = request.confirmation_number
        body = self._merge(
            self._creds,
            {
                "session_id": session_id,
                "plan_id": plan_id,
                "enrollment": enrollment,
                "is_hra": is_hra,
                "confirmation_number": confirmation_number,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "enroll"), body)
        return ConnectureEnrollResponse.from_dict(raw)

    def lookup_plans(self, request: ConnectureLookupPlansRequest) -> ConnectureLookupPlansResponse:
        zip_code = request.zip_code
        fips = request.fips
        body = self._merge(self._creds, {"zip_code": zip_code, "fips": fips})
        raw = self._post_raw(self._make_path(_SLUG, "lookup-plans"), body)
        return ConnectureLookupPlansResponse.from_dict(raw)
