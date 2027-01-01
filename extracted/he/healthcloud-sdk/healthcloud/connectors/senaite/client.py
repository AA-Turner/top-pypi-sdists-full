from __future__ import annotations

from ...models.base import JsonValue
from ..base import ConnectorClient
from .generated_requests import (
    SenaiteCancelSampleRequest,
    SenaiteCreateAnalysisCategoryRequest,
    SenaiteCreateAnalysisServiceRequest,
    SenaiteCreateClientRequest,
    SenaiteCreateContactRequest,
    SenaiteCreateDepartmentRequest,
    SenaiteCreateSampleRequest,
    SenaiteCreateSampleTypeRequest,
    SenaiteDeactivateClientRequest,
    SenaiteEnsureSenaiteClientForTenantRequest,
    SenaiteGetClientByIdRequest,
    SenaiteGetClientByUidRequest,
    SenaiteGetContactsForClientRequest,
    SenaiteGetSampleByIdRequest,
    SenaiteGetSampleByUidRequest,
    SenaiteGetSamplesByClientIdRequest,
    SenaiteSearchRequest,
    SenaiteUpdateClientRequest,
    SenaiteUpdateSampleRequest,
)
from .models import (
    SenaiteCancelSampleResponse,
    SenaiteCreateAnalysisCategoryResponse,
    SenaiteCreateAnalysisServiceResponse,
    SenaiteCreateClientResponse,
    SenaiteCreateContactResponse,
    SenaiteCreateDepartmentResponse,
    SenaiteCreateSampleResponse,
    SenaiteCreateSampleTypeResponse,
    SenaiteDeactivateClientResponse,
    SenaiteEnsureSenaiteClientForTenantResponse,
    SenaiteGetAllClientsResponse,
    SenaiteGetAllSamplesResponse,
    SenaiteGetAnalysisServicesResponse,
    SenaiteGetCatalogsResponse,
    SenaiteGetClientByIdResponse,
    SenaiteGetClientByUidResponse,
    SenaiteGetContactsForClientResponse,
    SenaiteGetCurrentUserResponse,
    SenaiteGetSampleByIdResponse,
    SenaiteGetSampleByUidResponse,
    SenaiteGetSamplesByClientIdResponse,
    SenaiteGetSampleTypesResponse,
    SenaiteLoginResponse,
    SenaiteLogoutResponse,
    SenaiteSearchResponse,
    SenaiteUpdateClientResponse,
    SenaiteUpdateSampleResponse,
)

#: Slug used in every gateway path for this connector.
_SLUG = "senaite"


