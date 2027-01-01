from __future__ import annotations

from typing import Literal

from ...models.base import JsonValue
from ..base import ConnectorClient
from .generated_requests import (
    SteadyMDAddAllergyIntoleranceRequest,
    SteadyMDClaimIdentityVerificationRequest,
    SteadyMDCreateConsultIssueRequest,
    SteadyMDCreateConsultRequest,
    SteadyMDCreateEpisodeLabRequisitionRequest,
    SteadyMDCreateEpisodeRequest,
    SteadyMDCreateIntakeRequest,
    SteadyMDCreateLabOrderRequest,
    SteadyMDCreateLabOrderResultRequest,
    SteadyMDCreateMessageRequest,
    SteadyMDCreatePatientRequest,
    SteadyMDGetClinicianRequest,
    SteadyMDGetConsultAvailabilityRequest,
    SteadyMDGetConsultPatientUiRequest,
    SteadyMDGetConsultRequest,
    SteadyMDGetEpisodeLabRequisitionRequest,
    SteadyMDGetEpisodeRequest,
    SteadyMDGetEpisodeSignedDocumentsRequest,
    SteadyMDGetIntakeRequest,
    SteadyMDGetLabOrderPdfRequest,
    SteadyMDGetLabOrderRequest,
    SteadyMDGetLabOrderResultRequest,
    SteadyMDGetLabResultPdfRequest,
    SteadyMDGetMessageRequest,
    SteadyMDGetPatientRequest,
    SteadyMDGetProgramAppointmentsRequest,
    SteadyMDGetProgramConsultOptionsRequest,
    SteadyMDGetProgramLabsRequest,
    SteadyMDGetProgramRequest,
    SteadyMDListConsultsRequest,
    SteadyMDListIntakesRequest,
    SteadyMDListLabOrderResultsRequest,
    SteadyMDListLabOrdersRequest,
    SteadyMDListMessagesRequest,
    SteadyMDListPharmaciesRequest,
    SteadyMDListProgramCliniciansRequest,
    SteadyMDListProgramsRequest,
    SteadyMDPatchEpisodeRequest,
    SteadyMDScheduleConsultAppointmentRequest,
    SteadyMDSendConsultMessageRequest,
    SteadyMDUpdateConsultStatusRequest,
    SteadyMDUpdateEpisodeRequest,
    SteadyMDUpdateIntakeRequest,
)
from .models import (
    SteadyMDAddAllergyIntoleranceResponse,
    SteadyMDClaimIdentityVerificationResponse,
    SteadyMDCreateConsultIssueResponse,
    SteadyMDCreateConsultResponse,
    SteadyMDCreateEpisodeLabRequisitionResponse,
    SteadyMDCreateEpisodeResponse,
    SteadyMDCreateIntakeResponse,
    SteadyMDCreateLabOrderResponse,
    SteadyMDCreateLabOrderResultResponse,
    SteadyMDCreateMessageResponse,
    SteadyMDCreatePatientResponse,
    SteadyMDGetClinicianResponse,
    SteadyMDGetConsultAvailabilityResponse,
    SteadyMDGetConsultPatientUiResponse,
    SteadyMDGetConsultResponse,
    SteadyMDGetEpisodeLabRequisitionResponse,
    SteadyMDGetEpisodeResponse,
    SteadyMDGetEpisodeSignedDocumentsResponse,
    SteadyMDGetIntakeResponse,
    SteadyMDGetLabOrderPdfResponse,
    SteadyMDGetLabOrderResponse,
    SteadyMDGetLabOrderResultResponse,
    SteadyMDGetLabResultPdfResponse,
    SteadyMDGetMessageResponse,
    SteadyMDGetPatientResponse,
    SteadyMDGetProgramAppointmentsResponse,
    SteadyMDGetProgramConsultOptionsResponse,
    SteadyMDGetProgramLabsResponse,
    SteadyMDGetProgramResponse,
    SteadyMDListConsultsResponse,
    SteadyMDListIntakesResponse,
    SteadyMDListLabOrderResultsResponse,
    SteadyMDListLabOrdersResponse,
    SteadyMDListMessagesResponse,
    SteadyMDListPharmaciesResponse,
    SteadyMDListProgramCliniciansResponse,
    SteadyMDListProgramsResponse,
    SteadyMDPatchEpisodeResponse,
    SteadyMDScheduleConsultAppointmentResponse,
    SteadyMDSendConsultMessageResponse,
    SteadyMDUpdateConsultStatusResponse,
    SteadyMDUpdateEpisodeResponse,
    SteadyMDUpdateIntakeResponse,
)

