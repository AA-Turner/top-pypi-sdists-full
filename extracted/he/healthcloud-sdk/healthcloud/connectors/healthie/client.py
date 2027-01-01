from __future__ import annotations

from typing import Literal

from ...models.base import JsonValue
from ..base import ConnectorClient
from .generated_requests import (
    HealthieAcceptInsurancePlansRequest,
    HealthieAddDiagnosisRequest,
    HealthieAddPharmacyRequest,
    HealthieBulkApplyTagsRequest,
    HealthieBulkUpdateClientsRequest,
    HealthieBulkUpdateDiagnosesRequest,
    HealthieCloseConversationRequest,
    HealthieCompleteCcdaReconciliationRequest,
    HealthieCompleteCheckoutRequest,
    HealthieCopyFormRequest,
    HealthieCopyOfferingRequest,
    HealthieCreateApiKeyRequest,
    HealthieCreateAppointmentRequest,
    HealthieCreateAppointmentSettingRequest,
    HealthieCreateAppointmentTypeRequest,
    HealthieCreateAvailabilitiesBulkRequest,
    HealthieCreateAvailabilityRequest,
    HealthieCreateBillingItemRequest,
    HealthieCreateCarePlanRequest,
    HealthieCreateCms1500Request,
    HealthieCreateCompletedOnboardingItemRequest,
    HealthieCreateConversationRequest,
    HealthieCreateEntryRequest,
    HealthieCreateEpisodeOfCareRequest,
    HealthieCreateFamilyHistoryRequest,
    HealthieCreateFormAnswerGroupRequest,
    HealthieCreateFormCompletionRequestRequest,
    HealthieCreateFormRequest,
    HealthieCreateGoalRequest,
    HealthieCreateImmunizationRequest,
    HealthieCreateInsurancePaymentRequest,
    HealthieCreateInvoiceRequest,
    HealthieCreateLabOrderRequest,
    HealthieCreateLocationRequest,
    HealthieCreateMedicationRequest,
    HealthieCreateMetricEntryRequest,
    HealthieCreateNoteRequest,
    HealthieCreateOfferingRequest,
    HealthieCreateOnboardingFlowRequest,
    HealthieCreateOnboardingItemRequest,
    HealthieCreateOpenLoopFormRequest,
    HealthieCreateOrganizationMembershipRequest,
    HealthieCreatePatientRequest,
    HealthieCreatePersonalizationQuestionnaireRequest,
    HealthieCreateProgramRequest,
    HealthieCreateRupaOrderRequest,
    HealthieCreateSuperBillRequest,
    HealthieCreateTagRequest,
    HealthieCreateTaskRequest,
    HealthieCreateUserGroupRequest,
    HealthieDeleteApiKeyRequest,
    HealthieDeleteAppointmentRequest,
    HealthieDeleteAppointmentTypeRequest,
    HealthieDeleteAvailabilityRequest,
    HealthieDeleteBillingItemRequest,
    HealthieDeleteCarePlanRequest,
    HealthieDeleteCms1500Request,
    HealthieDeleteDocumentRequest,
    HealthieDeleteEntryRequest,
    HealthieDeleteEpisodeOfCareRequest,
    HealthieDeleteFamilyHistoryRequest,
    HealthieDeleteFormCompletionRequestRequest,
    HealthieDeleteFormRequest,
    HealthieDeleteGoalRequest,
    HealthieDeleteInvoiceRequest,
    HealthieDeleteManualInsurancePaymentRequest,
    HealthieDeleteMedicationRequest,
    HealthieDeleteOfferingRequest,
    HealthieDeleteOnboardingFlowRequest,
    HealthieDeleteOnboardingItemRequest,
    HealthieDeleteOrganizationMembershipRequest,
    HealthieDeleteProgramRequest,
    HealthieDeleteSuperBillRequest,
    HealthieDeleteTagRequest,
    HealthieDeleteTaskRequest,
    HealthieDeleteUserGroupRequest,
    HealthieEditAvailabilityRequest,
    HealthieFillLabResultReviewFormRequest,
    HealthieFindAndBookFirstAvailableSlotRequest,
    HealthieGetApiKeysRequest,
    HealthieGetAppointmentBookingWarningsRequest,
    HealthieGetAppointmentRequest,
    HealthieGetAppointmentSettingRequest,
    HealthieGetAppointmentsRequest,
    HealthieGetAppointmentTypeRequest,
    HealthieGetAppointmentTypesRequest,
    HealthieGetAvailabilitiesRequest,
    HealthieGetAvailabilityRequest,
    HealthieGetAvailableItemTypesRequest,
    HealthieGetAvailableSlotsForRangeRequest,
    HealthieGetBillingItemRequest,
    HealthieGetBillingItemsRequest,
    HealthieGetCarePlanRequest,
    HealthieGetCarePlansRequest,
    HealthieGetCms1500Request,
    HealthieGetCms1500sRequest,
    HealthieGetConversationMembershipsRequest,
    HealthieGetConversationRequest,
    HealthieGetCurrentUserIdRequest,
    HealthieGetCurrentUserRequest,
    HealthieGetDaysAvailableForRangeRequest,
    HealthieGetDietitianIdRequest,
    HealthieGetDocumentRequest,
    HealthieGetDocumentsRequest,
    HealthieGetEntriesRequest,
    HealthieGetEntryRequest,
    HealthieGetEpisodesOfCareRequest,
    HealthieGetFormAnswerGroupsRequest,
    HealthieGetFormCompletionRequestsRequest,
    HealthieGetFormRequest,
    HealthieGetFormsRequest,
    HealthieGetGoalHistoriesRequest,
    HealthieGetGoalRequest,
    HealthieGetGoalsRequest,
    HealthieGetInsurancePaymentsRequest,
    HealthieGetInsurancePlansRequest,
    HealthieGetInvoiceRequest,
    HealthieGetInvoicesRequest,
    HealthieGetLabOrderRequest,
    HealthieGetLabOrdersRequest,
    HealthieGetLabResultRequest,
    HealthieGetMedicationsRequest,
    HealthieGetMetricEntriesRequest,
    HealthieGetOfferingRequest,
    HealthieGetOfferingsRequest,
    HealthieGetOnboardingFlowRequest,
    HealthieGetOnboardingFlowsRequest,
    HealthieGetOnboardingItemRequest,
    HealthieGetOrganizationDetailedRequest,
    HealthieGetOrganizationRequest,
    HealthieGetPatientDefaultPharmacyRequest,
    HealthieGetPatientDiagnosesRequest,
    HealthieGetPatientDocumentsRequest,
    HealthieGetPatientEncounterRequest,
    HealthieGetPatientImmunizationsRequest,
    HealthieGetPatientJsonRequest,
    HealthieGetPatientNotesRequest,
    HealthieGetPatientProblemsRequest,
    HealthieGetPatientRequest,
    HealthieGetPharmacyRequest,
    HealthieGetProgramRequest,
    HealthieGetProgramsRequest,
    HealthieGetProviderRequest,
    HealthieGetReceivedFaxesRequest,
    HealthieGetReceivedFaxRequest,
    HealthieGetSentFaxesRequest,
    HealthieGetSentFaxRequest,
    HealthieGetSuperBillRequest,
    HealthieGetSuperBillsRequest,
    HealthieGetTagsRequest,
    HealthieGetTaskRequest,
    HealthieGetTasksRequest,
    HealthieGetUnassociatedCompletedOnboardingItemsRequest,
    HealthieGetUserGroupRequest,
    HealthieGetUserGroupsRequest,
    HealthieLinkEncountersToEpisodeRequest,
    HealthieListOrganizationMembersRequest,
    HealthieListPatientsRequest,
    HealthieMarkTasksAsSeenRequest,
    HealthieParseCcdaDocumentRequest,
    HealthieRemoveAcceptedInsurancePlanRequest,
    HealthieRemoveAppliedTagRequest,
    HealthieRemoveDiagnosisRequest,
    HealthieSearchPatientsRequest,
    HealthieSearchPharmaciesRequest,
    HealthieSendChatMessageRequest,
    HealthieSendFaxRequest,
    HealthieShareFormRequest,
    HealthieSignUpPatientRequest,
    HealthieStorePaymentCardRequest,
    HealthieUnlinkEncountersFromEpisodeRequest,
    HealthieUpdateAppointmentRequest,
    HealthieUpdateAppointmentSettingRequest,
    HealthieUpdateAppointmentTypeRequest,
    HealthieUpdateBillingItemRequest,
    HealthieUpdateCarePlanRequest,
    HealthieUpdateCms1500Request,
    HealthieUpdateConversationRequest,
    HealthieUpdateDiagnosisRequest,
    HealthieUpdateDocumentRequest,
    HealthieUpdateEntryRequest,
    HealthieUpdateEpisodeOfCareRequest,
    HealthieUpdateFamilyHistoryRequest,
    HealthieUpdateFormRequest,
    HealthieUpdateGoalRequest,
    HealthieUpdateImmunizationRequest,
    HealthieUpdateInsurancePaymentDepositStatusRequest,
    HealthieUpdateInvoiceRequest,
    HealthieUpdateLabOrderRequest,
    HealthieUpdateLocationRequest,
    HealthieUpdateManualInsurancePaymentRequest,
    HealthieUpdateMedicationRequest,
    HealthieUpdateOfferingRequest,
    HealthieUpdateOnboardingFlowRequest,
    HealthieUpdateOnboardingItemRequest,
    HealthieUpdateOrganizationMembershipRequest,
    HealthieUpdatePatientInsuranceBillingRequest,
    HealthieUpdatePatientRequest,
    HealthieUpdateProgramRequest,
    HealthieUpdateSuperBillRequest,
    HealthieUpdateTagRequest,
    HealthieUpdateTaskRequest,
    HealthieUpdateUserGroupRequest,
    HealthieUpdateUserRequest,
)
from .models import (
    HealthieAcceptInsurancePlansResponse,
    HealthieAddDiagnosisResponse,
    HealthieAddPharmacyResponse,
    HealthieBulkApplyTagsResponse,
    HealthieBulkUpdateClientsResponse,
    HealthieBulkUpdateDiagnosesResponse,
    HealthieCloseConversationResponse,
    HealthieCompleteCcdaReconciliationResponse,
    HealthieCompleteCheckoutResponse,
    HealthieCopyFormResponse,
    HealthieCopyOfferingResponse,
    HealthieCreateApiKeyResponse,
    HealthieCreateAppointmentResponse,
    HealthieCreateAppointmentSettingResponse,
    HealthieCreateAppointmentTypeResponse,
    HealthieCreateAvailabilitiesBulkResponse,
    HealthieCreateAvailabilityResponse,
    HealthieCreateBillingItemResponse,
    HealthieCreateCarePlanResponse,
    HealthieCreateCms1500Response,
    HealthieCreateCompletedOnboardingItemResponse,
    HealthieCreateConversationResponse,
    HealthieCreateEntryResponse,
    HealthieCreateEpisodeOfCareResponse,
    HealthieCreateFamilyHistoryResponse,
    HealthieCreateFormAnswerGroupResponse,
    HealthieCreateFormCompletionRequestResponse,
    HealthieCreateFormResponse,
    HealthieCreateGoalResponse,
    HealthieCreateImmunizationResponse,
    HealthieCreateInsurancePaymentResponse,
    HealthieCreateInvoiceResponse,
    HealthieCreateLabOrderResponse,
    HealthieCreateLocationResponse,
    HealthieCreateMedicationResponse,
    HealthieCreateMetricEntryResponse,
    HealthieCreateNoteResponse,
    HealthieCreateOfferingResponse,
    HealthieCreateOnboardingFlowResponse,
    HealthieCreateOnboardingItemResponse,
    HealthieCreateOpenLoopFormResponse,
    HealthieCreateOrganizationMembershipResponse,
    HealthieCreatePatientResponse,
    HealthieCreatePersonalizationQuestionnaireResponse,
    HealthieCreateProgramResponse,
    HealthieCreateRupaOrderResponse,
    HealthieCreateSuperBillResponse,
    HealthieCreateTagResponse,
    HealthieCreateTaskResponse,
    HealthieCreateUserGroupResponse,
    HealthieDeleteApiKeyResponse,
    HealthieDeleteAppointmentResponse,
    HealthieDeleteAppointmentTypeResponse,
    HealthieDeleteAvailabilityResponse,
    HealthieDeleteBillingItemResponse,
    HealthieDeleteCarePlanResponse,
    HealthieDeleteCms1500Response,
    HealthieDeleteDocumentResponse,
    HealthieDeleteEntryResponse,
    HealthieDeleteEpisodeOfCareResponse,
    HealthieDeleteFamilyHistoryResponse,
    HealthieDeleteFormCompletionRequestResponse,
    HealthieDeleteFormResponse,
    HealthieDeleteGoalResponse,
    HealthieDeleteInvoiceResponse,
    HealthieDeleteManualInsurancePaymentResponse,
    HealthieDeleteMedicationResponse,
    HealthieDeleteOfferingResponse,
    HealthieDeleteOnboardingFlowResponse,
    HealthieDeleteOnboardingItemResponse,
    HealthieDeleteOrganizationMembershipResponse,
    HealthieDeleteProgramResponse,
    HealthieDeleteSuperBillResponse,
    HealthieDeleteTagResponse,
    HealthieDeleteTaskResponse,
    HealthieDeleteUserGroupResponse,
    HealthieEditAvailabilityResponse,
    HealthieFillLabResultReviewFormResponse,
    HealthieFindAndBookFirstAvailableSlotResponse,
    HealthieGetApiKeysResponse,
    HealthieGetAppointmentBookingWarningsResponse,
    HealthieGetAppointmentResponse,
    HealthieGetAppointmentSettingResponse,
    HealthieGetAppointmentsResponse,
    HealthieGetAppointmentTypeResponse,
    HealthieGetAppointmentTypesResponse,
    HealthieGetAvailabilitiesResponse,
    HealthieGetAvailabilityResponse,
    HealthieGetAvailableItemTypesResponse,
    HealthieGetAvailableSlotsForRangeResponse,
    HealthieGetBillingItemResponse,
    HealthieGetBillingItemsResponse,
    HealthieGetCarePlanResponse,
    HealthieGetCarePlansResponse,
    HealthieGetCms1500Response,
    HealthieGetCms1500sResponse,
    HealthieGetConversationMembershipsResponse,
    HealthieGetConversationResponse,
    HealthieGetCurrentUserIdResponse,
    HealthieGetCurrentUserResponse,
    HealthieGetDaysAvailableForRangeResponse,
    HealthieGetDietitianIdResponse,
    HealthieGetDocumentResponse,
    HealthieGetDocumentsResponse,
    HealthieGetEntriesResponse,
    HealthieGetEntryResponse,
    HealthieGetEpisodesOfCareResponse,
    HealthieGetFormAnswerGroupsResponse,
    HealthieGetFormCompletionRequestsResponse,
    HealthieGetFormResponse,
    HealthieGetFormsResponse,
    HealthieGetGoalHistoriesResponse,
    HealthieGetGoalResponse,
    HealthieGetGoalsResponse,
    HealthieGetInsurancePaymentsResponse,
    HealthieGetInsurancePlansResponse,
    HealthieGetInvoiceResponse,
    HealthieGetInvoicesResponse,
    HealthieGetLabOrderResponse,
    HealthieGetLabOrdersResponse,
    HealthieGetLabResultResponse,
    HealthieGetMedicationsResponse,
    HealthieGetMetricEntriesResponse,
    HealthieGetOfferingResponse,
    HealthieGetOfferingsResponse,
    HealthieGetOnboardingFlowResponse,
    HealthieGetOnboardingFlowsResponse,
    HealthieGetOnboardingItemResponse,
    HealthieGetOrganizationDetailedResponse,
    HealthieGetOrganizationMembersResponse,
    HealthieGetOrganizationResponse,
    HealthieGetPatientDefaultPharmacyResponse,
    HealthieGetPatientDiagnosesResponse,
    HealthieGetPatientDocumentsResponse,
    HealthieGetPatientEncounterResponse,
    HealthieGetPatientImmunizationsResponse,
    HealthieGetPatientJsonResponse,
    HealthieGetPatientNotesResponse,
    HealthieGetPatientProblemsResponse,
    HealthieGetPatientResponse,
    HealthieGetPharmacyResponse,
    HealthieGetProgramResponse,
    HealthieGetProgramsResponse,
    HealthieGetProviderResponse,
    HealthieGetReceivedFaxesResponse,
    HealthieGetReceivedFaxResponse,
    HealthieGetSentFaxesResponse,
    HealthieGetSentFaxResponse,
    HealthieGetSuperBillResponse,
    HealthieGetSuperBillsResponse,
    HealthieGetTagsResponse,
    HealthieGetTaskResponse,
    HealthieGetTasksResponse,
    HealthieGetUnassociatedCompletedOnboardingItemsResponse,
    HealthieGetUserGroupResponse,
    HealthieGetUserGroupsResponse,
    HealthieLinkEncountersToEpisodeResponse,
    HealthieListOrganizationMembersResponse,
    HealthieListPatientsResponse,
    HealthieMarkTasksAsSeenResponse,
    HealthieParseCcdaDocumentResponse,
    HealthieRemoveAcceptedInsurancePlanResponse,
    HealthieRemoveAppliedTagResponse,
    HealthieRemoveDiagnosisResponse,
    HealthieSearchPatientsResponse,
    HealthieSearchPharmaciesResponse,
    HealthieSendChatMessageResponse,
    HealthieSendFaxResponse,
    HealthieShareFormResponse,
    HealthieSignUpPatientResponse,
    HealthieStorePaymentCardResponse,
    HealthieUnlinkEncountersFromEpisodeResponse,
    HealthieUpdateAppointmentResponse,
    HealthieUpdateAppointmentSettingResponse,
    HealthieUpdateAppointmentTypeResponse,
    HealthieUpdateBillingItemResponse,
    HealthieUpdateCarePlanResponse,
    HealthieUpdateCms1500Response,
    HealthieUpdateConversationResponse,
    HealthieUpdateDiagnosisResponse,
    HealthieUpdateDocumentResponse,
    HealthieUpdateEntryResponse,
    HealthieUpdateEpisodeOfCareResponse,
    HealthieUpdateFamilyHistoryResponse,
    HealthieUpdateFormResponse,
    HealthieUpdateGoalResponse,
    HealthieUpdateImmunizationResponse,
    HealthieUpdateInsurancePaymentDepositStatusResponse,
    HealthieUpdateInvoiceResponse,
    HealthieUpdateLabOrderResponse,
    HealthieUpdateLocationResponse,
    HealthieUpdateManualInsurancePaymentResponse,
    HealthieUpdateMedicationResponse,
    HealthieUpdateOfferingResponse,
    HealthieUpdateOnboardingFlowResponse,
    HealthieUpdateOnboardingItemResponse,
    HealthieUpdateOrganizationMembershipResponse,
    HealthieUpdatePatientInsuranceBillingResponse,
    HealthieUpdatePatientResponse,
    HealthieUpdateProgramResponse,
    HealthieUpdateSuperBillResponse,
    HealthieUpdateTagResponse,
    HealthieUpdateTaskResponse,
    HealthieUpdateUserGroupResponse,
    HealthieUpdateUserResponse,
)

