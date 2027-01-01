from __future__ import annotations

from ...models.base import JsonValue
from ..base import ConnectorClient
from .generated_requests import (
    CarequalityDiscoverPatientRequest,
    CarequalityImportPatientDocumentsRequest,
    CarequalityQueryDocumentsRequest,
    CarequalityRetrieveDocumentsRequest,
)
from .models import (
    CareQualityDiscoverPatientResponse,
    CareQualityImportPatientDocumentsResponse,
    CareQualityQueryDocumentsResponse,
    CareQualityRetrieveDocumentsResponse,
)

#: Slug used in every gateway path for this connector.
_SLUG = "carequality"


class CareQualityClient(ConnectorClient):
    """SDK client for the Carequality connector."""

    def __init__(
        self,
        gateway_url: str,
        *,
        api_key: str,
        initiator_url: str,
        access_token: str | None = None,
        timeout: float = 30.0,
    ) -> None:
        super().__init__(gateway_url, access_token=access_token, timeout=timeout)
        self._require_credentials("carequality", api_key=api_key, initiator_url=initiator_url)
        self._creds: dict[str, JsonValue] = {"api_key": api_key, "initiator_url": initiator_url}

    def discover_patient(self, request: CarequalityDiscoverPatientRequest) -> CareQualityDiscoverPatientResponse:
        member_id = request.member_id
        first_name = request.first_name
        middle_name = request.middle_name
        last_name = request.last_name
        birth_date = request.birth_date
        sex = request.sex
        ssn = request.ssn
        street = request.street
        city = request.city
        state = request.state
        zip_code = request.zip_code
        home_phone = request.home_phone
        work_phone = request.work_phone
        body = self._merge(
            self._creds,
            {
                "member_id": member_id,
                "first_name": first_name,
                "middle_name": middle_name,
                "last_name": last_name,
                "birth_date": birth_date,
                "sex": sex,
                "ssn": ssn,
                "street": street,
                "city": city,
                "state": state,
                "zip_code": zip_code,
                "home_phone": home_phone,
                "work_phone": work_phone,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "discover-patient"), body)
        return CareQualityDiscoverPatientResponse.from_dict(raw)

    def query_documents(self, request: CarequalityQueryDocumentsRequest) -> CareQualityQueryDocumentsResponse:
        patient_id = request.patient_id
        home_community_id = request.home_community_id
        assigning_authority = request.assigning_authority
        body = self._merge(
            self._creds,
            {
                "patient_id": patient_id,
                "home_community_id": home_community_id,
                "assigning_authority": assigning_authority,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "query-documents"), body)
        return CareQualityQueryDocumentsResponse.from_dict(raw)

    def retrieve_documents(self, request: CarequalityRetrieveDocumentsRequest) -> CareQualityRetrieveDocumentsResponse:
        documents = request.documents
        body = self._merge(self._creds, {"documents": documents})
        raw = self._post_raw(self._make_path(_SLUG, "retrieve-documents"), body)
        return CareQualityRetrieveDocumentsResponse.from_dict(raw)

    def import_patient_documents(
        self, request: CarequalityImportPatientDocumentsRequest
    ) -> CareQualityImportPatientDocumentsResponse:
        member_id = request.member_id
        first_name = request.first_name
        middle_name = request.middle_name
        last_name = request.last_name
        birth_date = request.birth_date
        sex = request.sex
        ssn = request.ssn
        street = request.street
        city = request.city
        state = request.state
        zip_code = request.zip_code
        home_phone = request.home_phone
        work_phone = request.work_phone
        body = self._merge(
            self._creds,
            {
                "member_id": member_id,
                "first_name": first_name,
                "middle_name": middle_name,
                "last_name": last_name,
                "birth_date": birth_date,
                "sex": sex,
                "ssn": ssn,
                "street": street,
                "city": city,
                "state": state,
                "zip_code": zip_code,
                "home_phone": home_phone,
                "work_phone": work_phone,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "import-patient-documents"), body)
        return CareQualityImportPatientDocumentsResponse.from_dict(raw)
