from __future__ import annotations

from typing import Literal

from ...models.base import JsonValue
from ..base import ConnectorClient
from .generated_requests import (
    SalesforceBuildCaseDescriptionRequest,
    SalesforceCreateAccountRequest,
    SalesforceCreateCallLogRequest,
    SalesforceCreateCampaignRequest,
    SalesforceCreateCaseRequest,
    SalesforceCreateContactRequest,
    SalesforceCreateEventRequest,
    SalesforceCreatePatientRequest,
    SalesforceCreateRequest,
    SalesforceCreateSegmentRequest,
    SalesforceDeleteAccountRequest,
    SalesforceDeleteCallLogRequest,
    SalesforceDeleteCampaignRequest,
    SalesforceDeleteCaseRequest,
    SalesforceDeleteEventRequest,
    SalesforceDeletePatientRequest,
    SalesforceDeleteSegmentRequest,
    SalesforceDescribeRequest,
    SalesforceGetAccountByTenantRequest,
    SalesforceGetAccountRequest,
    SalesforceGetCallLogRequest,
    SalesforceGetCampaignRequest,
    SalesforceGetCaseRequest,
    SalesforceGetContactRequest,
    SalesforceGetEventRequest,
    SalesforceGetHealthcareOrgIdByTenantRequest,
    SalesforceGetPatientByEmailRequest,
    SalesforceGetPatientByPhoneRequest,
    SalesforceGetPatientRequest,
    SalesforceGetRequest,
    SalesforceGetSegmentRequest,
    SalesforceQueryRequest,
    SalesforceScheduleEventRequest,
    SalesforceSetAccountSenaiteIdRequest,
    SalesforceUpdateAccountAssetsRequest,
    SalesforceUpdateAccountRequest,
    SalesforceUpdateCallLogRequest,
    SalesforceUpdateCampaignRequest,
    SalesforceUpdatePatientRequest,
    SalesforceUpdateRequest,
    SalesforceUpdateSegmentRequest,
)
from .models import (
    SalesforceBuildCaseDescriptionResponse,
    SalesforceCreateAccountResponse,
    SalesforceCreateCallLogResponse,
    SalesforceCreateCampaignResponse,
    SalesforceCreateCaseResponse,
    SalesforceCreateContactResponse,
    SalesforceCreateEventResponse,
    SalesforceCreatePatientResponse,
    SalesforceCreateResponse,
    SalesforceCreateSegmentResponse,
    SalesforceDeleteAccountResponse,
    SalesforceDeleteCallLogResponse,
    SalesforceDeleteCampaignResponse,
    SalesforceDeleteCaseResponse,
    SalesforceDeleteEventResponse,
    SalesforceDeletePatientResponse,
    SalesforceDeleteSegmentResponse,
    SalesforceDescribeResponse,
    SalesforceGetAccountByTenantResponse,
    SalesforceGetAccountResponse,
    SalesforceGetAvailableSlotsResponse,
    SalesforceGetCallLogResponse,
    SalesforceGetCampaignResponse,
    SalesforceGetCaseResponse,
    SalesforceGetConfigurationResponse,
    SalesforceGetContactResponse,
    SalesforceGetEventResponse,
    SalesforceGetHealthcareOrgIdByTenantResponse,
    SalesforceGetNotScheduledEventsResponse,
    SalesforceGetPatientByEmailResponse,
    SalesforceGetPatientByPhoneResponse,
    SalesforceGetPatientResponse,
    SalesforceGetResponse,
    SalesforceGetSegmentResponse,
    SalesforceListAccountsResponse,
    SalesforceListCallLogsResponse,
    SalesforceListCampaignsResponse,
    SalesforceListCasesResponse,
    SalesforceListEventsResponse,
    SalesforceListPatientsResponse,
    SalesforceListSegmentsResponse,
    SalesforceQueryResponse,
    SalesforceScheduleEventResponse,
    SalesforceSetAccountSenaiteIdResponse,
    SalesforceUpdateAccountAssetsResponse,
    SalesforceUpdateAccountResponse,
    SalesforceUpdateCallLogResponse,
    SalesforceUpdateCampaignResponse,
    SalesforceUpdatePatientResponse,
    SalesforceUpdateResponse,
    SalesforceUpdateSegmentResponse,
)

#: Slug used in every gateway path for this connector.
_SLUG = "salesforce"


