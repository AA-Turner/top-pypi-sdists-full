from __future__ import annotations

from typing import Literal

from ...models.base import JsonValue
from ..base import ConnectorClient
from .generated_requests import (
    ZusBuildAthenaIdentifierSystemRequest,
    ZusCreatePatientRequest,
    ZusPatientExistsRequest,
    ZusSearchPatientByAthenaIdRequest,
    ZusSearchPatientRequest,
    ZusUploadCcdRequest,
)
from .models import (
    ZusBuildAthenaIdentifierSystemResponse,
    ZusCreatePatientResponse,
    ZusGetAccessAndRefreshTokensResponse,
    ZusGetGeneralAccessAndRefreshTokensResponse,
    ZusPatientExistsResponse,
    ZusSearchPatientByAthenaIdResponse,
    ZusSearchPatientResponse,
    ZusUploadCcdResponse,
)

#: Slug used in every gateway path for this connector.
_SLUG = "zus"


class ZusClient(ConnectorClient):
    """SDK client for the Zus connector."""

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
        self._require_credentials("zus", client_id=client_id, client_secret=client_secret)
        self._validate_mode(mode)
        self._creds: dict[str, JsonValue] = {"client_id": client_id, "client_secret": client_secret, "mode": mode}

    def build_athena_identifier_system(
        self, request: ZusBuildAthenaIdentifierSystemRequest
    ) -> ZusBuildAthenaIdentifierSystemResponse:
        practice_id = request.practice_id
        body = self._merge(self._creds, {"practice_id": practice_id})
        raw = self._post_raw(self._make_path(_SLUG, "build-athena-identifier-system"), body)
        return ZusBuildAthenaIdentifierSystemResponse.from_dict(raw)

    def get_general_access_and_refresh_tokens(self) -> ZusGetGeneralAccessAndRefreshTokensResponse:
        body = dict(self._creds)
        raw = self._post_raw(self._make_path(_SLUG, "get-general-access-and-refresh-tokens"), body)
        return ZusGetGeneralAccessAndRefreshTokensResponse.from_dict(raw)

    def get_access_and_refresh_tokens(self) -> ZusGetAccessAndRefreshTokensResponse:
        body = dict(self._creds)
        raw = self._post_raw(self._make_path(_SLUG, "get-access-and-refresh-tokens"), body)
        return ZusGetAccessAndRefreshTokensResponse.from_dict(raw)

    def patient_exists(self, request: ZusPatientExistsRequest) -> ZusPatientExistsResponse:
        patient_id = request.patient_id
        body = self._merge(self._creds, {"patient_id": patient_id})
        raw = self._post_raw(self._make_path(_SLUG, "patient-exists"), body)
        return ZusPatientExistsResponse.from_dict(raw)

    def search_patient_by_athena_id(
        self, request: ZusSearchPatientByAthenaIdRequest
    ) -> ZusSearchPatientByAthenaIdResponse:
        athena_patient_id = request.athena_patient_id
        athena_practice_id = request.athena_practice_id
        body = self._merge(
            self._creds, {"athena_patient_id": athena_patient_id, "athena_practice_id": athena_practice_id}
        )
        raw = self._post_raw(self._make_path(_SLUG, "search-patient-by-athena-id"), body)
        return ZusSearchPatientByAthenaIdResponse.from_dict(raw)

    def search_patient(self, request: ZusSearchPatientRequest) -> ZusSearchPatientResponse:
        first_name = request.first_name
        last_name = request.last_name
        birth_date = request.birth_date
        gender = request.gender
        body = self._merge(
            self._creds, {"first_name": first_name, "last_name": last_name, "birth_date": birth_date, "gender": gender}
        )
        raw = self._post_raw(self._make_path(_SLUG, "search-patient"), body)
        return ZusSearchPatientResponse.from_dict(raw)

    def create_patient(self, request: ZusCreatePatientRequest) -> ZusCreatePatientResponse:
        patient = request.patient
        athena_patient_id = request.athena_patient_id
        athena_practice_id = request.athena_practice_id
        body = self._merge(
            self._creds,
            {"patient": patient, "athena_patient_id": athena_patient_id, "athena_practice_id": athena_practice_id},
        )
        raw = self._post_raw(self._make_path(_SLUG, "create-patient"), body)
        return ZusCreatePatientResponse.from_dict(raw)

    def upload_ccd(self, request: ZusUploadCcdRequest) -> ZusUploadCcdResponse:
        ccda = request.ccda
        patient_id = request.patient_id
        body = self._merge(self._creds, {"ccda": ccda, "patient_id": patient_id})
        raw = self._post_raw(self._make_path(_SLUG, "upload-ccd"), body)
        return ZusUploadCcdResponse.from_dict(raw)