#: Slug used in every gateway path for this connector.
_SLUG = "steadymd"


class SteadyMDClient(ConnectorClient):
    """SDK client for the Steadymd connector."""

    def __init__(
        self,
        gateway_url: str,
        *,
        api_key: str | None = None,
        token: str | None = None,
        mode: Literal["sandbox", "live"] = "sandbox",
        api_url: str | None = None,
        access_token: str | None = None,
        timeout: float = 30.0,
    ) -> None:
        super().__init__(gateway_url, access_token=access_token, timeout=timeout)
        api_key = api_key or token
        self._require_credentials("steadymd", api_key=api_key or "")
        self._creds: dict[str, JsonValue] = {"api_key": api_key, "mode": mode}
        if api_url:
            self._creds["api_url"] = api_url

    def create_patient(self, request: SteadyMDCreatePatientRequest) -> SteadyMDCreatePatientResponse:
        request = request.request
        body = self._merge_request(self._creds, request)
        raw = self._post_raw(self._make_path(_SLUG, "create-patient"), body)
        return SteadyMDCreatePatientResponse.from_dict(raw)

    def get_patient(self, request: SteadyMDGetPatientRequest) -> SteadyMDGetPatientResponse:
        request = request.request
        body = self._merge_request(self._creds, request)
        raw = self._post_raw(self._make_path(_SLUG, "get-patient"), body)
        return SteadyMDGetPatientResponse.from_dict(raw)

    def create_episode(self, request: SteadyMDCreateEpisodeRequest) -> SteadyMDCreateEpisodeResponse:
        request = request.request
        body = self._merge_request(self._creds, request)
        raw = self._post_raw(self._make_path(_SLUG, "create-episode"), body)
        return SteadyMDCreateEpisodeResponse.from_dict(raw)

    def get_episode(self, request: SteadyMDGetEpisodeRequest) -> SteadyMDGetEpisodeResponse:
        request = request.request
        body = self._merge_request(self._creds, request)
        raw = self._post_raw(self._make_path(_SLUG, "get-episode"), body)
        return SteadyMDGetEpisodeResponse.from_dict(raw)

    def update_episode(self, request: SteadyMDUpdateEpisodeRequest) -> SteadyMDUpdateEpisodeResponse:
        request = request.request
        body = self._merge_request(self._creds, request)
        raw = self._post_raw(self._make_path(_SLUG, "update-episode"), body)
        return SteadyMDUpdateEpisodeResponse.from_dict(raw)

    def patch_episode(self, request: SteadyMDPatchEpisodeRequest) -> SteadyMDPatchEpisodeResponse:
        request = request.request
        body = self._merge_request(self._creds, request)
        raw = self._post_raw(self._make_path(_SLUG, "patch-episode"), body)
        return SteadyMDPatchEpisodeResponse.from_dict(raw)

    def get_episode_signed_documents(
        self, request: SteadyMDGetEpisodeSignedDocumentsRequest
    ) -> SteadyMDGetEpisodeSignedDocumentsResponse:
        request = request.request
        body = self._merge_request(self._creds, request)
        raw = self._post_raw(self._make_path(_SLUG, "get-episode-signed-documents"), body)
        return SteadyMDGetEpisodeSignedDocumentsResponse.from_dict(raw)

    def create_episode_lab_requisition(
        self, request: SteadyMDCreateEpisodeLabRequisitionRequest
    ) -> SteadyMDCreateEpisodeLabRequisitionResponse:
        request = request.request
        body = self._merge_request(self._creds, request)
        raw = self._post_raw(self._make_path(_SLUG, "create-episode-lab-requisition"), body)
        return SteadyMDCreateEpisodeLabRequisitionResponse.from_dict(raw)

    def get_episode_lab_requisition(
        self, request: SteadyMDGetEpisodeLabRequisitionRequest
    ) -> SteadyMDGetEpisodeLabRequisitionResponse:
        request = request.request
        body = self._merge_request(self._creds, request)
        raw = self._post_raw(self._make_path(_SLUG, "get-episode-lab-requisition"), body)
        return SteadyMDGetEpisodeLabRequisitionResponse.from_dict(raw)

    def list_consults(self, request: SteadyMDListConsultsRequest) -> SteadyMDListConsultsResponse:
        request = request.request
        body = self._merge_request(self._creds, request)
        raw = self._post_raw(self._make_path(_SLUG, "list-consults"), body)
        return SteadyMDListConsultsResponse.from_dict(raw)

    def create_consult(self, request: SteadyMDCreateConsultRequest) -> SteadyMDCreateConsultResponse:
        request = request.request
        body = self._merge_request(self._creds, request)
        raw = self._post_raw(self._make_path(_SLUG, "create-consult"), body)
        return SteadyMDCreateConsultResponse.from_dict(raw)

    def get_consult(self, request: SteadyMDGetConsultRequest) -> SteadyMDGetConsultResponse:
        request = request.request
        body = self._merge_request(self._creds, request)
        raw = self._post_raw(self._make_path(_SLUG, "get-consult"), body)
        return SteadyMDGetConsultResponse.from_dict(raw)

    def send_consult_message(self, request: SteadyMDSendConsultMessageRequest) -> SteadyMDSendConsultMessageResponse:
        request = request.request
        body = self._merge_request(self._creds, request)
        raw = self._post_raw(self._make_path(_SLUG, "send-consult-message"), body)
        return SteadyMDSendConsultMessageResponse.from_dict(raw)

    def get_consult_patient_ui(
        self, request: SteadyMDGetConsultPatientUiRequest
    ) -> SteadyMDGetConsultPatientUiResponse:
        request = request.request
        body = self._merge_request(self._creds, request)
        raw = self._post_raw(self._make_path(_SLUG, "get-consult-patient-ui"), body)
        return SteadyMDGetConsultPatientUiResponse.from_dict(raw)

    def schedule_consult_appointment(
        self, request: SteadyMDScheduleConsultAppointmentRequest
    ) -> SteadyMDScheduleConsultAppointmentResponse:
        request = request.request
        body = self._merge_request(self._creds, request)
        raw = self._post_raw(self._make_path(_SLUG, "schedule-consult-appointment"), body)
        return SteadyMDScheduleConsultAppointmentResponse.from_dict(raw)

    def get_consult_availability(
        self, request: SteadyMDGetConsultAvailabilityRequest
    ) -> SteadyMDGetConsultAvailabilityResponse:
        request = request.request
        body = self._merge_request(self._creds, request)
        raw = self._post_raw(self._make_path(_SLUG, "get-consult-availability"), body)
        return SteadyMDGetConsultAvailabilityResponse.from_dict(raw)

    def update_consult_status(self, request: SteadyMDUpdateConsultStatusRequest) -> SteadyMDUpdateConsultStatusResponse:
        request = request.request
        body = self._merge_request(self._creds, request)
        raw = self._post_raw(self._make_path(_SLUG, "update-consult-status"), body)
        return SteadyMDUpdateConsultStatusResponse.from_dict(raw)

    def create_consult_issue(self, request: SteadyMDCreateConsultIssueRequest) -> SteadyMDCreateConsultIssueResponse:
        request = request.request
        body = self._merge_request(self._creds, request)
        raw = self._post_raw(self._make_path(_SLUG, "create-consult-issue"), body)
        return SteadyMDCreateConsultIssueResponse.from_dict(raw)

    def list_programs(self, request: SteadyMDListProgramsRequest) -> SteadyMDListProgramsResponse:
        request = request.request
        body = self._merge_request(self._creds, request)
        raw = self._post_raw(self._make_path(_SLUG, "list-programs"), body)
        return SteadyMDListProgramsResponse.from_dict(raw)

    def get_program(self, request: SteadyMDGetProgramRequest) -> SteadyMDGetProgramResponse:
        request = request.request
        body = self._merge_request(self._creds, request)
        raw = self._post_raw(self._make_path(_SLUG, "get-program"), body)
        return SteadyMDGetProgramResponse.from_dict(raw)

    def get_program_appointments(
        self, request: SteadyMDGetProgramAppointmentsRequest
    ) -> SteadyMDGetProgramAppointmentsResponse:
        request = request.request
        body = self._merge_request(self._creds, request)
        raw = self._post_raw(self._make_path(_SLUG, "get-program-appointments"), body)
        return SteadyMDGetProgramAppointmentsResponse.from_dict(raw)

    def list_program_clinicians(
        self, request: SteadyMDListProgramCliniciansRequest
    ) -> SteadyMDListProgramCliniciansResponse:
        request = request.request
        body = self._merge_request(self._creds, request)
        raw = self._post_raw(self._make_path(_SLUG, "list-program-clinicians"), body)
        return SteadyMDListProgramCliniciansResponse.from_dict(raw)

    def get_program_consult_options(
        self, request: SteadyMDGetProgramConsultOptionsRequest
    ) -> SteadyMDGetProgramConsultOptionsResponse:
        request = request.request
        body = self._merge_request(self._creds, request)
        raw = self._post_raw(self._make_path(_SLUG, "get-program-consult-options"), body)
        return SteadyMDGetProgramConsultOptionsResponse.from_dict(raw)

    def get_program_labs(self, request: SteadyMDGetProgramLabsRequest) -> SteadyMDGetProgramLabsResponse:
        request = request.request
        body = self._merge_request(self._creds, request)
        raw = self._post_raw(self._make_path(_SLUG, "get-program-labs"), body)
        return SteadyMDGetProgramLabsResponse.from_dict(raw)

    def list_intakes(self, request: SteadyMDListIntakesRequest) -> SteadyMDListIntakesResponse:
        request = request.request
        body = self._merge_request(self._creds, request)
        raw = self._post_raw(self._make_path(_SLUG, "list-intakes"), body)
        return SteadyMDListIntakesResponse.from_dict(raw)

    def create_intake(self, request: SteadyMDCreateIntakeRequest) -> SteadyMDCreateIntakeResponse:
        request = request.request
        body = self._merge_request(self._creds, request)
        raw = self._post_raw(self._make_path(_SLUG, "create-intake"), body)
        return SteadyMDCreateIntakeResponse.from_dict(raw)

    def get_intake(self, request: SteadyMDGetIntakeRequest) -> SteadyMDGetIntakeResponse:
        request = request.request
        body = self._merge_request(self._creds, request)
        raw = self._post_raw(self._make_path(_SLUG, "get-intake"), body)
        return SteadyMDGetIntakeResponse.from_dict(raw)

    def update_intake(self, request: SteadyMDUpdateIntakeRequest) -> SteadyMDUpdateIntakeResponse:
        request = request.request
        body = self._merge_request(self._creds, request)
        raw = self._post_raw(self._make_path(_SLUG, "update-intake"), body)
        return SteadyMDUpdateIntakeResponse.from_dict(raw)

    def add_allergy_intolerance(
        self, request: SteadyMDAddAllergyIntoleranceRequest
    ) -> SteadyMDAddAllergyIntoleranceResponse:
        request = request.request
        body = self._merge_request(self._creds, request)
        raw = self._post_raw(self._make_path(_SLUG, "add-allergy-intolerance"), body)
        return SteadyMDAddAllergyIntoleranceResponse.from_dict(raw)

    def list_lab_orders(self, request: SteadyMDListLabOrdersRequest) -> SteadyMDListLabOrdersResponse:
        request = request.request
        body = self._merge_request(self._creds, request)
        raw = self._post_raw(self._make_path(_SLUG, "list-lab-orders"), body)
        return SteadyMDListLabOrdersResponse.from_dict(raw)

    def create_lab_order(self, request: SteadyMDCreateLabOrderRequest) -> SteadyMDCreateLabOrderResponse:
        request = request.request
        body = self._merge_request(self._creds, request)
        raw = self._post_raw(self._make_path(_SLUG, "create-lab-order"), body)
        return SteadyMDCreateLabOrderResponse.from_dict(raw)

    def get_lab_order(self, request: SteadyMDGetLabOrderRequest) -> SteadyMDGetLabOrderResponse:
        request = request.request
        body = self._merge_request(self._creds, request)
        raw = self._post_raw(self._make_path(_SLUG, "get-lab-order"), body)
        return SteadyMDGetLabOrderResponse.from_dict(raw)

    def get_lab_order_pdf(self, request: SteadyMDGetLabOrderPdfRequest) -> SteadyMDGetLabOrderPdfResponse:
        request = request.request
        body = self._merge_request(self._creds, request)
        raw = self._post_raw(self._make_path(_SLUG, "get-lab-order-pdf"), body)
        return SteadyMDGetLabOrderPdfResponse.from_dict(raw)

    def list_lab_order_results(
        self, request: SteadyMDListLabOrderResultsRequest
    ) -> SteadyMDListLabOrderResultsResponse:
        request = request.request
        body = self._merge_request(self._creds, request)
        raw = self._post_raw(self._make_path(_SLUG, "list-lab-order-results"), body)
        return SteadyMDListLabOrderResultsResponse.from_dict(raw)

    def create_lab_order_result(
        self, request: SteadyMDCreateLabOrderResultRequest
    ) -> SteadyMDCreateLabOrderResultResponse:
        request = request.request
        body = self._merge_request(self._creds, request)
        raw = self._post_raw(self._make_path(_SLUG, "create-lab-order-result"), body)
        return SteadyMDCreateLabOrderResultResponse.from_dict(raw)

    def get_lab_order_result(self, request: SteadyMDGetLabOrderResultRequest) -> SteadyMDGetLabOrderResultResponse:
        request = request.request
        body = self._merge_request(self._creds, request)
        raw = self._post_raw(self._make_path(_SLUG, "get-lab-order-result"), body)
        return SteadyMDGetLabOrderResultResponse.from_dict(raw)

    def get_lab_result_pdf(self, request: SteadyMDGetLabResultPdfRequest) -> SteadyMDGetLabResultPdfResponse:
        request = request.request
        body = self._merge_request(self._creds, request)
        raw = self._post_raw(self._make_path(_SLUG, "get-lab-result-pdf"), body)
        return SteadyMDGetLabResultPdfResponse.from_dict(raw)

    def list_messages(self, request: SteadyMDListMessagesRequest) -> SteadyMDListMessagesResponse:
        request = request.request
        body = self._merge_request(self._creds, request)
        raw = self._post_raw(self._make_path(_SLUG, "list-messages"), body)
        return SteadyMDListMessagesResponse.from_dict(raw)

    def create_message(self, request: SteadyMDCreateMessageRequest) -> SteadyMDCreateMessageResponse:
        request = request.request
        body = self._merge_request(self._creds, request)
        raw = self._post_raw(self._make_path(_SLUG, "create-message"), body)
        return SteadyMDCreateMessageResponse.from_dict(raw)

    def get_message(self, request: SteadyMDGetMessageRequest) -> SteadyMDGetMessageResponse:
        request = request.request
        body = self._merge_request(self._creds, request)
        raw = self._post_raw(self._make_path(_SLUG, "get-message"), body)
        return SteadyMDGetMessageResponse.from_dict(raw)

    def claim_identity_verification(
        self, request: SteadyMDClaimIdentityVerificationRequest
    ) -> SteadyMDClaimIdentityVerificationResponse:
        request = request.request
        body = self._merge_request(self._creds, request)
        raw = self._post_raw(self._make_path(_SLUG, "claim-identity-verification"), body)
        return SteadyMDClaimIdentityVerificationResponse.from_dict(raw)

    def list_pharmacies(self, request: SteadyMDListPharmaciesRequest) -> SteadyMDListPharmaciesResponse:
        request = request.request
        body = self._merge_request(self._creds, request)
        raw = self._post_raw(self._make_path(_SLUG, "list-pharmacies"), body)
        return SteadyMDListPharmaciesResponse.from_dict(raw)

    def get_clinician(self, request: SteadyMDGetClinicianRequest) -> SteadyMDGetClinicianResponse:
        request = request.request
        body = self._merge_request(self._creds, request)
        raw = self._post_raw(self._make_path(_SLUG, "get-clinician"), body)
        return SteadyMDGetClinicianResponse.from_dict(raw)