class SalesforceClient(ConnectorClient):
    """SDK client for the Salesforce connector."""

    def __init__(
        self,
        gateway_url: str,
        *,
        client_id: str,
        client_secret: str,
        username: str,
        password: str,
        mode: Literal["sandbox", "live"] = "sandbox",
        access_token: str | None = None,
        timeout: float = 30.0,
    ) -> None:
        super().__init__(gateway_url, access_token=access_token, timeout=timeout)
        self._require_credentials(
            "salesforce", client_id=client_id, client_secret=client_secret, username=username, password=password
        )
        self._validate_mode(mode)
        self._creds: dict[str, JsonValue] = {
            "client_id": client_id,
            "client_secret": client_secret,
            "username": username,
            "password": password,
            "mode": mode,
        }

    def query(self, request: SalesforceQueryRequest) -> SalesforceQueryResponse:
        soql = request.soql
        body = self._merge(self._creds, {"soql": soql})
        raw = self._post_raw(self._make_path(_SLUG, "query"), body)
        return SalesforceQueryResponse.from_dict(raw)

    def create(self, request: SalesforceCreateRequest) -> SalesforceCreateResponse:
        sobject = request.sobject
        record = request.record
        body = self._merge(self._creds, {"sobject": sobject, "record": record})
        raw = self._post_raw(self._make_path(_SLUG, "create"), body)
        return SalesforceCreateResponse.from_dict(raw)

    def get(self, request: SalesforceGetRequest) -> SalesforceGetResponse:
        sobject = request.sobject
        record_id = request.record_id
        body = self._merge(self._creds, {"sobject": sobject, "record_id": record_id})
        raw = self._post_raw(self._make_path(_SLUG, "get"), body)
        return SalesforceGetResponse.from_dict(raw)

    def update(self, request: SalesforceUpdateRequest) -> SalesforceUpdateResponse:
        sobject = request.sobject
        record_id = request.record_id
        data = request.data
        body = self._merge(
            self._creds,
            {"sobject": sobject, "record_id": record_id, "data": data},
        )
        raw = self._post_raw(self._make_path(_SLUG, "update"), body)
        return SalesforceUpdateResponse.from_dict(raw)

    def describe(self, request: SalesforceDescribeRequest) -> SalesforceDescribeResponse:
        sobject = request.sobject
        body = self._merge(self._creds, {"sobject": sobject})
        raw = self._post_raw(self._make_path(_SLUG, "describe"), body)
        return SalesforceDescribeResponse.from_dict(raw)

    def get_configuration(self) -> SalesforceGetConfigurationResponse:
        body = dict(self._creds)
        raw = self._post_raw(self._make_path(_SLUG, "get-configuration"), body)
        return SalesforceGetConfigurationResponse.from_dict(raw)

    def list_accounts(self) -> SalesforceListAccountsResponse:
        body = dict(self._creds)
        raw = self._post_raw(self._make_path(_SLUG, "list-accounts"), body)
        return SalesforceListAccountsResponse.from_dict(raw)

    def get_account(self, request: SalesforceGetAccountRequest) -> SalesforceGetAccountResponse:
        account_id = request.account_id
        body = self._merge(self._creds, {"account_id": account_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-account"), body)
        return SalesforceGetAccountResponse.from_dict(raw)

    def get_account_by_tenant(
        self, request: SalesforceGetAccountByTenantRequest
    ) -> SalesforceGetAccountByTenantResponse:
        tenant_id = request.tenant_id
        body = self._merge(self._creds, {"tenant_id": tenant_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-account-by-tenant"), body)
        return SalesforceGetAccountByTenantResponse.from_dict(raw)

    def get_healthcare_org_id_by_tenant(
        self, request: SalesforceGetHealthcareOrgIdByTenantRequest
    ) -> SalesforceGetHealthcareOrgIdByTenantResponse:
        tenant_id = request.tenant_id
        body = self._merge(self._creds, {"tenant_id": tenant_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-healthcare-org-id-by-tenant"), body)
        return SalesforceGetHealthcareOrgIdByTenantResponse.from_dict(raw)

    def create_account(self, request: SalesforceCreateAccountRequest) -> SalesforceCreateAccountResponse:
        record = request.record
        body = self._merge(self._creds, {"record": record})
        raw = self._post_raw(self._make_path(_SLUG, "create-account"), body)
        return SalesforceCreateAccountResponse.from_dict(raw)

    def update_account(self, request: SalesforceUpdateAccountRequest) -> SalesforceUpdateAccountResponse:
        record = request.record
        body = self._merge(self._creds, {"record": record})
        raw = self._post_raw(self._make_path(_SLUG, "update-account"), body)
        return SalesforceUpdateAccountResponse.from_dict(raw)

    def update_account_assets(
        self, request: SalesforceUpdateAccountAssetsRequest
    ) -> SalesforceUpdateAccountAssetsResponse:
        account_id = request.account_id
        assets = request.assets
        body = self._merge(self._creds, {"account_id": account_id, "assets": assets})
        raw = self._post_raw(self._make_path(_SLUG, "update-account-assets"), body)
        return SalesforceUpdateAccountAssetsResponse.from_dict(raw)

    def delete_account(self, request: SalesforceDeleteAccountRequest) -> SalesforceDeleteAccountResponse:
        account_id = request.account_id
        body = self._merge(self._creds, {"account_id": account_id})
        raw = self._post_raw(self._make_path(_SLUG, "delete-account"), body)
        return SalesforceDeleteAccountResponse.from_dict(raw)

    def set_account_senaite_id(
        self, request: SalesforceSetAccountSenaiteIdRequest
    ) -> SalesforceSetAccountSenaiteIdResponse:
        account_id = request.account_id
        senaite_id = request.senaite_id
        body = self._merge(self._creds, {"account_id": account_id, "senaite_id": senaite_id})
        raw = self._post_raw(self._make_path(_SLUG, "set-account-senaite-id"), body)
        return SalesforceSetAccountSenaiteIdResponse.from_dict(raw)

    def list_campaigns(self) -> SalesforceListCampaignsResponse:
        body = dict(self._creds)
        raw = self._post_raw(self._make_path(_SLUG, "list-campaigns"), body)
        return SalesforceListCampaignsResponse.from_dict(raw)

    def get_campaign(self, request: SalesforceGetCampaignRequest) -> SalesforceGetCampaignResponse:
        campaign_id = request.campaign_id
        body = self._merge(self._creds, {"campaign_id": campaign_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-campaign"), body)
        return SalesforceGetCampaignResponse.from_dict(raw)

    def create_campaign(self, request: SalesforceCreateCampaignRequest) -> SalesforceCreateCampaignResponse:
        record = request.record
        body = self._merge(self._creds, {"record": record})
        raw = self._post_raw(self._make_path(_SLUG, "create-campaign"), body)
        return SalesforceCreateCampaignResponse.from_dict(raw)

    def update_campaign(self, request: SalesforceUpdateCampaignRequest) -> SalesforceUpdateCampaignResponse:
        record = request.record
        body = self._merge(self._creds, {"record": record})
        raw = self._post_raw(self._make_path(_SLUG, "update-campaign"), body)
        return SalesforceUpdateCampaignResponse.from_dict(raw)

    def delete_campaign(self, request: SalesforceDeleteCampaignRequest) -> SalesforceDeleteCampaignResponse:
        campaign_id = request.campaign_id
        body = self._merge(self._creds, {"campaign_id": campaign_id})
        raw = self._post_raw(self._make_path(_SLUG, "delete-campaign"), body)
        return SalesforceDeleteCampaignResponse.from_dict(raw)

    def list_segments(self) -> SalesforceListSegmentsResponse:
        body = dict(self._creds)
        raw = self._post_raw(self._make_path(_SLUG, "list-segments"), body)
        return SalesforceListSegmentsResponse.from_dict(raw)

    def get_segment(self, request: SalesforceGetSegmentRequest) -> SalesforceGetSegmentResponse:
        segment_id = request.segment_id
        body = self._merge(self._creds, {"segment_id": segment_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-segment"), body)
        return SalesforceGetSegmentResponse.from_dict(raw)

    def create_segment(self, request: SalesforceCreateSegmentRequest) -> SalesforceCreateSegmentResponse:
        record = request.record
        body = self._merge(self._creds, {"record": record})
        raw = self._post_raw(self._make_path(_SLUG, "create-segment"), body)
        return SalesforceCreateSegmentResponse.from_dict(raw)

    def update_segment(self, request: SalesforceUpdateSegmentRequest) -> SalesforceUpdateSegmentResponse:
        record = request.record
        body = self._merge(self._creds, {"record": record})
        raw = self._post_raw(self._make_path(_SLUG, "update-segment"), body)
        return SalesforceUpdateSegmentResponse.from_dict(raw)

    def delete_segment(self, request: SalesforceDeleteSegmentRequest) -> SalesforceDeleteSegmentResponse:
        segment_id = request.segment_id
        body = self._merge(self._creds, {"segment_id": segment_id})
        raw = self._post_raw(self._make_path(_SLUG, "delete-segment"), body)
        return SalesforceDeleteSegmentResponse.from_dict(raw)

    def get_contact(self, request: SalesforceGetContactRequest) -> SalesforceGetContactResponse:
        email = request.email
        phone = request.phone
        body = self._merge(self._creds, {"email": email, "phone": phone})
        raw = self._post_raw(self._make_path(_SLUG, "get-contact"), body)
        return SalesforceGetContactResponse.from_dict(raw)

    def create_contact(self, request: SalesforceCreateContactRequest) -> SalesforceCreateContactResponse:
        record = request.record
        body = self._merge(self._creds, {"record": record})
        raw = self._post_raw(self._make_path(_SLUG, "create-contact"), body)
        return SalesforceCreateContactResponse.from_dict(raw)

    def list_patients(self) -> SalesforceListPatientsResponse:
        body = dict(self._creds)
        raw = self._post_raw(self._make_path(_SLUG, "list-patients"), body)
        return SalesforceListPatientsResponse.from_dict(raw)

    def get_patient(self, request: SalesforceGetPatientRequest) -> SalesforceGetPatientResponse:
        patient_id = request.patient_id
        body = self._merge(self._creds, {"patient_id": patient_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-patient"), body)
        return SalesforceGetPatientResponse.from_dict(raw)

    def get_patient_by_email(self, request: SalesforceGetPatientByEmailRequest) -> SalesforceGetPatientByEmailResponse:
        email = request.email
        healthcare_org_id = request.healthcare_org_id
        body = self._merge(self._creds, {"email": email, "healthcare_org_id": healthcare_org_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-patient-by-email"), body)
        return SalesforceGetPatientByEmailResponse.from_dict(raw)

    def get_patient_by_phone(self, request: SalesforceGetPatientByPhoneRequest) -> SalesforceGetPatientByPhoneResponse:
        phone = request.phone
        body = self._merge(self._creds, {"phone": phone})
        raw = self._post_raw(self._make_path(_SLUG, "get-patient-by-phone"), body)
        return SalesforceGetPatientByPhoneResponse.from_dict(raw)

    def create_patient(self, request: SalesforceCreatePatientRequest) -> SalesforceCreatePatientResponse:
        record = request.record
        body = self._merge(self._creds, {"record": record})
        raw = self._post_raw(self._make_path(_SLUG, "create-patient"), body)
        return SalesforceCreatePatientResponse.from_dict(raw)

    def update_patient(self, request: SalesforceUpdatePatientRequest) -> SalesforceUpdatePatientResponse:
        record = request.record
        body = self._merge(self._creds, {"record": record})
        raw = self._post_raw(self._make_path(_SLUG, "update-patient"), body)
        return SalesforceUpdatePatientResponse.from_dict(raw)

    def delete_patient(self, request: SalesforceDeletePatientRequest) -> SalesforceDeletePatientResponse:
        patient_id = request.patient_id
        body = self._merge(self._creds, {"patient_id": patient_id})
        raw = self._post_raw(self._make_path(_SLUG, "delete-patient"), body)
        return SalesforceDeletePatientResponse.from_dict(raw)

    def build_case_description(
        self, request: SalesforceBuildCaseDescriptionRequest
    ) -> SalesforceBuildCaseDescriptionResponse:
        record = request.record
        body = self._merge(self._creds, {"record": record})
        raw = self._post_raw(self._make_path(_SLUG, "build-case-description"), body)
        return SalesforceBuildCaseDescriptionResponse.from_dict(raw)

    def create_case(self, request: SalesforceCreateCaseRequest) -> SalesforceCreateCaseResponse:
        record = request.record
        body = self._merge(self._creds, {"record": record})
        raw = self._post_raw(self._make_path(_SLUG, "create-case"), body)
        return SalesforceCreateCaseResponse.from_dict(raw)

    def list_cases(self) -> SalesforceListCasesResponse:
        body = dict(self._creds)
        raw = self._post_raw(self._make_path(_SLUG, "list-cases"), body)
        return SalesforceListCasesResponse.from_dict(raw)

    def get_case(self, request: SalesforceGetCaseRequest) -> SalesforceGetCaseResponse:
        case_id = request.case_id
        body = self._merge(self._creds, {"case_id": case_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-case"), body)
        return SalesforceGetCaseResponse.from_dict(raw)

    def delete_case(self, request: SalesforceDeleteCaseRequest) -> SalesforceDeleteCaseResponse:
        case_id = request.case_id
        body = self._merge(self._creds, {"case_id": case_id})
        raw = self._post_raw(self._make_path(_SLUG, "delete-case"), body)
        return SalesforceDeleteCaseResponse.from_dict(raw)

    def list_call_logs(self) -> SalesforceListCallLogsResponse:
        body = dict(self._creds)
        raw = self._post_raw(self._make_path(_SLUG, "list-call-logs"), body)
        return SalesforceListCallLogsResponse.from_dict(raw)

    def get_call_log(self, request: SalesforceGetCallLogRequest) -> SalesforceGetCallLogResponse:
        call_log_id = request.call_log_id
        body = self._merge(self._creds, {"call_log_id": call_log_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-call-log"), body)
        return SalesforceGetCallLogResponse.from_dict(raw)

    def create_call_log(self, request: SalesforceCreateCallLogRequest) -> SalesforceCreateCallLogResponse:
        record = request.record
        body = self._merge(self._creds, {"record": record})
        raw = self._post_raw(self._make_path(_SLUG, "create-call-log"), body)
        return SalesforceCreateCallLogResponse.from_dict(raw)

    def update_call_log(self, request: SalesforceUpdateCallLogRequest) -> SalesforceUpdateCallLogResponse:
        record = request.record
        body = self._merge(self._creds, {"record": record})
        raw = self._post_raw(self._make_path(_SLUG, "update-call-log"), body)
        return SalesforceUpdateCallLogResponse.from_dict(raw)

    def delete_call_log(self, request: SalesforceDeleteCallLogRequest) -> SalesforceDeleteCallLogResponse:
        call_log_id = request.call_log_id
        body = self._merge(self._creds, {"call_log_id": call_log_id})
        raw = self._post_raw(self._make_path(_SLUG, "delete-call-log"), body)
        return SalesforceDeleteCallLogResponse.from_dict(raw)

    def list_events(self) -> SalesforceListEventsResponse:
        body = dict(self._creds)
        raw = self._post_raw(self._make_path(_SLUG, "list-events"), body)
        return SalesforceListEventsResponse.from_dict(raw)

    def get_event(self, request: SalesforceGetEventRequest) -> SalesforceGetEventResponse:
        event_id = request.event_id
        body = self._merge(self._creds, {"event_id": event_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-event"), body)
        return SalesforceGetEventResponse.from_dict(raw)

    def create_event(self, request: SalesforceCreateEventRequest) -> SalesforceCreateEventResponse:
        record = request.record
        body = self._merge(self._creds, {"record": record})
        raw = self._post_raw(self._make_path(_SLUG, "create-event"), body)
        return SalesforceCreateEventResponse.from_dict(raw)

    def delete_event(self, request: SalesforceDeleteEventRequest) -> SalesforceDeleteEventResponse:
        event_id = request.event_id
        body = self._merge(self._creds, {"event_id": event_id})
        raw = self._post_raw(self._make_path(_SLUG, "delete-event"), body)
        return SalesforceDeleteEventResponse.from_dict(raw)

    def get_available_slots(self) -> SalesforceGetAvailableSlotsResponse:
        body = dict(self._creds)
        raw = self._post_raw(self._make_path(_SLUG, "get-available-slots"), body)
        return SalesforceGetAvailableSlotsResponse.from_dict(raw)

    def get_not_scheduled_events(self) -> SalesforceGetNotScheduledEventsResponse:
        body = dict(self._creds)
        raw = self._post_raw(self._make_path(_SLUG, "get-not-scheduled-events"), body)
        return SalesforceGetNotScheduledEventsResponse.from_dict(raw)

    def schedule_event(self, request: SalesforceScheduleEventRequest) -> SalesforceScheduleEventResponse:
        event_id = request.event_id
        what_id = request.what_id
        body = self._merge(self._creds, {"event_id": event_id, "what_id": what_id})
        raw = self._post_raw(self._make_path(_SLUG, "schedule-event"), body)
        return SalesforceScheduleEventResponse.from_dict(raw)