#: Slug used in every gateway path for this connector.
_SLUG = "healthie"


class HealthieClient(ConnectorClient):
    """SDK client for the Healthie connector."""

    def __init__(
        self,
        gateway_url: str,
        *,
        secret_key: str,
        mode: Literal["sandbox", "live"] = "sandbox",
        shard_id: str | None = None,
        access_token: str | None = None,
        timeout: float = 30.0,
    ) -> None:
        super().__init__(gateway_url, access_token=access_token, timeout=timeout)
        self._require_credentials("healthie", secret_key=secret_key)
        self._creds: dict[str, JsonValue] = {"secret_key": secret_key, "mode": mode}
        if shard_id:
            self._creds["shard_id"] = shard_id

    def create_api_key(self, request: HealthieCreateApiKeyRequest) -> HealthieCreateApiKeyResponse:
        user_id = request.user_id
        name = request.name
        auth_context = request.auth_context
        body = self._merge(self._creds, {"user_id": user_id, "name": name, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "create-api-key"), body)
        return HealthieCreateApiKeyResponse.from_dict(raw)

    def delete_api_key(self, request: HealthieDeleteApiKeyRequest) -> HealthieDeleteApiKeyResponse:
        api_key_id = request.api_key_id
        auth_context = request.auth_context
        body = self._merge(self._creds, {"api_key_id": api_key_id, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "delete-api-key"), body)
        return HealthieDeleteApiKeyResponse.from_dict(raw)

    def get_api_keys(self, request: HealthieGetApiKeysRequest) -> HealthieGetApiKeysResponse:
        user_id = request.user_id
        auth_context = request.auth_context
        body = self._merge(self._creds, {"user_id": user_id, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "get-api-keys"), body)
        return HealthieGetApiKeysResponse.from_dict(raw)

    def get_current_user_id(self, request: HealthieGetCurrentUserIdRequest) -> HealthieGetCurrentUserIdResponse:
        auth_context = request.auth_context
        body = self._merge(self._creds, {"auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "get-current-user-id"), body)
        return HealthieGetCurrentUserIdResponse.from_dict(raw)

    def get_current_user(self, request: HealthieGetCurrentUserRequest) -> HealthieGetCurrentUserResponse:
        auth_context = request.auth_context
        body = self._merge(self._creds, {"auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "get-current-user"), body)
        return HealthieGetCurrentUserResponse.from_dict(raw)

    def create_patient(self, request: HealthieCreatePatientRequest) -> HealthieCreatePatientResponse:
        input = request.input
        healthie_context = request.healthie_context
        body = self._merge(self._creds, {"input": input, "healthie_context": healthie_context})
        raw = self._post_raw(self._make_path(_SLUG, "create-patient"), body)
        return HealthieCreatePatientResponse.from_dict(raw)

    def update_patient(self, request: HealthieUpdatePatientRequest) -> HealthieUpdatePatientResponse:
        input = request.input
        healthie_context = request.healthie_context
        body = self._merge(self._creds, {"input": input, "healthie_context": healthie_context})
        raw = self._post_raw(self._make_path(_SLUG, "update-patient"), body)
        return HealthieUpdatePatientResponse.from_dict(raw)

    def search_patients(self, request: HealthieSearchPatientsRequest) -> HealthieSearchPatientsResponse:
        keywords = request.keywords
        body = self._merge(self._creds, {"keywords": keywords})
        raw = self._post_raw(self._make_path(_SLUG, "search-patients"), body)
        return HealthieSearchPatientsResponse.from_dict(raw)

    def get_patient(self, request: HealthieGetPatientRequest) -> HealthieGetPatientResponse:
        patient_id = request.patient_id
        body = self._merge(self._creds, {"patient_id": patient_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-patient"), body)
        return HealthieGetPatientResponse.from_dict(raw)

    def get_patient_json(self, request: HealthieGetPatientJsonRequest) -> HealthieGetPatientJsonResponse:
        patient_id = request.patient_id
        body = self._merge(self._creds, {"patient_id": patient_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-patient-json"), body)
        return HealthieGetPatientJsonResponse.from_dict(raw)

    def sign_up_patient(self, request: HealthieSignUpPatientRequest) -> HealthieSignUpPatientResponse:
        input = request.input
        auth_context = request.auth_context
        body = self._merge(self._creds, {"input": input, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "sign-up-patient"), body)
        return HealthieSignUpPatientResponse.from_dict(raw)

    def bulk_update_clients(self, request: HealthieBulkUpdateClientsRequest) -> HealthieBulkUpdateClientsResponse:
        input = request.input
        auth_context = request.auth_context
        body = self._merge(self._creds, {"input": input, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "bulk-update-clients"), body)
        return HealthieBulkUpdateClientsResponse.from_dict(raw)

    def update_user(self, request: HealthieUpdateUserRequest) -> HealthieUpdateUserResponse:
        input = request.input
        auth_context = request.auth_context
        body = self._merge(self._creds, {"input": input, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "update-user"), body)
        return HealthieUpdateUserResponse.from_dict(raw)

    def list_patients(self, request: HealthieListPatientsRequest) -> HealthieListPatientsResponse:
        keywords = request.keywords
        sort_by = request.sort_by
        active_status = request.active_status
        group_id = request.group_id
        provider_id = request.provider_id
        conversation_id = request.conversation_id
        show_all_by_default = request.show_all_by_default
        should_paginate = request.should_paginate
        limited_to_provider = request.limited_to_provider
        offset = request.offset
        auth_context = request.auth_context
        body = self._merge(
            self._creds,
            {
                "keywords": keywords,
                "sort_by": sort_by,
                "active_status": active_status,
                "group_id": group_id,
                "provider_id": provider_id,
                "conversation_id": conversation_id,
                "show_all_by_default": show_all_by_default,
                "should_paginate": should_paginate,
                "limited_to_provider": limited_to_provider,
                "offset": offset,
                "auth_context": auth_context,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "list-patients"), body)
        return HealthieListPatientsResponse.from_dict(raw)

    def create_location(self, request: HealthieCreateLocationRequest) -> HealthieCreateLocationResponse:
        input = request.input
        auth_context = request.auth_context
        body = self._merge(self._creds, {"input": input, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "create-location"), body)
        return HealthieCreateLocationResponse.from_dict(raw)

    def update_location(self, request: HealthieUpdateLocationRequest) -> HealthieUpdateLocationResponse:
        input = request.input
        location_id = request.location_id
        auth_context = request.auth_context
        body = self._merge(self._creds, {"input": input, "location_id": location_id, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "update-location"), body)
        return HealthieUpdateLocationResponse.from_dict(raw)

    def get_appointment_type(self, request: HealthieGetAppointmentTypeRequest) -> HealthieGetAppointmentTypeResponse:
        id = request.id
        auth_context = request.auth_context
        body = self._merge(self._creds, {"id": id, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "get-appointment-type"), body)
        return HealthieGetAppointmentTypeResponse.from_dict(raw)

    def get_appointment_types(self, request: HealthieGetAppointmentTypesRequest) -> HealthieGetAppointmentTypesResponse:
        keywords = request.keywords
        provider_id = request.provider_id
        clients_can_book = request.clients_can_book
        appointment_type_ids = request.appointment_type_ids
        show_group = request.show_group
        with_deleted_appt_types = request.with_deleted_appt_types
        should_paginate = request.should_paginate
        offset = request.offset
        page_size = request.page_size
        auth_context = request.auth_context
        body = self._merge(
            self._creds,
            {
                "keywords": keywords,
                "provider_id": provider_id,
                "clients_can_book": clients_can_book,
                "appointment_type_ids": appointment_type_ids,
                "show_group": show_group,
                "with_deleted_appt_types": with_deleted_appt_types,
                "should_paginate": should_paginate,
                "offset": offset,
                "page_size": page_size,
                "auth_context": auth_context,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-appointment-types"), body)
        return HealthieGetAppointmentTypesResponse.from_dict(raw)

    def create_appointment_type(
        self, request: HealthieCreateAppointmentTypeRequest
    ) -> HealthieCreateAppointmentTypeResponse:
        input = request.input
        auth_context = request.auth_context
        body = self._merge(self._creds, {"input": input, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "create-appointment-type"), body)
        return HealthieCreateAppointmentTypeResponse.from_dict(raw)

    def update_appointment_type(
        self, request: HealthieUpdateAppointmentTypeRequest
    ) -> HealthieUpdateAppointmentTypeResponse:
        input = request.input
        auth_context = request.auth_context
        body = self._merge(self._creds, {"input": input, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "update-appointment-type"), body)
        return HealthieUpdateAppointmentTypeResponse.from_dict(raw)

    def delete_appointment_type(
        self, request: HealthieDeleteAppointmentTypeRequest
    ) -> HealthieDeleteAppointmentTypeResponse:
        id = request.id
        auth_context = request.auth_context
        body = self._merge(self._creds, {"id": id, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "delete-appointment-type"), body)
        return HealthieDeleteAppointmentTypeResponse.from_dict(raw)

    def get_appointment_setting(
        self, request: HealthieGetAppointmentSettingRequest
    ) -> HealthieGetAppointmentSettingResponse:
        id = request.id
        provider_id = request.provider_id
        auth_context = request.auth_context
        body = self._merge(self._creds, {"id": id, "provider_id": provider_id, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "get-appointment-setting"), body)
        return HealthieGetAppointmentSettingResponse.from_dict(raw)

    def create_appointment_setting(
        self, request: HealthieCreateAppointmentSettingRequest
    ) -> HealthieCreateAppointmentSettingResponse:
        input = request.input
        auth_context = request.auth_context
        body = self._merge(self._creds, {"input": input, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "create-appointment-setting"), body)
        return HealthieCreateAppointmentSettingResponse.from_dict(raw)

    def update_appointment_setting(
        self, request: HealthieUpdateAppointmentSettingRequest
    ) -> HealthieUpdateAppointmentSettingResponse:
        input = request.input
        auth_context = request.auth_context
        body = self._merge(self._creds, {"input": input, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "update-appointment-setting"), body)
        return HealthieUpdateAppointmentSettingResponse.from_dict(raw)

    def get_appointment(self, request: HealthieGetAppointmentRequest) -> HealthieGetAppointmentResponse:
        appointment_id = request.appointment_id
        include_deleted = request.include_deleted
        auth_context = request.auth_context
        body = self._merge(
            self._creds,
            {"appointment_id": appointment_id, "include_deleted": include_deleted, "auth_context": auth_context},
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-appointment"), body)
        return HealthieGetAppointmentResponse.from_dict(raw)

    def get_appointments(self, request: HealthieGetAppointmentsRequest) -> HealthieGetAppointmentsResponse:
        user_id = request.user_id
        filter = request.filter
        order_by = request.order_by
        is_active = request.is_active
        with_all_statuses = request.with_all_statuses
        is_org = request.is_org
        should_paginate = request.should_paginate
        offset = request.offset
        auth_context = request.auth_context
        body = self._merge(
            self._creds,
            {
                "user_id": user_id,
                "filter": filter,
                "order_by": order_by,
                "is_active": is_active,
                "with_all_statuses": with_all_statuses,
                "is_org": is_org,
                "should_paginate": should_paginate,
                "offset": offset,
                "auth_context": auth_context,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-appointments"), body)
        return HealthieGetAppointmentsResponse.from_dict(raw)

    def create_appointment(self, request: HealthieCreateAppointmentRequest) -> HealthieCreateAppointmentResponse:
        input = request.input
        auth_context = request.auth_context
        body = self._merge(self._creds, {"input": input, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "create-appointment"), body)
        return HealthieCreateAppointmentResponse.from_dict(raw)

    def update_appointment(self, request: HealthieUpdateAppointmentRequest) -> HealthieUpdateAppointmentResponse:
        input = request.input
        auth_context = request.auth_context
        body = self._merge(self._creds, {"input": input, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "update-appointment"), body)
        return HealthieUpdateAppointmentResponse.from_dict(raw)

    def delete_appointment(self, request: HealthieDeleteAppointmentRequest) -> HealthieDeleteAppointmentResponse:
        appointment_id = request.appointment_id
        delete_recurring = request.delete_recurring
        auth_context = request.auth_context
        body = self._merge(
            self._creds,
            {"appointment_id": appointment_id, "delete_recurring": delete_recurring, "auth_context": auth_context},
        )
        raw = self._post_raw(self._make_path(_SLUG, "delete-appointment"), body)
        return HealthieDeleteAppointmentResponse.from_dict(raw)

    def get_appointment_booking_warnings(
        self, request: HealthieGetAppointmentBookingWarningsRequest
    ) -> HealthieGetAppointmentBookingWarningsResponse:
        appointment_type_id = request.appointment_type_id
        provider_id = request.provider_id
        date = request.date
        time = request.time
        timezone = request.timezone
        length_in_minutes = request.length_in_minutes
        attendee_ids = request.attendee_ids
        additional_provider_ids = request.additional_provider_ids
        recurring_appt_id = request.recurring_appt_id
        current_appt_id = request.current_appt_id
        is_repeating = request.is_repeating
        repeat_interval = request.repeat_interval
        repeat_times = request.repeat_times
        auth_context = request.auth_context
        body = self._merge(
            self._creds,
            {
                "appointment_type_id": appointment_type_id,
                "provider_id": provider_id,
                "date": date,
                "time": time,
                "timezone": timezone,
                "length_in_minutes": length_in_minutes,
                "attendee_ids": attendee_ids,
                "additional_provider_ids": additional_provider_ids,
                "recurring_appt_id": recurring_appt_id,
                "current_appt_id": current_appt_id,
                "is_repeating": is_repeating,
                "repeat_interval": repeat_interval,
                "repeat_times": repeat_times,
                "auth_context": auth_context,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-appointment-booking-warnings"), body)
        return HealthieGetAppointmentBookingWarningsResponse.from_dict(raw)

    def get_availabilities(self, request: HealthieGetAvailabilitiesRequest) -> HealthieGetAvailabilitiesResponse:
        one_time = request.one_time
        is_repeating = request.is_repeating
        start_date = request.start_date
        end_date = request.end_date
        day_of_week = request.day_of_week
        show_availability = request.show_availability
        include_repeating = request.include_repeating
        is_org = request.is_org
        provider_ids = request.provider_ids
        auth_context = request.auth_context
        body = self._merge(
            self._creds,
            {
                "one_time": one_time,
                "is_repeating": is_repeating,
                "start_date": start_date,
                "end_date": end_date,
                "day_of_week": day_of_week,
                "show_availability": show_availability,
                "include_repeating": include_repeating,
                "is_org": is_org,
                "provider_ids": provider_ids,
                "auth_context": auth_context,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-availabilities"), body)
        return HealthieGetAvailabilitiesResponse.from_dict(raw)

    def get_availability(self, request: HealthieGetAvailabilityRequest) -> HealthieGetAvailabilityResponse:
        id = request.id
        auth_context = request.auth_context
        body = self._merge(self._creds, {"id": id, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "get-availability"), body)
        return HealthieGetAvailabilityResponse.from_dict(raw)

    def create_availability(self, request: HealthieCreateAvailabilityRequest) -> HealthieCreateAvailabilityResponse:
        input = request.input
        auth_context = request.auth_context
        body = self._merge(self._creds, {"input": input, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "create-availability"), body)
        return HealthieCreateAvailabilityResponse.from_dict(raw)

    def create_availabilities_bulk(
        self, request: HealthieCreateAvailabilitiesBulkRequest
    ) -> HealthieCreateAvailabilitiesBulkResponse:
        inputs = request.inputs
        auth_context = request.auth_context
        body = self._merge(self._creds, {"inputs": inputs, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "create-availabilities-bulk"), body)
        return HealthieCreateAvailabilitiesBulkResponse.from_dict(raw)

    def edit_availability(self, request: HealthieEditAvailabilityRequest) -> HealthieEditAvailabilityResponse:
        input = request.input
        auth_context = request.auth_context
        body = self._merge(self._creds, {"input": input, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "edit-availability"), body)
        return HealthieEditAvailabilityResponse.from_dict(raw)

    def delete_availability(self, request: HealthieDeleteAvailabilityRequest) -> HealthieDeleteAvailabilityResponse:
        id = request.id
        auth_context = request.auth_context
        body = self._merge(self._creds, {"id": id, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "delete-availability"), body)
        return HealthieDeleteAvailabilityResponse.from_dict(raw)

    def get_days_available_for_range(
        self, request: HealthieGetDaysAvailableForRangeRequest
    ) -> HealthieGetDaysAvailableForRangeResponse:
        provider_id = request.provider_id
        appt_type_id = request.appt_type_id
        date_from_month = request.date_from_month
        start_date = request.start_date
        end_date = request.end_date
        timezone = request.timezone
        org_level = request.org_level
        provider_ids = request.provider_ids
        contact_type = request.contact_type
        appt_loc_id = request.appt_loc_id
        clients_can_join_waitlist = request.clients_can_join_waitlist
        appointment_to_reschedule_id = request.appointment_to_reschedule_id
        start_range_boundary = request.start_range_boundary
        end_range_boundary = request.end_range_boundary
        licensed_in_state = request.licensed_in_state
        tag_ids = request.tag_ids
        auth_context = request.auth_context
        body = self._merge(
            self._creds,
            {
                "provider_id": provider_id,
                "appt_type_id": appt_type_id,
                "date_from_month": date_from_month,
                "start_date": start_date,
                "end_date": end_date,
                "timezone": timezone,
                "org_level": org_level,
                "provider_ids": provider_ids,
                "contact_type": contact_type,
                "appt_loc_id": appt_loc_id,
                "clients_can_join_waitlist": clients_can_join_waitlist,
                "appointment_to_reschedule_id": appointment_to_reschedule_id,
                "start_range_boundary": start_range_boundary,
                "end_range_boundary": end_range_boundary,
                "licensed_in_state": licensed_in_state,
                "tag_ids": tag_ids,
                "auth_context": auth_context,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-days-available-for-range"), body)
        return HealthieGetDaysAvailableForRangeResponse.from_dict(raw)

    def get_available_slots_for_range(
        self, request: HealthieGetAvailableSlotsForRangeRequest
    ) -> HealthieGetAvailableSlotsForRangeResponse:
        provider_id = request.provider_id
        start_date = request.start_date
        end_date = request.end_date
        appt_type_id = request.appt_type_id
        appointment_type_id = request.appointment_type_id
        timezone = request.timezone
        org_level = request.org_level
        provider_ids = request.provider_ids
        contact_type = request.contact_type
        appt_loc_id = request.appt_loc_id
        clients_can_join_waitlist = request.clients_can_join_waitlist
        appointment_to_reschedule_id = request.appointment_to_reschedule_id
        start_range_boundary = request.start_range_boundary
        end_range_boundary = request.end_range_boundary
        licensed_in_state = request.licensed_in_state
        tag_ids = request.tag_ids
        auth_context = request.auth_context
        body = self._merge(
            self._creds,
            {
                "provider_id": provider_id,
                "start_date": start_date,
                "end_date": end_date,
                "appt_type_id": appt_type_id,
                "appointment_type_id": appointment_type_id,
                "timezone": timezone,
                "org_level": org_level,
                "provider_ids": provider_ids,
                "contact_type": contact_type,
                "appt_loc_id": appt_loc_id,
                "clients_can_join_waitlist": clients_can_join_waitlist,
                "appointment_to_reschedule_id": appointment_to_reschedule_id,
                "start_range_boundary": start_range_boundary,
                "end_range_boundary": end_range_boundary,
                "licensed_in_state": licensed_in_state,
                "tag_ids": tag_ids,
                "auth_context": auth_context,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-available-slots-for-range"), body)
        return HealthieGetAvailableSlotsForRangeResponse.from_dict(raw)

    def complete_checkout(self, request: HealthieCompleteCheckoutRequest) -> HealthieCompleteCheckoutResponse:
        input = request.input
        auth_context = request.auth_context
        body = self._merge(self._creds, {"input": input, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "complete-checkout"), body)
        return HealthieCompleteCheckoutResponse.from_dict(raw)

    def find_and_book_first_available_slot(
        self, request: HealthieFindAndBookFirstAvailableSlotRequest
    ) -> HealthieFindAndBookFirstAvailableSlotResponse:
        provider_id = request.provider_id
        appt_type_id = request.appt_type_id
        date = request.date
        contact_type = request.contact_type
        timezone = request.timezone
        first_name = request.first_name
        last_name = request.last_name
        email = request.email
        phone_number = request.phone_number
        user_id = request.user_id
        auth_context = request.auth_context
        body = self._merge(
            self._creds,
            {
                "provider_id": provider_id,
                "appt_type_id": appt_type_id,
                "date": date,
                "contact_type": contact_type,
                "timezone": timezone,
                "first_name": first_name,
                "last_name": last_name,
                "email": email,
                "phone_number": phone_number,
                "user_id": user_id,
                "auth_context": auth_context,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "find-and-book-first-available-slot"), body)
        return HealthieFindAndBookFirstAvailableSlotResponse.from_dict(raw)

    def get_billing_items(self, request: HealthieGetBillingItemsRequest) -> HealthieGetBillingItemsResponse:
        offset = request.offset
        keywords = request.keywords
        sort_by = request.sort_by
        state = request.state
        provider_id = request.provider_id
        offerings_only = request.offerings_only
        auth_context = request.auth_context
        body = self._merge(
            self._creds,
            {
                "offset": offset,
                "keywords": keywords,
                "sort_by": sort_by,
                "state": state,
                "provider_id": provider_id,
                "offerings_only": offerings_only,
                "auth_context": auth_context,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-billing-items"), body)
        return HealthieGetBillingItemsResponse.from_dict(raw)

    def get_billing_item(self, request: HealthieGetBillingItemRequest) -> HealthieGetBillingItemResponse:
        id = request.id
        auth_context = request.auth_context
        body = self._merge(self._creds, {"id": id, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "get-billing-item"), body)
        return HealthieGetBillingItemResponse.from_dict(raw)

    def create_billing_item(self, request: HealthieCreateBillingItemRequest) -> HealthieCreateBillingItemResponse:
        input = request.input
        auth_context = request.auth_context
        body = self._merge(self._creds, {"input": input, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "create-billing-item"), body)
        return HealthieCreateBillingItemResponse.from_dict(raw)

    def update_billing_item(self, request: HealthieUpdateBillingItemRequest) -> HealthieUpdateBillingItemResponse:
        input = request.input
        auth_context = request.auth_context
        body = self._merge(self._creds, {"input": input, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "update-billing-item"), body)
        return HealthieUpdateBillingItemResponse.from_dict(raw)

    def delete_billing_item(self, request: HealthieDeleteBillingItemRequest) -> HealthieDeleteBillingItemResponse:
        id = request.id
        auth_context = request.auth_context
        body = self._merge(self._creds, {"id": id, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "delete-billing-item"), body)
        return HealthieDeleteBillingItemResponse.from_dict(raw)

    def get_invoices(self, request: HealthieGetInvoicesRequest) -> HealthieGetInvoicesResponse:
        offset = request.offset
        keywords = request.keywords
        sort_by = request.sort_by
        only_unpaid = request.only_unpaid
        sender_id = request.sender_id
        status_filter = request.status_filter
        preview = request.preview
        auth_context = request.auth_context
        body = self._merge(
            self._creds,
            {
                "offset": offset,
                "keywords": keywords,
                "sort_by": sort_by,
                "only_unpaid": only_unpaid,
                "sender_id": sender_id,
                "status_filter": status_filter,
                "preview": preview,
                "auth_context": auth_context,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-invoices"), body)
        return HealthieGetInvoicesResponse.from_dict(raw)

    def get_invoice(self, request: HealthieGetInvoiceRequest) -> HealthieGetInvoiceResponse:
        id = request.id
        invoice_id = request.invoice_id
        uuid = request.uuid
        preview = request.preview
        auth_context = request.auth_context
        body = self._merge(
            self._creds,
            {"id": id, "invoice_id": invoice_id, "uuid": uuid, "preview": preview, "auth_context": auth_context},
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-invoice"), body)
        return HealthieGetInvoiceResponse.from_dict(raw)

    def create_invoice(self, request: HealthieCreateInvoiceRequest) -> HealthieCreateInvoiceResponse:
        input = request.input
        auth_context = request.auth_context
        body = self._merge(self._creds, {"input": input, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "create-invoice"), body)
        return HealthieCreateInvoiceResponse.from_dict(raw)

    def update_invoice(self, request: HealthieUpdateInvoiceRequest) -> HealthieUpdateInvoiceResponse:
        input = request.input
        auth_context = request.auth_context
        body = self._merge(self._creds, {"input": input, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "update-invoice"), body)
        return HealthieUpdateInvoiceResponse.from_dict(raw)

    def delete_invoice(self, request: HealthieDeleteInvoiceRequest) -> HealthieDeleteInvoiceResponse:
        id = request.id
        auth_context = request.auth_context
        body = self._merge(self._creds, {"id": id, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "delete-invoice"), body)
        return HealthieDeleteInvoiceResponse.from_dict(raw)

    def get_offering(self, request: HealthieGetOfferingRequest) -> HealthieGetOfferingResponse:
        id = request.id
        auth_context = request.auth_context
        body = self._merge(self._creds, {"id": id, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "get-offering"), body)
        return HealthieGetOfferingResponse.from_dict(raw)

    def get_offerings(self, request: HealthieGetOfferingsRequest) -> HealthieGetOfferingsResponse:
        offset = request.offset
        should_paginate = request.should_paginate
        keywords = request.keywords
        sort_by = request.sort_by
        provider_id = request.provider_id
        offering_id = request.offering_id
        offering_ids = request.offering_ids
        only_client_visible = request.only_client_visible
        status = request.status
        client_visibility = request.client_visibility
        offering_user_group_id = request.offering_user_group_id
        show_only_visible = request.show_only_visible
        auth_context = request.auth_context
        body = self._merge(
            self._creds,
            {
                "offset": offset,
                "should_paginate": should_paginate,
                "keywords": keywords,
                "sort_by": sort_by,
                "provider_id": provider_id,
                "offering_id": offering_id,
                "offering_ids": offering_ids,
                "only_client_visible": only_client_visible,
                "status": status,
                "client_visibility": client_visibility,
                "offering_user_group_id": offering_user_group_id,
                "show_only_visible": show_only_visible,
                "auth_context": auth_context,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-offerings"), body)
        return HealthieGetOfferingsResponse.from_dict(raw)

    def create_offering(self, request: HealthieCreateOfferingRequest) -> HealthieCreateOfferingResponse:
        input = request.input
        auth_context = request.auth_context
        body = self._merge(self._creds, {"input": input, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "create-offering"), body)
        return HealthieCreateOfferingResponse.from_dict(raw)

    def update_offering(self, request: HealthieUpdateOfferingRequest) -> HealthieUpdateOfferingResponse:
        input = request.input
        auth_context = request.auth_context
        body = self._merge(self._creds, {"input": input, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "update-offering"), body)
        return HealthieUpdateOfferingResponse.from_dict(raw)

    def copy_offering(self, request: HealthieCopyOfferingRequest) -> HealthieCopyOfferingResponse:
        id = request.id
        auth_context = request.auth_context
        body = self._merge(self._creds, {"id": id, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "copy-offering"), body)
        return HealthieCopyOfferingResponse.from_dict(raw)

    def delete_offering(self, request: HealthieDeleteOfferingRequest) -> HealthieDeleteOfferingResponse:
        id = request.id
        auth_context = request.auth_context
        body = self._merge(self._creds, {"id": id, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "delete-offering"), body)
        return HealthieDeleteOfferingResponse.from_dict(raw)

    def get_insurance_payments(
        self, request: HealthieGetInsurancePaymentsRequest
    ) -> HealthieGetInsurancePaymentsResponse:
        start_paid_date = request.start_paid_date
        end_paid_date = request.end_paid_date
        order_by = request.order_by
        keywords = request.keywords
        deposit_status = request.deposit_status
        payer = request.payer
        first = request.first
        after = request.after
        auth_context = request.auth_context
        body = self._merge(
            self._creds,
            {
                "start_paid_date": start_paid_date,
                "end_paid_date": end_paid_date,
                "order_by": order_by,
                "keywords": keywords,
                "deposit_status": deposit_status,
                "payer": payer,
                "first": first,
                "after": after,
                "auth_context": auth_context,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-insurance-payments"), body)
        return HealthieGetInsurancePaymentsResponse.from_dict(raw)

    def create_insurance_payment(
        self, request: HealthieCreateInsurancePaymentRequest
    ) -> HealthieCreateInsurancePaymentResponse:
        input = request.input
        auth_context = request.auth_context
        body = self._merge(self._creds, {"input": input, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "create-insurance-payment"), body)
        return HealthieCreateInsurancePaymentResponse.from_dict(raw)

    def update_manual_insurance_payment(
        self, request: HealthieUpdateManualInsurancePaymentRequest
    ) -> HealthieUpdateManualInsurancePaymentResponse:
        input = request.input
        auth_context = request.auth_context
        body = self._merge(self._creds, {"input": input, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "update-manual-insurance-payment"), body)
        return HealthieUpdateManualInsurancePaymentResponse.from_dict(raw)

    def update_insurance_payment_deposit_status(
        self, request: HealthieUpdateInsurancePaymentDepositStatusRequest
    ) -> HealthieUpdateInsurancePaymentDepositStatusResponse:
        payment_id = request.payment_id
        deposit_status = request.deposit_status
        auth_context = request.auth_context
        body = self._merge(
            self._creds, {"payment_id": payment_id, "deposit_status": deposit_status, "auth_context": auth_context}
        )
        raw = self._post_raw(self._make_path(_SLUG, "update-insurance-payment-deposit-status"), body)
        return HealthieUpdateInsurancePaymentDepositStatusResponse.from_dict(raw)

    def delete_manual_insurance_payment(
        self, request: HealthieDeleteManualInsurancePaymentRequest
    ) -> HealthieDeleteManualInsurancePaymentResponse:
        payment_id = request.payment_id
        auth_context = request.auth_context
        body = self._merge(self._creds, {"payment_id": payment_id, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "delete-manual-insurance-payment"), body)
        return HealthieDeleteManualInsurancePaymentResponse.from_dict(raw)

    def store_payment_card(self, request: HealthieStorePaymentCardRequest) -> HealthieStorePaymentCardResponse:
        input = request.input
        auth_context = request.auth_context
        body = self._merge(self._creds, {"input": input, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "store-payment-card"), body)
        return HealthieStorePaymentCardResponse.from_dict(raw)

    def get_insurance_plans(self, request: HealthieGetInsurancePlansRequest) -> HealthieGetInsurancePlansResponse:
        ids = request.ids
        keywords = request.keywords
        is_accepted = request.is_accepted
        sort_by = request.sort_by
        auth_context = request.auth_context
        body = self._merge(
            self._creds,
            {
                "ids": ids,
                "keywords": keywords,
                "is_accepted": is_accepted,
                "sort_by": sort_by,
                "auth_context": auth_context,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-insurance-plans"), body)
        return HealthieGetInsurancePlansResponse.from_dict(raw)

    def accept_insurance_plans(
        self, request: HealthieAcceptInsurancePlansRequest
    ) -> HealthieAcceptInsurancePlansResponse:
        insurance_plan_ids = request.insurance_plan_ids
        auth_context = request.auth_context
        body = self._merge(self._creds, {"insurance_plan_ids": insurance_plan_ids, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "accept-insurance-plans"), body)
        return HealthieAcceptInsurancePlansResponse.from_dict(raw)

    def remove_accepted_insurance_plan(
        self, request: HealthieRemoveAcceptedInsurancePlanRequest
    ) -> HealthieRemoveAcceptedInsurancePlanResponse:
        id = request.id
        auth_context = request.auth_context
        body = self._merge(self._creds, {"id": id, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "remove-accepted-insurance-plan"), body)
        return HealthieRemoveAcceptedInsurancePlanResponse.from_dict(raw)

    def get_super_bills(self, request: HealthieGetSuperBillsRequest) -> HealthieGetSuperBillsResponse:
        keywords = request.keywords
        sort_by = request.sort_by
        provider_id = request.provider_id
        client_id = request.client_id
        status = request.status
        auth_context = request.auth_context
        body = self._merge(
            self._creds,
            {
                "keywords": keywords,
                "sort_by": sort_by,
                "provider_id": provider_id,
                "client_id": client_id,
                "status": status,
                "auth_context": auth_context,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-super-bills"), body)
        return HealthieGetSuperBillsResponse.from_dict(raw)

    def get_super_bill(self, request: HealthieGetSuperBillRequest) -> HealthieGetSuperBillResponse:
        id = request.id
        auth_context = request.auth_context
        body = self._merge(self._creds, {"id": id, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "get-super-bill"), body)
        return HealthieGetSuperBillResponse.from_dict(raw)

    def create_super_bill(self, request: HealthieCreateSuperBillRequest) -> HealthieCreateSuperBillResponse:
        input = request.input
        auth_context = request.auth_context
        body = self._merge(self._creds, {"input": input, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "create-super-bill"), body)
        return HealthieCreateSuperBillResponse.from_dict(raw)

    def update_super_bill(self, request: HealthieUpdateSuperBillRequest) -> HealthieUpdateSuperBillResponse:
        input = request.input
        auth_context = request.auth_context
        body = self._merge(self._creds, {"input": input, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "update-super-bill"), body)
        return HealthieUpdateSuperBillResponse.from_dict(raw)

    def delete_super_bill(self, request: HealthieDeleteSuperBillRequest) -> HealthieDeleteSuperBillResponse:
        id = request.id
        auth_context = request.auth_context
        body = self._merge(self._creds, {"id": id, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "delete-super-bill"), body)
        return HealthieDeleteSuperBillResponse.from_dict(raw)

    def get_cms1500s(self, request: HealthieGetCms1500sRequest) -> HealthieGetCms1500sResponse:
        keywords = request.keywords
        sort_by = request.sort_by
        status = request.status
        client_id = request.client_id
        provider_id = request.provider_id
        auth_context = request.auth_context
        body = self._merge(
            self._creds,
            {
                "keywords": keywords,
                "sort_by": sort_by,
                "status": status,
                "client_id": client_id,
                "provider_id": provider_id,
                "auth_context": auth_context,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-cms1500s"), body)
        return HealthieGetCms1500sResponse.from_dict(raw)

    def get_cms1500(self, request: HealthieGetCms1500Request) -> HealthieGetCms1500Response:
        id = request.id
        auth_context = request.auth_context
        body = self._merge(self._creds, {"id": id, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "get-cms1500"), body)
        return HealthieGetCms1500Response.from_dict(raw)

    def create_cms1500(self, request: HealthieCreateCms1500Request) -> HealthieCreateCms1500Response:
        input = request.input
        auth_context = request.auth_context
        body = self._merge(self._creds, {"input": input, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "create-cms1500"), body)
        return HealthieCreateCms1500Response.from_dict(raw)

    def update_cms1500(self, request: HealthieUpdateCms1500Request) -> HealthieUpdateCms1500Response:
        input = request.input
        auth_context = request.auth_context
        body = self._merge(self._creds, {"input": input, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "update-cms1500"), body)
        return HealthieUpdateCms1500Response.from_dict(raw)

    def delete_cms1500(self, request: HealthieDeleteCms1500Request) -> HealthieDeleteCms1500Response:
        id = request.id
        auth_context = request.auth_context
        body = self._merge(self._creds, {"id": id, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "delete-cms1500"), body)
        return HealthieDeleteCms1500Response.from_dict(raw)

    def update_patient_insurance_billing(
        self, request: HealthieUpdatePatientInsuranceBillingRequest
    ) -> HealthieUpdatePatientInsuranceBillingResponse:
        patient_id = request.patient_id
        policies_attributes = request.policies_attributes
        auth_context = request.auth_context
        body = self._merge(
            self._creds,
            {"patient_id": patient_id, "policies_attributes": policies_attributes, "auth_context": auth_context},
        )
        raw = self._post_raw(self._make_path(_SLUG, "update-patient-insurance-billing"), body)
        return HealthieUpdatePatientInsuranceBillingResponse.from_dict(raw)

    def get_form(self, request: HealthieGetFormRequest) -> HealthieGetFormResponse:
        form_id = request.form_id
        auth_context = request.auth_context
        body = self._merge(self._creds, {"form_id": form_id, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "get-form"), body)
        return HealthieGetFormResponse.from_dict(raw)

    def get_forms(self, request: HealthieGetFormsRequest) -> HealthieGetFormsResponse:
        category = request.category
        keywords = request.keywords
        sort_by = request.sort_by
        offset = request.offset
        active_status = request.active_status
        should_paginate = request.should_paginate
        include_default_templates = request.include_default_templates
        auth_context = request.auth_context
        body = self._merge(
            self._creds,
            {
                "category": category,
                "keywords": keywords,
                "sort_by": sort_by,
                "offset": offset,
                "active_status": active_status,
                "should_paginate": should_paginate,
                "include_default_templates": include_default_templates,
                "auth_context": auth_context,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-forms"), body)
        return HealthieGetFormsResponse.from_dict(raw)

    def create_form(self, request: HealthieCreateFormRequest) -> HealthieCreateFormResponse:
        name = request.name
        use_for_charting = request.use_for_charting
        use_for_program = request.use_for_program
        auth_context = request.auth_context
        body = self._merge(
            self._creds,
            {
                "name": name,
                "use_for_charting": use_for_charting,
                "use_for_program": use_for_program,
                "auth_context": auth_context,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "create-form"), body)
        return HealthieCreateFormResponse.from_dict(raw)

    def update_form(self, request: HealthieUpdateFormRequest) -> HealthieUpdateFormResponse:
        id = request.id
        name = request.name
        is_archived = request.is_archived
        use_for_charting = request.use_for_charting
        use_for_program = request.use_for_program
        auth_context = request.auth_context
        body = self._merge(
            self._creds,
            {
                "id": id,
                "name": name,
                "is_archived": is_archived,
                "use_for_charting": use_for_charting,
                "use_for_program": use_for_program,
                "auth_context": auth_context,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "update-form"), body)
        return HealthieUpdateFormResponse.from_dict(raw)

    def delete_form(self, request: HealthieDeleteFormRequest) -> HealthieDeleteFormResponse:
        id = request.id
        auth_context = request.auth_context
        body = self._merge(self._creds, {"id": id, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "delete-form"), body)
        return HealthieDeleteFormResponse.from_dict(raw)

    def copy_form(self, request: HealthieCopyFormRequest) -> HealthieCopyFormResponse:
        id = request.id
        id_list = request.id_list
        user_id = request.user_id
        auth_context = request.auth_context
        body = self._merge(
            self._creds, {"id": id, "id_list": id_list, "user_id": user_id, "auth_context": auth_context}
        )
        raw = self._post_raw(self._make_path(_SLUG, "copy-form"), body)
        return HealthieCopyFormResponse.from_dict(raw)

    def share_form(self, request: HealthieShareFormRequest) -> HealthieShareFormResponse:
        id = request.id
        recipient_email = request.recipient_email
        auth_context = request.auth_context
        body = self._merge(self._creds, {"id": id, "recipient_email": recipient_email, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "share-form"), body)
        return HealthieShareFormResponse.from_dict(raw)

    def create_form_answer_group(
        self, request: HealthieCreateFormAnswerGroupRequest
    ) -> HealthieCreateFormAnswerGroupResponse:
        input = request.input
        auth_context = request.auth_context
        body = self._merge(self._creds, {"input": input, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "create-form-answer-group"), body)
        return HealthieCreateFormAnswerGroupResponse.from_dict(raw)

    def get_form_answer_groups(
        self, request: HealthieGetFormAnswerGroupsRequest
    ) -> HealthieGetFormAnswerGroupsResponse:
        user_id = request.user_id
        form_id = request.form_id
        filler_id = request.filler_id
        date = request.date
        auth_context = request.auth_context
        body = self._merge(
            self._creds,
            {
                "user_id": user_id,
                "form_id": form_id,
                "filler_id": filler_id,
                "date": date,
                "auth_context": auth_context,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-form-answer-groups"), body)
        return HealthieGetFormAnswerGroupsResponse.from_dict(raw)

    def fill_lab_result_review_form(
        self, request: HealthieFillLabResultReviewFormRequest
    ) -> HealthieFillLabResultReviewFormResponse:
        lab_result_form_id = request.lab_result_form_id
        patient_id = request.patient_id
        lab_result_info = request.lab_result_info
        document_pdf_file_name = request.document_pdf_file_name
        results_criticality = request.results_criticality
        modality = request.modality
        patient_name = request.patient_name
        date = request.date
        did_notify_patient = request.did_notify_patient
        outreach_modality = request.outreach_modality
        outreached_on_date = request.outreached_on_date
        additional_notes = request.additional_notes
        interpreting_provider = request.interpreting_provider
        body = self._merge(
            self._creds,
            {
                "lab_result_form_id": lab_result_form_id,
                "patient_id": patient_id,
                "lab_result_info": lab_result_info,
                "document_pdf_file_name": document_pdf_file_name,
                "results_criticality": results_criticality,
                "modality": modality,
                "patient_name": patient_name,
                "date": date,
                "did_notify_patient": did_notify_patient,
                "outreach_modality": outreach_modality,
                "outreached_on_date": outreached_on_date,
                "additional_notes": additional_notes,
                "interpreting_provider": interpreting_provider,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "fill-lab-result-review-form"), body)
        return HealthieFillLabResultReviewFormResponse.from_dict(raw)

    def get_onboarding_flows(self, request: HealthieGetOnboardingFlowsRequest) -> HealthieGetOnboardingFlowsResponse:
        keywords = request.keywords
        sort_by = request.sort_by
        offset = request.offset
        should_paginate = request.should_paginate
        auth_context = request.auth_context
        body = self._merge(
            self._creds,
            {
                "keywords": keywords,
                "sort_by": sort_by,
                "offset": offset,
                "should_paginate": should_paginate,
                "auth_context": auth_context,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-onboarding-flows"), body)
        return HealthieGetOnboardingFlowsResponse.from_dict(raw)

    def get_onboarding_flow(self, request: HealthieGetOnboardingFlowRequest) -> HealthieGetOnboardingFlowResponse:
        id = request.id
        user_id = request.user_id
        auth_context = request.auth_context
        body = self._merge(self._creds, {"id": id, "user_id": user_id, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "get-onboarding-flow"), body)
        return HealthieGetOnboardingFlowResponse.from_dict(raw)

    def create_onboarding_flow(
        self, request: HealthieCreateOnboardingFlowRequest
    ) -> HealthieCreateOnboardingFlowResponse:
        name = request.name
        groups_to_use_onboarding_flow = request.groups_to_use_onboarding_flow
        auth_context = request.auth_context
        body = self._merge(
            self._creds,
            {
                "name": name,
                "groups_to_use_onboarding_flow": groups_to_use_onboarding_flow,
                "auth_context": auth_context,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "create-onboarding-flow"), body)
        return HealthieCreateOnboardingFlowResponse.from_dict(raw)

    def update_onboarding_flow(
        self, request: HealthieUpdateOnboardingFlowRequest
    ) -> HealthieUpdateOnboardingFlowResponse:
        id = request.id
        name = request.name
        groups_to_use_onboarding_flow = request.groups_to_use_onboarding_flow
        auth_context = request.auth_context
        body = self._merge(
            self._creds,
            {
                "id": id,
                "name": name,
                "groups_to_use_onboarding_flow": groups_to_use_onboarding_flow,
                "auth_context": auth_context,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "update-onboarding-flow"), body)
        return HealthieUpdateOnboardingFlowResponse.from_dict(raw)

    def delete_onboarding_flow(
        self, request: HealthieDeleteOnboardingFlowRequest
    ) -> HealthieDeleteOnboardingFlowResponse:
        id = request.id
        flow_to_receive_groups = request.flow_to_receive_groups
        auth_context = request.auth_context
        body = self._merge(
            self._creds, {"id": id, "flow_to_receive_groups": flow_to_receive_groups, "auth_context": auth_context}
        )
        raw = self._post_raw(self._make_path(_SLUG, "delete-onboarding-flow"), body)
        return HealthieDeleteOnboardingFlowResponse.from_dict(raw)

    def get_onboarding_item(self, request: HealthieGetOnboardingItemRequest) -> HealthieGetOnboardingItemResponse:
        id = request.id
        auth_context = request.auth_context
        body = self._merge(self._creds, {"id": id, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "get-onboarding-item"), body)
        return HealthieGetOnboardingItemResponse.from_dict(raw)

    def create_onboarding_item(
        self, request: HealthieCreateOnboardingItemRequest
    ) -> HealthieCreateOnboardingItemResponse:
        onboarding_flow_id = request.onboarding_flow_id
        item_type = request.item_type
        is_skippable = request.is_skippable
        auth_context = request.auth_context
        body = self._merge(
            self._creds,
            {
                "onboarding_flow_id": onboarding_flow_id,
                "item_type": item_type,
                "is_skippable": is_skippable,
                "auth_context": auth_context,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "create-onboarding-item"), body)
        return HealthieCreateOnboardingItemResponse.from_dict(raw)

    def update_onboarding_item(
        self, request: HealthieUpdateOnboardingItemRequest
    ) -> HealthieUpdateOnboardingItemResponse:
        id = request.id
        onboarding_flow_id = request.onboarding_flow_id
        item_type = request.item_type
        item_id = request.item_id
        is_skippable = request.is_skippable
        row_order = request.row_order
        auth_context = request.auth_context
        body = self._merge(
            self._creds,
            {
                "id": id,
                "onboarding_flow_id": onboarding_flow_id,
                "item_type": item_type,
                "item_id": item_id,
                "is_skippable": is_skippable,
                "row_order": row_order,
                "auth_context": auth_context,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "update-onboarding-item"), body)
        return HealthieUpdateOnboardingItemResponse.from_dict(raw)

    def delete_onboarding_item(
        self, request: HealthieDeleteOnboardingItemRequest
    ) -> HealthieDeleteOnboardingItemResponse:
        id = request.id
        auth_context = request.auth_context
        body = self._merge(self._creds, {"id": id, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "delete-onboarding-item"), body)
        return HealthieDeleteOnboardingItemResponse.from_dict(raw)

    def get_available_item_types(
        self, request: HealthieGetAvailableItemTypesRequest
    ) -> HealthieGetAvailableItemTypesResponse:
        onboarding_flow_id = request.onboarding_flow_id
        auth_context = request.auth_context
        body = self._merge(self._creds, {"onboarding_flow_id": onboarding_flow_id, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "get-available-item-types"), body)
        return HealthieGetAvailableItemTypesResponse.from_dict(raw)

    def get_unassociated_completed_onboarding_items(
        self, request: HealthieGetUnassociatedCompletedOnboardingItemsRequest
    ) -> HealthieGetUnassociatedCompletedOnboardingItemsResponse:
        user_id = request.user_id
        auth_context = request.auth_context
        body = self._merge(self._creds, {"user_id": user_id, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "get-unassociated-completed-onboarding-items"), body)
        return HealthieGetUnassociatedCompletedOnboardingItemsResponse.from_dict(raw)

    def create_completed_onboarding_item(
        self, request: HealthieCreateCompletedOnboardingItemRequest
    ) -> HealthieCreateCompletedOnboardingItemResponse:
        onboarding_item_id = request.onboarding_item_id
        skipped = request.skipped
        user_id = request.user_id
        auth_context = request.auth_context
        body = self._merge(
            self._creds,
            {
                "onboarding_item_id": onboarding_item_id,
                "skipped": skipped,
                "user_id": user_id,
                "auth_context": auth_context,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "create-completed-onboarding-item"), body)
        return HealthieCreateCompletedOnboardingItemResponse.from_dict(raw)

    def get_form_completion_requests(
        self, request: HealthieGetFormCompletionRequestsRequest
    ) -> HealthieGetFormCompletionRequestsResponse:
        user_id = request.user_id
        keywords = request.keywords
        status = request.status
        auth_context = request.auth_context
        body = self._merge(
            self._creds, {"user_id": user_id, "keywords": keywords, "status": status, "auth_context": auth_context}
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-form-completion-requests"), body)
        return HealthieGetFormCompletionRequestsResponse.from_dict(raw)

    def create_form_completion_request(
        self, request: HealthieCreateFormCompletionRequestRequest
    ) -> HealthieCreateFormCompletionRequestResponse:
        recipient_ids = request.recipient_ids
        form_id = request.form_id
        is_recurring = request.is_recurring
        frequency = request.frequency
        period = request.period
        minute = request.minute
        hour = request.hour
        weekday = request.weekday
        monthday = request.monthday
        recurrence_ends = request.recurrence_ends
        ends_on = request.ends_on
        auth_context = request.auth_context
        body = self._merge(
            self._creds,
            {
                "recipient_ids": recipient_ids,
                "form_id": form_id,
                "is_recurring": is_recurring,
                "frequency": frequency,
                "period": period,
                "minute": minute,
                "hour": hour,
                "weekday": weekday,
                "monthday": monthday,
                "recurrence_ends": recurrence_ends,
                "ends_on": ends_on,
                "auth_context": auth_context,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "create-form-completion-request"), body)
        return HealthieCreateFormCompletionRequestResponse.from_dict(raw)

    def delete_form_completion_request(
        self, request: HealthieDeleteFormCompletionRequestRequest
    ) -> HealthieDeleteFormCompletionRequestResponse:
        id = request.id
        recurring_form_id = request.recurring_form_id
        auth_context = request.auth_context
        body = self._merge(
            self._creds, {"id": id, "recurring_form_id": recurring_form_id, "auth_context": auth_context}
        )
        raw = self._post_raw(self._make_path(_SLUG, "delete-form-completion-request"), body)
        return HealthieDeleteFormCompletionRequestResponse.from_dict(raw)

    def create_open_loop_form(self, request: HealthieCreateOpenLoopFormRequest) -> HealthieCreateOpenLoopFormResponse:
        url = request.url
        body = request.body
        auth_context = request.auth_context
        body = self._merge(self._creds, {"url": url, "body": body, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "create-open-loop-form"), body)
        return HealthieCreateOpenLoopFormResponse.from_dict(raw)

    def get_documents(self, request: HealthieGetDocumentsRequest) -> HealthieGetDocumentsResponse:
        offset = request.offset
        keywords = request.keywords
        folder_id = request.folder_id
        file_types = request.file_types
        file_type = request.file_type
        sort_by = request.sort_by
        private_user_id = request.private_user_id
        viewable_user_id = request.viewable_user_id
        consolidated_user_id = request.consolidated_user_id
        filter = request.filter
        should_paginate = request.should_paginate
        for_template_use = request.for_template_use
        provider_id = request.provider_id
        auth_context = request.auth_context
        body = self._merge(
            self._creds,
            {
                "offset": offset,
                "keywords": keywords,
                "folder_id": folder_id,
                "file_types": file_types,
                "file_type": file_type,
                "sort_by": sort_by,
                "private_user_id": private_user_id,
                "viewable_user_id": viewable_user_id,
                "consolidated_user_id": consolidated_user_id,
                "filter": filter,
                "should_paginate": should_paginate,
                "for_template_use": for_template_use,
                "provider_id": provider_id,
                "auth_context": auth_context,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-documents"), body)
        return HealthieGetDocumentsResponse.from_dict(raw)

    def get_patient_documents(self, request: HealthieGetPatientDocumentsRequest) -> HealthieGetPatientDocumentsResponse:
        patient_id = request.patient_id
        offset = request.offset
        auth_context = request.auth_context
        body = self._merge(self._creds, {"patient_id": patient_id, "offset": offset, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "get-patient-documents"), body)
        return HealthieGetPatientDocumentsResponse.from_dict(raw)

    def get_document(self, request: HealthieGetDocumentRequest) -> HealthieGetDocumentResponse:
        id = request.id
        course_id = request.course_id
        custom_module_id = request.custom_module_id
        care_plan_id = request.care_plan_id
        auth_context = request.auth_context
        body = self._merge(
            self._creds,
            {
                "id": id,
                "course_id": course_id,
                "custom_module_id": custom_module_id,
                "care_plan_id": care_plan_id,
                "auth_context": auth_context,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-document"), body)
        return HealthieGetDocumentResponse.from_dict(raw)

    def update_document(self, request: HealthieUpdateDocumentRequest) -> HealthieUpdateDocumentResponse:
        input = request.input
        auth_context = request.auth_context
        body = self._merge(self._creds, {"input": input, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "update-document"), body)
        return HealthieUpdateDocumentResponse.from_dict(raw)

    def delete_document(self, request: HealthieDeleteDocumentRequest) -> HealthieDeleteDocumentResponse:
        id = request.id
        auth_context = request.auth_context
        body = self._merge(self._creds, {"id": id, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "delete-document"), body)
        return HealthieDeleteDocumentResponse.from_dict(raw)

    def get_patient_notes(self, request: HealthieGetPatientNotesRequest) -> HealthieGetPatientNotesResponse:
        user_id = request.user_id
        offset = request.offset
        body = self._merge(self._creds, {"user_id": user_id, "offset": offset})
        raw = self._post_raw(self._make_path(_SLUG, "get-patient-notes"), body)
        return HealthieGetPatientNotesResponse.from_dict(raw)

    def create_note(self, request: HealthieCreateNoteRequest) -> HealthieCreateNoteResponse:
        input = request.input
        body = self._merge(self._creds, {"input": input})
        raw = self._post_raw(self._make_path(_SLUG, "create-note"), body)
        return HealthieCreateNoteResponse.from_dict(raw)

    def create_personalization_questionnaire(
        self, request: HealthieCreatePersonalizationQuestionnaireRequest
    ) -> HealthieCreatePersonalizationQuestionnaireResponse:
        input = request.input
        auth_context = request.auth_context
        body = self._merge(self._creds, {"input": input, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "create-personalization-questionnaire"), body)
        return HealthieCreatePersonalizationQuestionnaireResponse.from_dict(raw)

    def get_conversation(self, request: HealthieGetConversationRequest) -> HealthieGetConversationResponse:
        id = request.id
        auth_context = request.auth_context
        body = self._merge(self._creds, {"id": id, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "get-conversation"), body)
        return HealthieGetConversationResponse.from_dict(raw)

    def get_conversation_memberships(
        self, request: HealthieGetConversationMembershipsRequest
    ) -> HealthieGetConversationMembershipsResponse:
        offset = request.offset
        keywords = request.keywords
        active_status = request.active_status
        client_id = request.client_id
        read_status = request.read_status
        conversation_type = request.conversation_type
        provider_id = request.provider_id
        auth_context = request.auth_context
        body = self._merge(
            self._creds,
            {
                "offset": offset,
                "keywords": keywords,
                "active_status": active_status,
                "client_id": client_id,
                "read_status": read_status,
                "conversation_type": conversation_type,
                "provider_id": provider_id,
                "auth_context": auth_context,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-conversation-memberships"), body)
        return HealthieGetConversationMembershipsResponse.from_dict(raw)

    def create_conversation(self, request: HealthieCreateConversationRequest) -> HealthieCreateConversationResponse:
        input = request.input
        auth_context = request.auth_context
        body = self._merge(self._creds, {"input": input, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "create-conversation"), body)
        return HealthieCreateConversationResponse.from_dict(raw)

    def update_conversation(self, request: HealthieUpdateConversationRequest) -> HealthieUpdateConversationResponse:
        input = request.input
        auth_context = request.auth_context
        body = self._merge(self._creds, {"input": input, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "update-conversation"), body)
        return HealthieUpdateConversationResponse.from_dict(raw)

    def close_conversation(self, request: HealthieCloseConversationRequest) -> HealthieCloseConversationResponse:
        conversation_id = request.conversation_id
        closed_by_user_id = request.closed_by_user_id
        auth_context = request.auth_context
        body = self._merge(
            self._creds,
            {"conversation_id": conversation_id, "closed_by_user_id": closed_by_user_id, "auth_context": auth_context},
        )
        raw = self._post_raw(self._make_path(_SLUG, "close-conversation"), body)
        return HealthieCloseConversationResponse.from_dict(raw)

    def send_chat_message(self, request: HealthieSendChatMessageRequest) -> HealthieSendChatMessageResponse:
        input = request.input
        auth_context = request.auth_context
        body = self._merge(self._creds, {"input": input, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "send-chat-message"), body)
        return HealthieSendChatMessageResponse.from_dict(raw)

    def get_sent_faxes(self, request: HealthieGetSentFaxesRequest) -> HealthieGetSentFaxesResponse:
        keywords = request.keywords
        order_by = request.order_by
        offset = request.offset
        page_size = request.page_size
        after = request.after
        auth_context = request.auth_context
        body = self._merge(
            self._creds,
            {
                "keywords": keywords,
                "order_by": order_by,
                "offset": offset,
                "page_size": page_size,
                "after": after,
                "auth_context": auth_context,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-sent-faxes"), body)
        return HealthieGetSentFaxesResponse.from_dict(raw)

    def get_sent_fax(self, request: HealthieGetSentFaxRequest) -> HealthieGetSentFaxResponse:
        id = request.id
        auth_context = request.auth_context
        body = self._merge(self._creds, {"id": id, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "get-sent-fax"), body)
        return HealthieGetSentFaxResponse.from_dict(raw)

    def send_fax(self, request: HealthieSendFaxRequest) -> HealthieSendFaxResponse:
        destination_number = request.destination_number
        dietitian_id = request.dietitian_id
        date = request.date
        answer_ids = request.answer_ids
        document_id = request.document_id
        patient_id = request.patient_id
        auth_context = request.auth_context
        body = self._merge(
            self._creds,
            {
                "destination_number": destination_number,
                "dietitian_id": dietitian_id,
                "date": date,
                "answer_ids": answer_ids,
                "document_id": document_id,
                "patient_id": patient_id,
                "auth_context": auth_context,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "send-fax"), body)
        return HealthieSendFaxResponse.from_dict(raw)

    def get_received_faxes(self, request: HealthieGetReceivedFaxesRequest) -> HealthieGetReceivedFaxesResponse:
        active_status = request.active_status
        keywords = request.keywords
        order_by = request.order_by
        offset = request.offset
        page_size = request.page_size
        after = request.after
        auth_context = request.auth_context
        body = self._merge(
            self._creds,
            {
                "active_status": active_status,
                "keywords": keywords,
                "order_by": order_by,
                "offset": offset,
                "page_size": page_size,
                "after": after,
                "auth_context": auth_context,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-received-faxes"), body)
        return HealthieGetReceivedFaxesResponse.from_dict(raw)

    def get_received_fax(self, request: HealthieGetReceivedFaxRequest) -> HealthieGetReceivedFaxResponse:
        id = request.id
        auth_context = request.auth_context
        body = self._merge(self._creds, {"id": id, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "get-received-fax"), body)
        return HealthieGetReceivedFaxResponse.from_dict(raw)

    def get_entries(self, request: HealthieGetEntriesRequest) -> HealthieGetEntriesResponse:
        type = request.type
        keywords = request.keywords
        entry_id = request.entry_id
        category = request.category
        client_id = request.client_id
        is_org = request.is_org
        start_range = request.start_range
        end_range = request.end_range
        start_datetime_range = request.start_datetime_range
        end_datetime_range = request.end_datetime_range
        group_id = request.group_id
        sort_by = request.sort_by
        offset = request.offset
        summary_view = request.summary_view
        auth_context = request.auth_context
        body = self._merge(
            self._creds,
            {
                "type": type,
                "keywords": keywords,
                "entry_id": entry_id,
                "category": category,
                "client_id": client_id,
                "is_org": is_org,
                "start_range": start_range,
                "end_range": end_range,
                "start_datetime_range": start_datetime_range,
                "end_datetime_range": end_datetime_range,
                "group_id": group_id,
                "sort_by": sort_by,
                "offset": offset,
                "summary_view": summary_view,
                "auth_context": auth_context,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-entries"), body)
        return HealthieGetEntriesResponse.from_dict(raw)

    def get_entry(self, request: HealthieGetEntryRequest) -> HealthieGetEntryResponse:
        id = request.id
        type = request.type
        client_id = request.client_id
        auth_context = request.auth_context
        body = self._merge(self._creds, {"id": id, "type": type, "client_id": client_id, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "get-entry"), body)
        return HealthieGetEntryResponse.from_dict(raw)

    def create_entry(self, request: HealthieCreateEntryRequest) -> HealthieCreateEntryResponse:
        input = request.input
        auth_context = request.auth_context
        body = self._merge(self._creds, {"input": input, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "create-entry"), body)
        return HealthieCreateEntryResponse.from_dict(raw)

    def update_entry(self, request: HealthieUpdateEntryRequest) -> HealthieUpdateEntryResponse:
        input = request.input
        auth_context = request.auth_context
        body = self._merge(self._creds, {"input": input, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "update-entry"), body)
        return HealthieUpdateEntryResponse.from_dict(raw)

    def delete_entry(self, request: HealthieDeleteEntryRequest) -> HealthieDeleteEntryResponse:
        id = request.id
        auth_context = request.auth_context
        body = self._merge(self._creds, {"id": id, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "delete-entry"), body)
        return HealthieDeleteEntryResponse.from_dict(raw)

    def create_metric_entry(self, request: HealthieCreateMetricEntryRequest) -> HealthieCreateMetricEntryResponse:
        user_id = request.user_id
        category = request.category
        metric_stat = request.metric_stat
        created_at = request.created_at
        auth_context = request.auth_context
        body = self._merge(
            self._creds,
            {
                "user_id": user_id,
                "category": category,
                "metric_stat": metric_stat,
                "created_at": created_at,
                "auth_context": auth_context,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "create-metric-entry"), body)
        return HealthieCreateMetricEntryResponse.from_dict(raw)

    def get_metric_entries(self, request: HealthieGetMetricEntriesRequest) -> HealthieGetMetricEntriesResponse:
        category = request.category
        client_id = request.client_id
        is_org = request.is_org
        group_id = request.group_id
        offset = request.offset
        auth_context = request.auth_context
        body = self._merge(
            self._creds,
            {
                "category": category,
                "client_id": client_id,
                "is_org": is_org,
                "group_id": group_id,
                "offset": offset,
                "auth_context": auth_context,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-metric-entries"), body)
        return HealthieGetMetricEntriesResponse.from_dict(raw)

    def get_goals(self, request: HealthieGetGoalsRequest) -> HealthieGetGoalsResponse:
        user_id = request.user_id
        sort_by = request.sort_by
        keywords = request.keywords
        status_filter = request.status_filter
        frequency_filter = request.frequency_filter
        auth_context = request.auth_context
        body = self._merge(
            self._creds,
            {
                "user_id": user_id,
                "sort_by": sort_by,
                "keywords": keywords,
                "status_filter": status_filter,
                "frequency_filter": frequency_filter,
                "auth_context": auth_context,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-goals"), body)
        return HealthieGetGoalsResponse.from_dict(raw)

    def get_goal(self, request: HealthieGetGoalRequest) -> HealthieGetGoalResponse:
        id = request.id
        program_goal = request.program_goal
        client_id = request.client_id
        last_client_goal = request.last_client_goal
        auth_context = request.auth_context
        body = self._merge(
            self._creds,
            {
                "id": id,
                "program_goal": program_goal,
                "client_id": client_id,
                "last_client_goal": last_client_goal,
                "auth_context": auth_context,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-goal"), body)
        return HealthieGetGoalResponse.from_dict(raw)

    def create_goal(self, request: HealthieCreateGoalRequest) -> HealthieCreateGoalResponse:
        input = request.input
        auth_context = request.auth_context
        body = self._merge(self._creds, {"input": input, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "create-goal"), body)
        return HealthieCreateGoalResponse.from_dict(raw)

    def update_goal(self, request: HealthieUpdateGoalRequest) -> HealthieUpdateGoalResponse:
        input = request.input
        auth_context = request.auth_context
        body = self._merge(self._creds, {"input": input, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "update-goal"), body)
        return HealthieUpdateGoalResponse.from_dict(raw)

    def delete_goal(self, request: HealthieDeleteGoalRequest) -> HealthieDeleteGoalResponse:
        id = request.id
        auth_context = request.auth_context
        body = self._merge(self._creds, {"id": id, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "delete-goal"), body)
        return HealthieDeleteGoalResponse.from_dict(raw)

    def get_goal_histories(self, request: HealthieGetGoalHistoriesRequest) -> HealthieGetGoalHistoriesResponse:
        user_id = request.user_id
        category = request.category
        include_subgoals = request.include_subgoals
        offset = request.offset
        should_paginate = request.should_paginate
        unique = request.unique
        auth_context = request.auth_context
        body = self._merge(
            self._creds,
            {
                "user_id": user_id,
                "category": category,
                "include_subgoals": include_subgoals,
                "offset": offset,
                "should_paginate": should_paginate,
                "unique": unique,
                "auth_context": auth_context,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-goal-histories"), body)
        return HealthieGetGoalHistoriesResponse.from_dict(raw)

    def get_task(self, request: HealthieGetTaskRequest) -> HealthieGetTaskResponse:
        id = request.id
        auth_context = request.auth_context
        body = self._merge(self._creds, {"id": id, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "get-task"), body)
        return HealthieGetTaskResponse.from_dict(raw)

    def get_tasks(self, request: HealthieGetTasksRequest) -> HealthieGetTasksResponse:
        client_id = request.client_id
        without_pagination = request.without_pagination
        type = request.type
        completed_status = request.completed_status
        sort_by = request.sort_by
        keywords = request.keywords
        show_hidden = request.show_hidden
        created_by_self = request.created_by_self
        auth_context = request.auth_context
        body = self._merge(
            self._creds,
            {
                "client_id": client_id,
                "without_pagination": without_pagination,
                "type": type,
                "completed_status": completed_status,
                "sort_by": sort_by,
                "keywords": keywords,
                "show_hidden": show_hidden,
                "created_by_self": created_by_self,
                "auth_context": auth_context,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-tasks"), body)
        return HealthieGetTasksResponse.from_dict(raw)

    def create_task(self, request: HealthieCreateTaskRequest) -> HealthieCreateTaskResponse:
        input = request.input
        auth_context = request.auth_context
        body = self._merge(self._creds, {"input": input, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "create-task"), body)
        return HealthieCreateTaskResponse.from_dict(raw)

    def update_task(self, request: HealthieUpdateTaskRequest) -> HealthieUpdateTaskResponse:
        input = request.input
        auth_context = request.auth_context
        body = self._merge(self._creds, {"input": input, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "update-task"), body)
        return HealthieUpdateTaskResponse.from_dict(raw)

    def delete_task(self, request: HealthieDeleteTaskRequest) -> HealthieDeleteTaskResponse:
        id = request.id
        auth_context = request.auth_context
        body = self._merge(self._creds, {"id": id, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "delete-task"), body)
        return HealthieDeleteTaskResponse.from_dict(raw)

    def mark_tasks_as_seen(self, request: HealthieMarkTasksAsSeenRequest) -> HealthieMarkTasksAsSeenResponse:
        seen = request.seen
        auth_context = request.auth_context
        body = self._merge(self._creds, {"seen": seen, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "mark-tasks-as-seen"), body)
        return HealthieMarkTasksAsSeenResponse.from_dict(raw)

    def get_care_plans(self, request: HealthieGetCarePlansRequest) -> HealthieGetCarePlansResponse:
        patient_id = request.patient_id
        offset = request.offset
        sort_by = request.sort_by
        templates_only = request.templates_only
        template_search_keywords = request.template_search_keywords
        auth_context = request.auth_context
        body = self._merge(
            self._creds,
            {
                "patient_id": patient_id,
                "offset": offset,
                "sort_by": sort_by,
                "templates_only": templates_only,
                "template_search_keywords": template_search_keywords,
                "auth_context": auth_context,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-care-plans"), body)
        return HealthieGetCarePlansResponse.from_dict(raw)

    def get_care_plan(self, request: HealthieGetCarePlanRequest) -> HealthieGetCarePlanResponse:
        id = request.id
        auth_context = request.auth_context
        body = self._merge(self._creds, {"id": id, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "get-care-plan"), body)
        return HealthieGetCarePlanResponse.from_dict(raw)

    def create_care_plan(self, request: HealthieCreateCarePlanRequest) -> HealthieCreateCarePlanResponse:
        input = request.input
        auth_context = request.auth_context
        body = self._merge(self._creds, {"input": input, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "create-care-plan"), body)
        return HealthieCreateCarePlanResponse.from_dict(raw)

    def update_care_plan(self, request: HealthieUpdateCarePlanRequest) -> HealthieUpdateCarePlanResponse:
        input = request.input
        auth_context = request.auth_context
        body = self._merge(self._creds, {"input": input, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "update-care-plan"), body)
        return HealthieUpdateCarePlanResponse.from_dict(raw)

    def delete_care_plan(self, request: HealthieDeleteCarePlanRequest) -> HealthieDeleteCarePlanResponse:
        id = request.id
        auth_context = request.auth_context
        body = self._merge(self._creds, {"id": id, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "delete-care-plan"), body)
        return HealthieDeleteCarePlanResponse.from_dict(raw)

    def get_programs(self, request: HealthieGetProgramsRequest) -> HealthieGetProgramsResponse:
        keywords = request.keywords
        course_type = request.course_type
        offset = request.offset
        should_paginate = request.should_paginate
        only_available = request.only_available
        auth_context = request.auth_context
        body = self._merge(
            self._creds,
            {
                "keywords": keywords,
                "course_type": course_type,
                "offset": offset,
                "should_paginate": should_paginate,
                "only_available": only_available,
                "auth_context": auth_context,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-programs"), body)
        return HealthieGetProgramsResponse.from_dict(raw)

    def get_program(self, request: HealthieGetProgramRequest) -> HealthieGetProgramResponse:
        course_id = request.course_id
        auth_context = request.auth_context
        body = self._merge(self._creds, {"course_id": course_id, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "get-program"), body)
        return HealthieGetProgramResponse.from_dict(raw)

    def create_program(self, request: HealthieCreateProgramRequest) -> HealthieCreateProgramResponse:
        input = request.input
        auth_context = request.auth_context
        body = self._merge(self._creds, {"input": input, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "create-program"), body)
        return HealthieCreateProgramResponse.from_dict(raw)

    def update_program(self, request: HealthieUpdateProgramRequest) -> HealthieUpdateProgramResponse:
        input = request.input
        auth_context = request.auth_context
        body = self._merge(self._creds, {"input": input, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "update-program"), body)
        return HealthieUpdateProgramResponse.from_dict(raw)

    def delete_program(self, request: HealthieDeleteProgramRequest) -> HealthieDeleteProgramResponse:
        id = request.id
        auth_context = request.auth_context
        body = self._merge(self._creds, {"id": id, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "delete-program"), body)
        return HealthieDeleteProgramResponse.from_dict(raw)

    def get_patient_encounter(self, request: HealthieGetPatientEncounterRequest) -> HealthieGetPatientEncounterResponse:
        id = request.id
        appointment_id = request.appointment_id
        patient_id = request.patient_id
        auth_context = request.auth_context
        body = self._merge(
            self._creds,
            {"id": id, "appointment_id": appointment_id, "patient_id": patient_id, "auth_context": auth_context},
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-patient-encounter"), body)
        return HealthieGetPatientEncounterResponse.from_dict(raw)

    def get_episodes_of_care(self, request: HealthieGetEpisodesOfCareRequest) -> HealthieGetEpisodesOfCareResponse:
        first = request.first
        after = request.after
        patient_id = request.patient_id
        provider_id = request.provider_id
        ids = request.ids
        auth_context = request.auth_context
        body = self._merge(
            self._creds,
            {
                "first": first,
                "after": after,
                "patient_id": patient_id,
                "provider_id": provider_id,
                "ids": ids,
                "auth_context": auth_context,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-episodes-of-care"), body)
        return HealthieGetEpisodesOfCareResponse.from_dict(raw)

    def create_episode_of_care(
        self, request: HealthieCreateEpisodeOfCareRequest
    ) -> HealthieCreateEpisodeOfCareResponse:
        input = request.input
        auth_context = request.auth_context
        body = self._merge(self._creds, {"input": input, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "create-episode-of-care"), body)
        return HealthieCreateEpisodeOfCareResponse.from_dict(raw)

    def update_episode_of_care(
        self, request: HealthieUpdateEpisodeOfCareRequest
    ) -> HealthieUpdateEpisodeOfCareResponse:
        input = request.input
        auth_context = request.auth_context
        body = self._merge(self._creds, {"input": input, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "update-episode-of-care"), body)
        return HealthieUpdateEpisodeOfCareResponse.from_dict(raw)

    def delete_episode_of_care(
        self, request: HealthieDeleteEpisodeOfCareRequest
    ) -> HealthieDeleteEpisodeOfCareResponse:
        id = request.id
        auth_context = request.auth_context
        body = self._merge(self._creds, {"id": id, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "delete-episode-of-care"), body)
        return HealthieDeleteEpisodeOfCareResponse.from_dict(raw)

    def link_encounters_to_episode(
        self, request: HealthieLinkEncountersToEpisodeRequest
    ) -> HealthieLinkEncountersToEpisodeResponse:
        encounter_ids = request.encounter_ids
        episode_of_care_id = request.episode_of_care_id
        auth_context = request.auth_context
        body = self._merge(
            self._creds,
            {"encounter_ids": encounter_ids, "episode_of_care_id": episode_of_care_id, "auth_context": auth_context},
        )
        raw = self._post_raw(self._make_path(_SLUG, "link-encounters-to-episode"), body)
        return HealthieLinkEncountersToEpisodeResponse.from_dict(raw)

    def unlink_encounters_from_episode(
        self, request: HealthieUnlinkEncountersFromEpisodeRequest
    ) -> HealthieUnlinkEncountersFromEpisodeResponse:
        encounter_ids = request.encounter_ids
        episode_of_care_id = request.episode_of_care_id
        auth_context = request.auth_context
        body = self._merge(
            self._creds,
            {"encounter_ids": encounter_ids, "episode_of_care_id": episode_of_care_id, "auth_context": auth_context},
        )
        raw = self._post_raw(self._make_path(_SLUG, "unlink-encounters-from-episode"), body)
        return HealthieUnlinkEncountersFromEpisodeResponse.from_dict(raw)

    def parse_ccda_document(self, request: HealthieParseCcdaDocumentRequest) -> HealthieParseCcdaDocumentResponse:
        input = request.input
        auth_context = request.auth_context
        body = self._merge(self._creds, {"input": input, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "parse-ccda-document"), body)
        return HealthieParseCcdaDocumentResponse.from_dict(raw)

    def complete_ccda_reconciliation(
        self, request: HealthieCompleteCcdaReconciliationRequest
    ) -> HealthieCompleteCcdaReconciliationResponse:
        input = request.input
        auth_context = request.auth_context
        body = self._merge(self._creds, {"input": input, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "complete-ccda-reconciliation"), body)
        return HealthieCompleteCcdaReconciliationResponse.from_dict(raw)

    def get_patient_diagnoses(self, request: HealthieGetPatientDiagnosesRequest) -> HealthieGetPatientDiagnosesResponse:
        patient_id = request.patient_id
        auth_context = request.auth_context
        body = self._merge(self._creds, {"patient_id": patient_id, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "get-patient-diagnoses"), body)
        return HealthieGetPatientDiagnosesResponse.from_dict(raw)

    def add_diagnosis(self, request: HealthieAddDiagnosisRequest) -> HealthieAddDiagnosisResponse:
        patient_id = request.patient_id
        diagnosis = request.diagnosis
        healthie_context = request.healthie_context
        body = self._merge(
            self._creds, {"patient_id": patient_id, "diagnosis": diagnosis, "healthie_context": healthie_context}
        )
        raw = self._post_raw(self._make_path(_SLUG, "add-diagnosis"), body)
        return HealthieAddDiagnosisResponse.from_dict(raw)

    def update_diagnosis(self, request: HealthieUpdateDiagnosisRequest) -> HealthieUpdateDiagnosisResponse:
        patient_id = request.patient_id
        diagnosis = request.diagnosis
        healthie_context = request.healthie_context
        body = self._merge(
            self._creds, {"patient_id": patient_id, "diagnosis": diagnosis, "healthie_context": healthie_context}
        )
        raw = self._post_raw(self._make_path(_SLUG, "update-diagnosis"), body)
        return HealthieUpdateDiagnosisResponse.from_dict(raw)

    def remove_diagnosis(self, request: HealthieRemoveDiagnosisRequest) -> HealthieRemoveDiagnosisResponse:
        patient_id = request.patient_id
        diagnosis_id = request.diagnosis_id
        healthie_context = request.healthie_context
        body = self._merge(
            self._creds, {"patient_id": patient_id, "diagnosis_id": diagnosis_id, "healthie_context": healthie_context}
        )
        raw = self._post_raw(self._make_path(_SLUG, "remove-diagnosis"), body)
        return HealthieRemoveDiagnosisResponse.from_dict(raw)

    def bulk_update_diagnoses(self, request: HealthieBulkUpdateDiagnosesRequest) -> HealthieBulkUpdateDiagnosesResponse:
        patient_id = request.patient_id
        diagnoses = request.diagnoses
        healthie_context = request.healthie_context
        body = self._merge(
            self._creds, {"patient_id": patient_id, "diagnoses": diagnoses, "healthie_context": healthie_context}
        )
        raw = self._post_raw(self._make_path(_SLUG, "bulk-update-diagnoses"), body)
        return HealthieBulkUpdateDiagnosesResponse.from_dict(raw)

    def get_patient_problems(self, request: HealthieGetPatientProblemsRequest) -> HealthieGetPatientProblemsResponse:
        patient_id = request.patient_id
        auth_context = request.auth_context
        body = self._merge(self._creds, {"patient_id": patient_id, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "get-patient-problems"), body)
        return HealthieGetPatientProblemsResponse.from_dict(raw)

    def create_family_history(self, request: HealthieCreateFamilyHistoryRequest) -> HealthieCreateFamilyHistoryResponse:
        input = request.input
        auth_context = request.auth_context
        body = self._merge(self._creds, {"input": input, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "create-family-history"), body)
        return HealthieCreateFamilyHistoryResponse.from_dict(raw)

    def update_family_history(self, request: HealthieUpdateFamilyHistoryRequest) -> HealthieUpdateFamilyHistoryResponse:
        input = request.input
        auth_context = request.auth_context
        body = self._merge(self._creds, {"input": input, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "update-family-history"), body)
        return HealthieUpdateFamilyHistoryResponse.from_dict(raw)

    def delete_family_history(self, request: HealthieDeleteFamilyHistoryRequest) -> HealthieDeleteFamilyHistoryResponse:
        id = request.id
        auth_context = request.auth_context
        body = self._merge(self._creds, {"id": id, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "delete-family-history"), body)
        return HealthieDeleteFamilyHistoryResponse.from_dict(raw)

    def get_patient_immunizations(
        self, request: HealthieGetPatientImmunizationsRequest
    ) -> HealthieGetPatientImmunizationsResponse:
        patient_id = request.patient_id
        auth_context = request.auth_context
        body = self._merge(self._creds, {"patient_id": patient_id, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "get-patient-immunizations"), body)
        return HealthieGetPatientImmunizationsResponse.from_dict(raw)

    def create_immunization(self, request: HealthieCreateImmunizationRequest) -> HealthieCreateImmunizationResponse:
        input = request.input
        auth_context = request.auth_context
        body = self._merge(self._creds, {"input": input, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "create-immunization"), body)
        return HealthieCreateImmunizationResponse.from_dict(raw)

    def update_immunization(self, request: HealthieUpdateImmunizationRequest) -> HealthieUpdateImmunizationResponse:
        input = request.input
        auth_context = request.auth_context
        body = self._merge(self._creds, {"input": input, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "update-immunization"), body)
        return HealthieUpdateImmunizationResponse.from_dict(raw)

    def get_medications(self, request: HealthieGetMedicationsRequest) -> HealthieGetMedicationsResponse:
        patient_id = request.patient_id
        active = request.active
        auth_context = request.auth_context
        body = self._merge(self._creds, {"patient_id": patient_id, "active": active, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "get-medications"), body)
        return HealthieGetMedicationsResponse.from_dict(raw)

    def create_medication(self, request: HealthieCreateMedicationRequest) -> HealthieCreateMedicationResponse:
        input = request.input
        auth_context = request.auth_context
        body = self._merge(self._creds, {"input": input, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "create-medication"), body)
        return HealthieCreateMedicationResponse.from_dict(raw)

    def update_medication(self, request: HealthieUpdateMedicationRequest) -> HealthieUpdateMedicationResponse:
        input = request.input
        auth_context = request.auth_context
        body = self._merge(self._creds, {"input": input, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "update-medication"), body)
        return HealthieUpdateMedicationResponse.from_dict(raw)

    def delete_medication(self, request: HealthieDeleteMedicationRequest) -> HealthieDeleteMedicationResponse:
        id = request.id
        auth_context = request.auth_context
        body = self._merge(self._creds, {"id": id, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "delete-medication"), body)
        return HealthieDeleteMedicationResponse.from_dict(raw)

    def get_lab_orders(self, request: HealthieGetLabOrdersRequest) -> HealthieGetLabOrdersResponse:
        client_id = request.client_id
        client_filter = request.client_filter
        keywords = request.keywords
        lab_filter = request.lab_filter
        provider_filter = request.provider_filter
        recent_orders = request.recent_orders
        offset = request.offset
        sort_by = request.sort_by
        status_filter = request.status_filter
        auth_context = request.auth_context
        body = self._merge(
            self._creds,
            {
                "client_id": client_id,
                "client_filter": client_filter,
                "keywords": keywords,
                "lab_filter": lab_filter,
                "provider_filter": provider_filter,
                "recent_orders": recent_orders,
                "offset": offset,
                "sort_by": sort_by,
                "status_filter": status_filter,
                "auth_context": auth_context,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-lab-orders"), body)
        return HealthieGetLabOrdersResponse.from_dict(raw)

    def get_lab_order(self, request: HealthieGetLabOrderRequest) -> HealthieGetLabOrderResponse:
        id = request.id
        auth_context = request.auth_context
        body = self._merge(self._creds, {"id": id, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "get-lab-order"), body)
        return HealthieGetLabOrderResponse.from_dict(raw)

    def create_lab_order(self, request: HealthieCreateLabOrderRequest) -> HealthieCreateLabOrderResponse:
        input = request.input
        auth_context = request.auth_context
        body = self._merge(self._creds, {"input": input, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "create-lab-order"), body)
        return HealthieCreateLabOrderResponse.from_dict(raw)

    def create_rupa_order(self, request: HealthieCreateRupaOrderRequest) -> HealthieCreateRupaOrderResponse:
        client_id = request.client_id
        auth_context = request.auth_context
        body = self._merge(self._creds, {"client_id": client_id, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "create-rupa-order"), body)
        return HealthieCreateRupaOrderResponse.from_dict(raw)

    def update_lab_order(self, request: HealthieUpdateLabOrderRequest) -> HealthieUpdateLabOrderResponse:
        input = request.input
        auth_context = request.auth_context
        body = self._merge(self._creds, {"input": input, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "update-lab-order"), body)
        return HealthieUpdateLabOrderResponse.from_dict(raw)

    def get_lab_result(self, request: HealthieGetLabResultRequest) -> HealthieGetLabResultResponse:
        id = request.id
        auth_context = request.auth_context
        body = self._merge(self._creds, {"id": id, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "get-lab-result"), body)
        return HealthieGetLabResultResponse.from_dict(raw)

    def get_pharmacy(self, request: HealthieGetPharmacyRequest) -> HealthieGetPharmacyResponse:
        pharmacy_id = request.pharmacy_id
        auth_context = request.auth_context
        body = self._merge(self._creds, {"pharmacy_id": pharmacy_id, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "get-pharmacy"), body)
        return HealthieGetPharmacyResponse.from_dict(raw)

    def search_pharmacies(self, request: HealthieSearchPharmaciesRequest) -> HealthieSearchPharmaciesResponse:
        name = request.name
        city = request.city
        state = request.state
        zip = request.zip
        address = request.address
        ncpdp_id = request.ncpdp_id
        phone_or_fax = request.phone_or_fax
        specialties = request.specialties
        auth_context = request.auth_context
        body = self._merge(
            self._creds,
            {
                "name": name,
                "city": city,
                "state": state,
                "zip": zip,
                "address": address,
                "ncpdp_id": ncpdp_id,
                "phone_or_fax": phone_or_fax,
                "specialties": specialties,
                "auth_context": auth_context,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "search-pharmacies"), body)
        return HealthieSearchPharmaciesResponse.from_dict(raw)

    def add_pharmacy(self, request: HealthieAddPharmacyRequest) -> HealthieAddPharmacyResponse:
        input = request.input
        auth_context = request.auth_context
        body = self._merge(self._creds, {"input": input, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "add-pharmacy"), body)
        return HealthieAddPharmacyResponse.from_dict(raw)

    def get_patient_default_pharmacy(
        self, request: HealthieGetPatientDefaultPharmacyRequest
    ) -> HealthieGetPatientDefaultPharmacyResponse:
        patient_id = request.patient_id
        auth_context = request.auth_context
        body = self._merge(self._creds, {"patient_id": patient_id, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "get-patient-default-pharmacy"), body)
        return HealthieGetPatientDefaultPharmacyResponse.from_dict(raw)

    def get_organization_detailed(
        self, request: HealthieGetOrganizationDetailedRequest
    ) -> HealthieGetOrganizationDetailedResponse:
        id = request.id
        auth_context = request.auth_context
        body = self._merge(self._creds, {"id": id, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "get-organization-detailed"), body)
        return HealthieGetOrganizationDetailedResponse.from_dict(raw)

    def list_organization_members(
        self, request: HealthieListOrganizationMembersRequest
    ) -> HealthieListOrganizationMembersResponse:
        keywords = request.keywords
        sort_by = request.sort_by
        offset = request.offset
        page_size = request.page_size
        licensed_in_state = request.licensed_in_state
        conversation_id = request.conversation_id
        auth_context = request.auth_context
        body = self._merge(
            self._creds,
            {
                "keywords": keywords,
                "sort_by": sort_by,
                "offset": offset,
                "page_size": page_size,
                "licensed_in_state": licensed_in_state,
                "conversation_id": conversation_id,
                "auth_context": auth_context,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "list-organization-members"), body)
        return HealthieListOrganizationMembersResponse.from_dict(raw)

    def create_organization_membership(
        self, request: HealthieCreateOrganizationMembershipRequest
    ) -> HealthieCreateOrganizationMembershipResponse:
        input = request.input
        auth_context = request.auth_context
        body = self._merge(self._creds, {"input": input, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "create-organization-membership"), body)
        return HealthieCreateOrganizationMembershipResponse.from_dict(raw)

    def update_organization_membership(
        self, request: HealthieUpdateOrganizationMembershipRequest
    ) -> HealthieUpdateOrganizationMembershipResponse:
        input = request.input
        auth_context = request.auth_context
        body = self._merge(self._creds, {"input": input, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "update-organization-membership"), body)
        return HealthieUpdateOrganizationMembershipResponse.from_dict(raw)

    def delete_organization_membership(
        self, request: HealthieDeleteOrganizationMembershipRequest
    ) -> HealthieDeleteOrganizationMembershipResponse:
        id = request.id
        auth_context = request.auth_context
        body = self._merge(self._creds, {"id": id, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "delete-organization-membership"), body)
        return HealthieDeleteOrganizationMembershipResponse.from_dict(raw)

    def get_organization(self, request: HealthieGetOrganizationRequest) -> HealthieGetOrganizationResponse:
        keywords = request.keywords
        body = self._merge(self._creds, {"keywords": keywords})
        raw = self._post_raw(self._make_path(_SLUG, "get-organization"), body)
        return HealthieGetOrganizationResponse.from_dict(raw)

    def get_dietitian_id(self, request: HealthieGetDietitianIdRequest) -> HealthieGetDietitianIdResponse:
        keywords = request.keywords
        body = self._merge(self._creds, {"keywords": keywords})
        raw = self._post_raw(self._make_path(_SLUG, "get-dietitian-id"), body)
        return HealthieGetDietitianIdResponse.from_dict(raw)

    def get_organization_members(self) -> HealthieGetOrganizationMembersResponse:
        body = dict(self._creds)
        raw = self._post_raw(self._make_path(_SLUG, "get-organization-members"), body)
        return HealthieGetOrganizationMembersResponse.from_dict(raw)

    def get_provider(self, request: HealthieGetProviderRequest) -> HealthieGetProviderResponse:
        provider_id = request.provider_id
        body = self._merge(self._creds, {"provider_id": provider_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-provider"), body)
        return HealthieGetProviderResponse.from_dict(raw)

    def get_user_group(self, request: HealthieGetUserGroupRequest) -> HealthieGetUserGroupResponse:
        id = request.id
        auth_context = request.auth_context
        body = self._merge(self._creds, {"id": id, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "get-user-group"), body)
        return HealthieGetUserGroupResponse.from_dict(raw)

    def get_user_groups(self, request: HealthieGetUserGroupsRequest) -> HealthieGetUserGroupsResponse:
        keywords = request.keywords
        sort_by = request.sort_by
        offset = request.offset
        should_paginate = request.should_paginate
        auth_context = request.auth_context
        body = self._merge(
            self._creds,
            {
                "keywords": keywords,
                "sort_by": sort_by,
                "offset": offset,
                "should_paginate": should_paginate,
                "auth_context": auth_context,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-user-groups"), body)
        return HealthieGetUserGroupsResponse.from_dict(raw)

    def create_user_group(self, request: HealthieCreateUserGroupRequest) -> HealthieCreateUserGroupResponse:
        name = request.name
        auth_context = request.auth_context
        body = self._merge(self._creds, {"name": name, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "create-user-group"), body)
        return HealthieCreateUserGroupResponse.from_dict(raw)

    def update_user_group(self, request: HealthieUpdateUserGroupRequest) -> HealthieUpdateUserGroupResponse:
        input = request.input
        auth_context = request.auth_context
        body = self._merge(self._creds, {"input": input, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "update-user-group"), body)
        return HealthieUpdateUserGroupResponse.from_dict(raw)

    def delete_user_group(self, request: HealthieDeleteUserGroupRequest) -> HealthieDeleteUserGroupResponse:
        id = request.id
        group_to_receive_clients = request.group_to_receive_clients
        auth_context = request.auth_context
        body = self._merge(
            self._creds, {"id": id, "group_to_receive_clients": group_to_receive_clients, "auth_context": auth_context}
        )
        raw = self._post_raw(self._make_path(_SLUG, "delete-user-group"), body)
        return HealthieDeleteUserGroupResponse.from_dict(raw)

    def get_tags(self, request: HealthieGetTagsRequest) -> HealthieGetTagsResponse:
        auth_context = request.auth_context
        body = self._merge(self._creds, {"auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "get-tags"), body)
        return HealthieGetTagsResponse.from_dict(raw)

    def create_tag(self, request: HealthieCreateTagRequest) -> HealthieCreateTagResponse:
        name = request.name
        taggable_user_id = request.taggable_user_id
        auth_context = request.auth_context
        body = self._merge(
            self._creds, {"name": name, "taggable_user_id": taggable_user_id, "auth_context": auth_context}
        )
        raw = self._post_raw(self._make_path(_SLUG, "create-tag"), body)
        return HealthieCreateTagResponse.from_dict(raw)

    def update_tag(self, request: HealthieUpdateTagRequest) -> HealthieUpdateTagResponse:
        id = request.id
        name = request.name
        auth_context = request.auth_context
        body = self._merge(self._creds, {"id": id, "name": name, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "update-tag"), body)
        return HealthieUpdateTagResponse.from_dict(raw)

    def delete_tag(self, request: HealthieDeleteTagRequest) -> HealthieDeleteTagResponse:
        id = request.id
        auth_context = request.auth_context
        body = self._merge(self._creds, {"id": id, "auth_context": auth_context})
        raw = self._post_raw(self._make_path(_SLUG, "delete-tag"), body)
        return HealthieDeleteTagResponse.from_dict(raw)

    def bulk_apply_tags(self, request: HealthieBulkApplyTagsRequest) -> HealthieBulkApplyTagsResponse:
        tag_ids = request.tag_ids
        taggable_user_id = request.taggable_user_id
        auth_context = request.auth_context
        body = self._merge(
            self._creds, {"tag_ids": tag_ids, "taggable_user_id": taggable_user_id, "auth_context": auth_context}
        )
        raw = self._post_raw(self._make_path(_SLUG, "bulk-apply-tags"), body)
        return HealthieBulkApplyTagsResponse.from_dict(raw)

    def remove_applied_tag(self, request: HealthieRemoveAppliedTagRequest) -> HealthieRemoveAppliedTagResponse:
        tag_id = request.tag_id
        taggable_user_id = request.taggable_user_id
        auth_context = request.auth_context
        body = self._merge(
            self._creds, {"tag_id": tag_id, "taggable_user_id": taggable_user_id, "auth_context": auth_context}
        )
        raw = self._post_raw(self._make_path(_SLUG, "remove-applied-tag"), body)
        return HealthieRemoveAppliedTagResponse.from_dict(raw)