class SenaiteClient(ConnectorClient):
    """SDK client for the Senaite connector."""

    def __init__(
        self,
        gateway_url: str,
        *,
        username: str,
        password: str,
        base_url: str,
        access_token: str | None = None,
        timeout: float = 30.0,
    ) -> None:
        super().__init__(gateway_url, access_token=access_token, timeout=timeout)
        self._require_credentials("senaite", username=username, password=password, base_url=base_url)
        self._creds: dict[str, JsonValue] = {"username": username, "password": password, "base_url": base_url}

    def login(self) -> SenaiteLoginResponse:
        body = dict(self._creds)
        raw = self._post_raw(self._make_path(_SLUG, "login"), body)
        return SenaiteLoginResponse.from_dict(raw)

    def logout(self) -> SenaiteLogoutResponse:
        body = dict(self._creds)
        raw = self._post_raw(self._make_path(_SLUG, "logout"), body)
        return SenaiteLogoutResponse.from_dict(raw)

    def get_current_user(self) -> SenaiteGetCurrentUserResponse:
        body = dict(self._creds)
        raw = self._post_raw(self._make_path(_SLUG, "get-current-user"), body)
        return SenaiteGetCurrentUserResponse.from_dict(raw)

    def get_all_clients(self) -> SenaiteGetAllClientsResponse:
        body = dict(self._creds)
        raw = self._post_raw(self._make_path(_SLUG, "get-all-clients"), body)
        return SenaiteGetAllClientsResponse.from_dict(raw)

    def get_client_by_id(self, request: SenaiteGetClientByIdRequest) -> SenaiteGetClientByIdResponse:
        client_id = request.client_id
        body = self._merge(self._creds, {"client_id": client_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-client-by-id"), body)
        return SenaiteGetClientByIdResponse.from_dict(raw)

    def get_client_by_uid(self, request: SenaiteGetClientByUidRequest) -> SenaiteGetClientByUidResponse:
        uid = request.uid
        complete = request.complete
        body = self._merge(self._creds, {"uid": uid, "complete": complete})
        raw = self._post_raw(self._make_path(_SLUG, "get-client-by-uid"), body)
        return SenaiteGetClientByUidResponse.from_dict(raw)

    def create_client(self, request: SenaiteCreateClientRequest) -> SenaiteCreateClientResponse:
        title = request.title
        name = request.name
        client_id = request.client_id
        email_address = request.email_address
        phone = request.phone
        body = self._merge(
            self._creds,
            {"title": title, "name": name, "client_id": client_id, "email_address": email_address, "phone": phone},
        )
        raw = self._post_raw(self._make_path(_SLUG, "create-client"), body)
        return SenaiteCreateClientResponse.from_dict(raw)

    def update_client(self, request: SenaiteUpdateClientRequest) -> SenaiteUpdateClientResponse:
        uid = request.uid
        updates = request.updates
        body = self._merge(self._creds, {"uid": uid, "updates": updates})
        raw = self._post_raw(self._make_path(_SLUG, "update-client"), body)
        return SenaiteUpdateClientResponse.from_dict(raw)

    def deactivate_client(self, request: SenaiteDeactivateClientRequest) -> SenaiteDeactivateClientResponse:
        uid = request.uid
        body = self._merge(self._creds, {"uid": uid})
        raw = self._post_raw(self._make_path(_SLUG, "deactivate-client"), body)
        return SenaiteDeactivateClientResponse.from_dict(raw)

    def get_all_samples(self) -> SenaiteGetAllSamplesResponse:
        body = dict(self._creds)
        raw = self._post_raw(self._make_path(_SLUG, "get-all-samples"), body)
        return SenaiteGetAllSamplesResponse.from_dict(raw)

    def get_samples_by_client_id(
        self, request: SenaiteGetSamplesByClientIdRequest
    ) -> SenaiteGetSamplesByClientIdResponse:
        client_id = request.client_id
        body = self._merge(self._creds, {"client_id": client_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-samples-by-client-id"), body)
        return SenaiteGetSamplesByClientIdResponse.from_dict(raw)

    def get_sample_by_id(self, request: SenaiteGetSampleByIdRequest) -> SenaiteGetSampleByIdResponse:
        sample_id = request.sample_id
        body = self._merge(self._creds, {"sample_id": sample_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-sample-by-id"), body)
        return SenaiteGetSampleByIdResponse.from_dict(raw)

    def get_sample_by_uid(self, request: SenaiteGetSampleByUidRequest) -> SenaiteGetSampleByUidResponse:
        uid = request.uid
        complete = request.complete
        body = self._merge(self._creds, {"uid": uid, "complete": complete})
        raw = self._post_raw(self._make_path(_SLUG, "get-sample-by-uid"), body)
        return SenaiteGetSampleByUidResponse.from_dict(raw)

    def create_sample(self, request: SenaiteCreateSampleRequest) -> SenaiteCreateSampleResponse:
        client_uid = request.client_uid
        contact_uid = request.contact_uid
        sample_type_uid = request.sample_type_uid
        date_sampled = request.date_sampled
        priority = request.priority
        analyses_uids = request.analyses_uids
        body = self._merge(
            self._creds,
            {
                "client_uid": client_uid,
                "contact_uid": contact_uid,
                "sample_type_uid": sample_type_uid,
                "date_sampled": date_sampled,
                "priority": priority,
                "analyses_uids": analyses_uids,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "create-sample"), body)
        return SenaiteCreateSampleResponse.from_dict(raw)

    def update_sample(self, request: SenaiteUpdateSampleRequest) -> SenaiteUpdateSampleResponse:
        uid = request.uid
        updates = request.updates
        body = self._merge(self._creds, {"uid": uid, "updates": updates})
        raw = self._post_raw(self._make_path(_SLUG, "update-sample"), body)
        return SenaiteUpdateSampleResponse.from_dict(raw)

    def cancel_sample(self, request: SenaiteCancelSampleRequest) -> SenaiteCancelSampleResponse:
        uid = request.uid
        body = self._merge(self._creds, {"uid": uid})
        raw = self._post_raw(self._make_path(_SLUG, "cancel-sample"), body)
        return SenaiteCancelSampleResponse.from_dict(raw)

    def create_contact(self, request: SenaiteCreateContactRequest) -> SenaiteCreateContactResponse:
        client_path = request.client_path
        firstname = request.firstname
        surname = request.surname
        email_address = request.email_address
        business_phone = request.business_phone
        mobile_phone = request.mobile_phone
        job_title = request.job_title
        department = request.department
        username = request.username
        body = self._merge(
            self._creds,
            {
                "client_path": client_path,
                "firstname": firstname,
                "surname": surname,
                "email_address": email_address,
                "business_phone": business_phone,
                "mobile_phone": mobile_phone,
                "job_title": job_title,
                "department": department,
                "username": username,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "create-contact"), body)
        return SenaiteCreateContactResponse.from_dict(raw)

    def get_contacts_for_client(
        self, request: SenaiteGetContactsForClientRequest
    ) -> SenaiteGetContactsForClientResponse:
        client_uid = request.client_uid
        body = self._merge(self._creds, {"client_uid": client_uid})
        raw = self._post_raw(self._make_path(_SLUG, "get-contacts-for-client"), body)
        return SenaiteGetContactsForClientResponse.from_dict(raw)

    def get_sample_types(self) -> SenaiteGetSampleTypesResponse:
        body = dict(self._creds)
        raw = self._post_raw(self._make_path(_SLUG, "get-sample-types"), body)
        return SenaiteGetSampleTypesResponse.from_dict(raw)

    def create_sample_type(self, request: SenaiteCreateSampleTypeRequest) -> SenaiteCreateSampleTypeResponse:
        title = request.title
        description = request.description
        hazardous = request.hazardous
        prefix = request.prefix
        minimum_volume = request.minimum_volume
        retention_period = request.retention_period
        body = self._merge(
            self._creds,
            {
                "title": title,
                "description": description,
                "hazardous": hazardous,
                "prefix": prefix,
                "minimum_volume": minimum_volume,
                "retention_period": retention_period,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "create-sample-type"), body)
        return SenaiteCreateSampleTypeResponse.from_dict(raw)

    def get_analysis_services(self) -> SenaiteGetAnalysisServicesResponse:
        body = dict(self._creds)
        raw = self._post_raw(self._make_path(_SLUG, "get-analysis-services"), body)
        return SenaiteGetAnalysisServicesResponse.from_dict(raw)

    def create_analysis_service(
        self, request: SenaiteCreateAnalysisServiceRequest
    ) -> SenaiteCreateAnalysisServiceResponse:
        title = request.title
        short_title = request.short_title
        keyword = request.keyword
        point_of_capture = request.point_of_capture
        category_uid = request.category_uid
        department_uid = request.department_uid
        unit = request.unit
        price = request.price
        vat = request.vat
        body = self._merge(
            self._creds,
            {
                "title": title,
                "short_title": short_title,
                "keyword": keyword,
                "point_of_capture": point_of_capture,
                "category_uid": category_uid,
                "department_uid": department_uid,
                "unit": unit,
                "price": price,
                "vat": vat,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "create-analysis-service"), body)
        return SenaiteCreateAnalysisServiceResponse.from_dict(raw)

    def create_department(self, request: SenaiteCreateDepartmentRequest) -> SenaiteCreateDepartmentResponse:
        title = request.title
        description = request.description
        manager_uid = request.manager_uid
        department_id = request.department_id
        body = self._merge(
            self._creds,
            {"title": title, "description": description, "manager_uid": manager_uid, "department_id": department_id},
        )
        raw = self._post_raw(self._make_path(_SLUG, "create-department"), body)
        return SenaiteCreateDepartmentResponse.from_dict(raw)

    def create_analysis_category(
        self, request: SenaiteCreateAnalysisCategoryRequest
    ) -> SenaiteCreateAnalysisCategoryResponse:
        title = request.title
        description = request.description
        department_uid = request.department_uid
        body = self._merge(self._creds, {"title": title, "description": description, "department_uid": department_uid})
        raw = self._post_raw(self._make_path(_SLUG, "create-analysis-category"), body)
        return SenaiteCreateAnalysisCategoryResponse.from_dict(raw)

    def get_catalogs(self) -> SenaiteGetCatalogsResponse:
        body = dict(self._creds)
        raw = self._post_raw(self._make_path(_SLUG, "get-catalogs"), body)
        return SenaiteGetCatalogsResponse.from_dict(raw)

    def search(self, request: SenaiteSearchRequest) -> SenaiteSearchResponse:
        search_params = request.search_params
        body = self._merge(self._creds, {"search_params": search_params})
        raw = self._post_raw(self._make_path(_SLUG, "search"), body)
        return SenaiteSearchResponse.from_dict(raw)

    def ensure_senaite_client_for_tenant(
        self, request: SenaiteEnsureSenaiteClientForTenantRequest
    ) -> SenaiteEnsureSenaiteClientForTenantResponse:
        tenant_id = request.tenant_id
        get_account_by_tenant_id = request.get_account_by_tenant_id
        set_account_senaite_id = request.set_account_senaite_id
        body = self._merge(
            self._creds,
            {
                "tenant_id": tenant_id,
                "get_account_by_tenant_id": get_account_by_tenant_id,
                "set_account_senaite_id": set_account_senaite_id,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "ensure-senaite-client-for-tenant"), body)
        return SenaiteEnsureSenaiteClientForTenantResponse.from_dict(raw)
