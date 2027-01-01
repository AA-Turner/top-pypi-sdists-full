from __future__ import annotations

from typing import Literal

from ...models.base import JsonValue, to_api_dict
from ..base import ConnectorClient
from .generated_requests import (
    AthenaAddEncounterReasonRequest,
    AthenaAddLabResultDocumentRequest,
    AthenaAddPreferredPharmacyRequest,
    AthenaAnswerHealthQuestionRequest,
    AthenaBookAppointmentRequest,
    AthenaCancelAppointmentRequest,
    AthenaCheckInPatientRequest,
    AthenaCreateAllergyRequest,
    AthenaCreateAppointmentNoteRequest,
    AthenaCreateAppointmentRequest,
    AthenaCreateConsentRequest,
    AthenaCreateEligibilityBenefitDetailsRequest,
    AthenaCreateEncounterDiagnosisRequest,
    AthenaCreateEncounterDocumentRequest,
    AthenaCreateFamilyHistoryRequest,
    AthenaCreateImmunizationRequest,
    AthenaCreateInsurancePackageRequest,
    AthenaCreateInsuranceRequest,
    AthenaCreateLabOrderRequest,
    AthenaCreateMedicationRequest,
    AthenaCreateOpenAppointmentSlotRequest,
    AthenaCreatePatientRequest,
    AthenaCreateProblemRequest,
    AthenaCreateProcedureRequest,
    AthenaCreateSocialHistoryRequest,
    AthenaCreateTelehealthDeeplinkRequest,
    AthenaCreateVitalRequest,
    AthenaDeleteEncounterDiagnosisRequest,
    AthenaDeleteEncounterDocumentRequest,
    AthenaDeleteImagingResultDocumentRequest,
    AthenaDeleteInsuranceCardRequest,
    AthenaDeleteInsurancePackageRequest,
    AthenaDeleteMedicationRequest,
    AthenaDeletePreferredPharmacyRequest,
    AthenaDeleteVaccineRequest,
    AthenaEnhancedBestMatchPatientsByEmailRequest,
    AthenaEnhancedBestMatchPatientsRequest,
    AthenaExportCertifiedCcdaRequest,
    AthenaGetAppointmentDetailsRequest,
    AthenaGetAppointmentEncounterSummaryRequest,
    AthenaGetAssessPlanCarePlanRequest,
    AthenaGetBookedAppointmentsRequest,
    AthenaGetCareTeamCarePlanRequest,
    AthenaGetCareTeamRequest,
    AthenaGetClaimRequest,
    AthenaGetClinicalDocumentXmlRequest,
    AthenaGetClinicalProviderRequest,
    AthenaGetDefaultPharmacyRequest,
    AthenaGetDepartmentRequest,
    AthenaGetDriversLicenseRequest,
    AthenaGetEligibilityBenefitDetailsRequest,
    AthenaGetEncounterAssessmentRequest,
    AthenaGetEncounterHpiRequest,
    AthenaGetEncounterRequest,
    AthenaGetEncounterSummaryRequest,
    AthenaGetFhirResourceBinaryRequest,
    AthenaGetFhirResourceRequest,
    AthenaGetGpalRequest,
    AthenaGetGynHistoryRequest,
    AthenaGetHpiTemplatesRequest,
    AthenaGetImagingResultDocumentRequest,
    AthenaGetImagingResultOriginalDocumentRequest,
    AthenaGetInsuranceCardRequest,
    AthenaGetInsurancePackagesRequest,
    AthenaGetLabResultOriginalDocumentRequest,
    AthenaGetLabResultRequest,
    AthenaGetPatientCcdaRequest,
    AthenaGetPatientPhotoRequest,
    AthenaGetPatientRequest,
    AthenaGetPerinatalHistoryRequest,
    AthenaGetPortalAccessRequest,
    AthenaGetPreferredPharmacyRequest,
    AthenaGetPrescriptionCardImageRequest,
    AthenaGetProviderRequest,
    AthenaGetQuestionnaireScreenersEncounterRequest,
    AthenaGetQuestionnaireScreenersRequest,
    AthenaGetReviewOfSystemsRequest,
    AthenaGetSoapNotesRequest,
    AthenaGetSocialHistoryTemplatesRequest,
    AthenaGetVitalsConfigurationRequest,
    AthenaListAdministeredQuestionnaireScreenersRequest,
    AthenaListAllergiesRequest,
    AthenaListAppointmentsRequest,
    AthenaListAppointmentTypesRequest,
    AthenaListCancerCasesRequest,
    AthenaListCarePlansRequest,
    AthenaListClosedClaimsRequest,
    AthenaListConfiguredEncounterReasonsRequest,
    AthenaListConsentsRequest,
    AthenaListDocumentsRequest,
    AthenaListEncounterDiagnosesRequest,
    AthenaListEncounterDocumentsRequest,
    AthenaListEncounterOrdersRequest,
    AthenaListEncounterReasonsRequest,
    AthenaListEncountersForPatientRequest,
    AthenaListFamilyHistoryRequest,
    AthenaListHealthHistoryRequest,
    AthenaListImagingResultDocumentsRequest,
    AthenaListImmunizationsFhirRequest,
    AthenaListImmunizationsRequest,
    AthenaListInboxMessagesRequest,
    AthenaListInsuranceRequest,
    AthenaListLabAnalytesRequest,
    AthenaListLabResultDocumentsRequest,
    AthenaListLabResultsRequest,
    AthenaListMedicalHistoryQuestionsRequest,
    AthenaListMedicationChangesRequest,
    AthenaListMedicationsRequest,
    AthenaListOpenClaimsDetailedRequest,
    AthenaListOpenClaimsRequest,
    AthenaListPatientAppointmentsRequest,
    AthenaListPatientsByCustomFieldRequest,
    AthenaListPatientsByDepartmentRequest,
    AthenaListPatientsByLastUpdatedRangeRequest,
    AthenaListPatientsRequest,
    AthenaListPhysicalTherapyEpisodesRequest,
    AthenaListPrescriptionsRequest,
    AthenaListProblemChangesRequest,
    AthenaListProblemsRequest,
    AthenaListProceduresRequest,
    AthenaListReferralsRequest,
    AthenaListSentMessagesRequest,
    AthenaListSocialHistoryRequest,
    AthenaListSurgicalHistoryRequest,
    AthenaListVitalsCcdaRequest,
    AthenaListVitalsRequest,
    AthenaRetrieveAvailableAppointmentSlotsRequest,
    AthenaSearchAllergensRequest,
    AthenaSearchClinicalProvidersRequest,
    AthenaSearchMedicationsRequest,
    AthenaSearchPatientsRequest,
    AthenaSendSecureMessageRequest,
    AthenaSetDefaultPharmacyRequest,
    AthenaSetEncounterReasonNoteRequest,
    AthenaSubmitOrderRequest,
    AthenaSubmitQuestionnaireScreenerRequest,
    AthenaSubmitScreenerQuestionnaireEncounterRequest,
    AthenaSubscribeMedicationChangesRequest,
    AthenaUpdateAllergiesRequest,
    AthenaUpdateAppointmentCustomFieldRequest,
    AthenaUpdateDriversLicenseRequest,
    AthenaUpdateEncounterAssessmentRequest,
    AthenaUpdateEncounterDiagnosisRequest,
    AthenaUpdateEncounterHpiRequest,
    AthenaUpdateInsuranceCardRequest,
    AthenaUpdateMedicationRequest,
    AthenaUpdateMedicationsSectionRequest,
    AthenaUpdatePatientCcdaRequest,
    AthenaUpdatePatientRequest,
    AthenaUpdateProblemsSectionRequest,
    AthenaUpdateReviewOfSystemsRequest,
    AthenaUpdateSoapNoteRequest,
    AthenaUpdateVaccineRequest,
    AthenaUpdateVitalRequest,
    AthenaUploadDocumentRequest,
    AthenaUploadImagingResultDocumentRequest,
    AthenaUploadInsuranceCardRequest,
    AthenaUploadPatientPhotoRequest,
    AthenaUploadPrescriptionCardImageRequest,
)
from .models import (
    AthenaHealthAddEncounterReasonResponse,
    AthenaHealthAddLabResultDocumentResponse,
    AthenaHealthAddPreferredPharmacyResponse,
    AthenaHealthAnswerHealthQuestionResponse,
    AthenaHealthBookAppointmentResponse,
    AthenaHealthCancelAppointmentResponse,
    AthenaHealthCheckInPatientResponse,
    AthenaHealthCreateAllergyResponse,
    AthenaHealthCreateAppointmentNoteResponse,
    AthenaHealthCreateAppointmentResponse,
    AthenaHealthCreateConsentResponse,
    AthenaHealthCreateEligibilityBenefitDetailsResponse,
    AthenaHealthCreateEncounterDiagnosisResponse,
    AthenaHealthCreateEncounterDocumentResponse,
    AthenaHealthCreateFamilyHistoryResponse,
    AthenaHealthCreateImmunizationResponse,
    AthenaHealthCreateInsurancePackageResponse,
    AthenaHealthCreateInsuranceResponse,
    AthenaHealthCreateLabOrderResponse,
    AthenaHealthCreateMedicationResponse,
    AthenaHealthCreateOpenAppointmentSlotResponse,
    AthenaHealthCreatePatientResponse,
    AthenaHealthCreateProblemResponse,
    AthenaHealthCreateProcedureResponse,
    AthenaHealthCreateSocialHistoryResponse,
    AthenaHealthCreateTelehealthDeeplinkResponse,
    AthenaHealthCreateVitalResponse,
    AthenaHealthDeleteEncounterDiagnosisResponse,
    AthenaHealthDeleteEncounterDocumentResponse,
    AthenaHealthDeleteImagingResultDocumentResponse,
    AthenaHealthDeleteInsuranceCardResponse,
    AthenaHealthDeleteInsurancePackageResponse,
    AthenaHealthDeleteMedicationResponse,
    AthenaHealthDeletePreferredPharmacyResponse,
    AthenaHealthDeleteVaccineResponse,
    AthenaHealthEnhancedBestMatchPatientsByEmailResponse,
    AthenaHealthEnhancedBestMatchPatientsResponse,
    AthenaHealthExportCertifiedCcdaResponse,
    AthenaHealthGetAppointmentDetailsResponse,
    AthenaHealthGetAppointmentEncounterSummaryResponse,
    AthenaHealthGetAppointmentSlotSubscriptionResponse,
    AthenaHealthGetAssessPlanCarePlanResponse,
    AthenaHealthGetAvailableMessageTypesResponse,
    AthenaHealthGetBookedAppointmentsResponse,
    AthenaHealthGetCareTeamCarePlanResponse,
    AthenaHealthGetCareTeamResponse,
    AthenaHealthGetClaimResponse,
    AthenaHealthGetClinicalDocumentXmlResponse,
    AthenaHealthGetClinicalProviderResponse,
    AthenaHealthGetDefaultPharmacyResponse,
    AthenaHealthGetDepartmentResponse,
    AthenaHealthGetDriversLicenseResponse,
    AthenaHealthGetEligibilityBenefitDetailsResponse,
    AthenaHealthGetEncounterAssessmentResponse,
    AthenaHealthGetEncounterHpiResponse,
    AthenaHealthGetEncounterResponse,
    AthenaHealthGetEncounterSummaryResponse,
    AthenaHealthGetFhirResourceBinaryResponse,
    AthenaHealthGetFhirResourceResponse,
    AthenaHealthGetGenderIdentityFieldsResponse,
    AthenaHealthGetGpalResponse,
    AthenaHealthGetGynHistoryQuestionConfigurationResponse,
    AthenaHealthGetGynHistoryResponse,
    AthenaHealthGetHpiTemplatesResponse,
    AthenaHealthGetImagingResultDocumentResponse,
    AthenaHealthGetImagingResultOriginalDocumentResponse,
    AthenaHealthGetInsuranceCardResponse,
    AthenaHealthGetInsurancePackagesResponse,
    AthenaHealthGetLabResultOriginalDocumentResponse,
    AthenaHealthGetLabResultResponse,
    AthenaHealthGetMedicationChangeEventsResponse,
    AthenaHealthGetMedicationChangeSubscriptionResponse,
    AthenaHealthGetPatientCcdaResponse,
    AthenaHealthGetPatientChangeEventsResponse,
    AthenaHealthGetPatientChangeSubscriptionResponse,
    AthenaHealthGetPatientPhotoResponse,
    AthenaHealthGetPatientResponse,
    AthenaHealthGetPatientSearchTypesResponse,
    AthenaHealthGetPerinatalHistoryResponse,
    AthenaHealthGetPortalAccessResponse,
    AthenaHealthGetPracticeInfoResponse,
    AthenaHealthGetPreferredPharmacyResponse,
    AthenaHealthGetPrescriptionCardImageResponse,
    AthenaHealthGetProblemChangeEventsResponse,
    AthenaHealthGetProblemChangeSubscriptionResponse,
    AthenaHealthGetProviderResponse,
    AthenaHealthGetQuestionnaireScreenersEncounterResponse,
    AthenaHealthGetQuestionnaireScreenersResponse,
    AthenaHealthGetRecipientClassesResponse,
    AthenaHealthGetReviewOfSystemsResponse,
    AthenaHealthGetSoapNotesResponse,
    AthenaHealthGetSocialHistoryTemplatesResponse,
    AthenaHealthGetTopInsurancePackagesResponse,
    AthenaHealthGetVitalsConfigurationResponse,
    AthenaHealthListAdministeredQuestionnaireScreenersResponse,
    AthenaHealthListAllergiesResponse,
    AthenaHealthListAllergyReactionsResponse,
    AthenaHealthListAppointmentConfirmationStatusesResponse,
    AthenaHealthListAppointmentsResponse,
    AthenaHealthListAppointmentTypesResponse,
    AthenaHealthListCancerCasesResponse,
    AthenaHealthListCarePlansResponse,
    AthenaHealthListChangedPatientsResponse,
    AthenaHealthListClosedClaimsResponse,
    AthenaHealthListConfiguredEncounterReasonsResponse,
    AthenaHealthListConsentsResponse,
    AthenaHealthListDepartmentsResponse,
    AthenaHealthListDocumentsResponse,
    AthenaHealthListEncounterDiagnosesResponse,
    AthenaHealthListEncounterDocumentsResponse,
    AthenaHealthListEncounterOrdersResponse,
    AthenaHealthListEncounterReasonsResponse,
    AthenaHealthListEncountersForPatientResponse,
    AthenaHealthListEthnicitiesResponse,
    AthenaHealthListExistingPatientAppointmentReasonsResponse,
    AthenaHealthListFamilyHistoryResponse,
    AthenaHealthListHealthHistoryResponse,
    AthenaHealthListImagingResultDocumentsResponse,
    AthenaHealthListImmunizationsFhirResponse,
    AthenaHealthListImmunizationsResponse,
    AthenaHealthListInboxMessagesResponse,
    AthenaHealthListInsuranceResponse,
    AthenaHealthListLabAnalytesResponse,
    AthenaHealthListLabResultDocumentsResponse,
    AthenaHealthListLabResultsResponse,
    AthenaHealthListMedicalHistoryQuestionsResponse,
    AthenaHealthListMedicationChangesResponse,
    AthenaHealthListMedicationsResponse,
    AthenaHealthListNewPatientAppointmentReasonsResponse,
    AthenaHealthListOpenClaimsDetailedResponse,
    AthenaHealthListOpenClaimsResponse,
    AthenaHealthListPatientAppointmentReasonsResponse,
    AthenaHealthListPatientAppointmentsResponse,
    AthenaHealthListPatientsByCustomFieldResponse,
    AthenaHealthListPatientsByDepartmentResponse,
    AthenaHealthListPatientsByLastUpdatedRangeResponse,
    AthenaHealthListPatientsResponse,
    AthenaHealthListPhysicalTherapyEpisodesResponse,
    AthenaHealthListPrescriptionsResponse,
    AthenaHealthListProblemChangesResponse,
    AthenaHealthListProblemsResponse,
    AthenaHealthListProceduresResponse,
    AthenaHealthListProvidersResponse,
    AthenaHealthListQuestionnaireScreenersResponse,
    AthenaHealthListRacesResponse,
    AthenaHealthListReferralsResponse,
    AthenaHealthListSentMessagesResponse,
    AthenaHealthListSocialHistoryQuestionsResponse,
    AthenaHealthListSocialHistoryResponse,
    AthenaHealthListSurgicalHistoryResponse,
    AthenaHealthListVitalsCcdaResponse,
    AthenaHealthListVitalsResponse,
    AthenaHealthRetrieveAvailableAppointmentSlotsResponse,
    AthenaHealthSearchAllergensResponse,
    AthenaHealthSearchClinicalProvidersResponse,
    AthenaHealthSearchMedicationsResponse,
    AthenaHealthSearchPatientsResponse,
    AthenaHealthSendSecureMessageResponse,
    AthenaHealthSetDefaultPharmacyResponse,
    AthenaHealthSetEncounterReasonNoteResponse,
    AthenaHealthSubmitOrderResponse,
    AthenaHealthSubmitQuestionnaireScreenerResponse,
    AthenaHealthSubmitScreenerQuestionnaireEncounterResponse,
    AthenaHealthSubscribeAppointmentSlotsResponse,
    AthenaHealthSubscribeMedicationChangesResponse,
    AthenaHealthUnsubscribeMedicationChangesResponse,
    AthenaHealthUpdateAllergiesResponse,
    AthenaHealthUpdateAppointmentCustomFieldResponse,
    AthenaHealthUpdateDriversLicenseResponse,
    AthenaHealthUpdateEncounterAssessmentResponse,
    AthenaHealthUpdateEncounterDiagnosisResponse,
    AthenaHealthUpdateEncounterHpiResponse,
    AthenaHealthUpdateInsuranceCardResponse,
    AthenaHealthUpdateMedicationResponse,
    AthenaHealthUpdateMedicationsSectionResponse,
    AthenaHealthUpdatePatientCcdaResponse,
    AthenaHealthUpdatePatientResponse,
    AthenaHealthUpdateProblemsSectionResponse,
    AthenaHealthUpdateReviewOfSystemsResponse,
    AthenaHealthUpdateSoapNoteResponse,
    AthenaHealthUpdateVaccineResponse,
    AthenaHealthUpdateVitalResponse,
    AthenaHealthUploadDocumentResponse,
    AthenaHealthUploadImagingResultDocumentResponse,
    AthenaHealthUploadInsuranceCardResponse,
    AthenaHealthUploadPatientPhotoResponse,
    AthenaHealthUploadPrescriptionCardImageResponse,
)

#: Slug used in every gateway path for this connector.
_SLUG = "athena-health"


class AthenaHealthClient(ConnectorClient):
    """SDK client for the Athena Health connector."""

    def __init__(
        self,
        gateway_url: str,
        *,
        secret_key: str,
        practice_id: str,
        department_id: str,
        provider_id: str,
        mode: Literal["sandbox", "live"] = "sandbox",
        access_token: str | None = None,
        timeout: float = 30.0,
    ) -> None:
        super().__init__(gateway_url, access_token=access_token, timeout=timeout)
        self._require_credentials(
            "athena_health",
            secret_key=secret_key,
            practice_id=practice_id,
            department_id=department_id,
            provider_id=provider_id,
        )
        self._validate_mode(mode)
        self._creds: dict[str, JsonValue] = {
            "secret_key": secret_key,
            "practice_id": practice_id,
            "department_id": department_id,
            "provider_id": provider_id,
            "mode": mode,
        }

    def search_patients(self, request: AthenaSearchPatientsRequest) -> AthenaHealthSearchPatientsResponse:
        first_name = request.first_name
        last_name = request.last_name
        dob = request.dob
        gender = request.gender
        home_phone = request.home_phone
        mobile_phone = request.mobile_phone
        ssn = request.ssn
        email = request.email
        limit = request.limit
        body = self._merge(
            self._creds,
            {
                "first_name": first_name,
                "last_name": last_name,
                "dob": dob,
                "gender": gender,
                "home_phone": home_phone,
                "mobile_phone": mobile_phone,
                "ssn": ssn,
                "email": email,
                "limit": limit,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "search-patients"), body)
        return AthenaHealthSearchPatientsResponse.from_dict(raw)

    def get_patient(self, request: AthenaGetPatientRequest) -> AthenaHealthGetPatientResponse:
        patient_id = request.patient_id
        body = self._merge(self._creds, {"patient_id": patient_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-patient"), body)
        return AthenaHealthGetPatientResponse.from_dict(raw)

    def create_patient(self, request: AthenaCreatePatientRequest) -> AthenaHealthCreatePatientResponse:
        first_name = request.first_name
        last_name = request.last_name
        date_of_birth = request.date_of_birth
        sex_at_birth = request.sex_at_birth
        department_id = request.department_id
        email = request.email
        home_phone = request.home_phone
        mobile_phone = request.mobile_phone
        ssn = request.ssn
        street_address = request.street_address
        city = request.city
        state = request.state
        zip_code = request.zip_code
        body = self._merge(
            self._creds,
            {
                "first_name": first_name,
                "last_name": last_name,
                "date_of_birth": date_of_birth,
                "sex_at_birth": sex_at_birth,
                "department_id": department_id,
                "email": email,
                "home_phone": home_phone,
                "mobile_phone": mobile_phone,
                "ssn": ssn,
                "street_address": street_address,
                "city": city,
                "state": state,
                "zip_code": zip_code,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "create-patient"), body)
        return AthenaHealthCreatePatientResponse.from_dict(raw)

    def update_patient(self, request: AthenaUpdatePatientRequest) -> AthenaHealthUpdatePatientResponse:
        # ``request.extra`` carries genuinely vendor-opaque athenahealth patient
        # fields (JsonValue fallback per models/base.py); flattened into the body
        # so the gateway forwards them alongside the typed fields.
        payload = to_api_dict(request) or {}
        extra = payload.pop("extra", None)
        if isinstance(extra, dict):
            payload.update(extra)
        body = self._merge(self._creds, payload)
        raw = self._post_raw(self._make_path(_SLUG, "update-patient"), body)
        return AthenaHealthUpdatePatientResponse.from_dict(raw)

    def enhanced_best_match_patients(
        self, request: AthenaEnhancedBestMatchPatientsRequest
    ) -> AthenaHealthEnhancedBestMatchPatientsResponse:
        first_name = request.first_name
        last_name = request.last_name
        dob = request.dob
        body = self._merge(self._creds, {"first_name": first_name, "last_name": last_name, "dob": dob})
        raw = self._post_raw(self._make_path(_SLUG, "enhanced-best-match-patients"), body)
        return AthenaHealthEnhancedBestMatchPatientsResponse.from_dict(raw)

    def enhanced_best_match_patients_by_email(
        self, request: AthenaEnhancedBestMatchPatientsByEmailRequest
    ) -> AthenaHealthEnhancedBestMatchPatientsByEmailResponse:
        email = request.email
        first_name = request.first_name
        last_name = request.last_name
        dob = request.dob
        body = self._merge(self._creds, {"email": email, "first_name": first_name, "last_name": last_name, "dob": dob})
        raw = self._post_raw(self._make_path(_SLUG, "enhanced-best-match-patients-by-email"), body)
        return AthenaHealthEnhancedBestMatchPatientsByEmailResponse.from_dict(raw)

    def list_patients_by_custom_field(
        self, request: AthenaListPatientsByCustomFieldRequest
    ) -> AthenaHealthListPatientsByCustomFieldResponse:
        custom_field_id = request.custom_field_id
        custom_field_value = request.custom_field_value
        limit = request.limit
        offset = request.offset
        body = self._merge(
            self._creds,
            {
                "custom_field_id": custom_field_id,
                "custom_field_value": custom_field_value,
                "limit": limit,
                "offset": offset,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "list-patients-by-custom-field"), body)
        return AthenaHealthListPatientsByCustomFieldResponse.from_dict(raw)

    def list_patients(self, request: AthenaListPatientsRequest) -> AthenaHealthListPatientsResponse:
        first_name = request.first_name
        last_name = request.last_name
        dob = request.dob
        body = self._merge(self._creds, {"first_name": first_name, "last_name": last_name, "dob": dob})
        raw = self._post_raw(self._make_path(_SLUG, "list-patients"), body)
        return AthenaHealthListPatientsResponse.from_dict(raw)

    def list_patients_by_department(
        self, request: AthenaListPatientsByDepartmentRequest
    ) -> AthenaHealthListPatientsByDepartmentResponse:
        department_id = request.department_id
        limit = request.limit
        max_pages = request.max_pages
        body = self._merge(self._creds, {"department_id": department_id, "limit": limit, "max_pages": max_pages})
        raw = self._post_raw(self._make_path(_SLUG, "list-patients-by-department"), body)
        return AthenaHealthListPatientsByDepartmentResponse.from_dict(raw)

    def list_patients_by_last_updated_range(
        self, request: AthenaListPatientsByLastUpdatedRangeRequest
    ) -> AthenaHealthListPatientsByLastUpdatedRangeResponse:
        start = request.start
        end = request.end
        department_id = request.department_id
        limit = request.limit
        max_pages = request.max_pages
        body = self._merge(
            self._creds,
            {"start": start, "end": end, "department_id": department_id, "limit": limit, "max_pages": max_pages},
        )
        raw = self._post_raw(self._make_path(_SLUG, "list-patients-by-last-updated-range"), body)
        return AthenaHealthListPatientsByLastUpdatedRangeResponse.from_dict(raw)

    def get_gender_identity_fields(self) -> AthenaHealthGetGenderIdentityFieldsResponse:
        body = dict(self._creds)
        raw = self._post_raw(self._make_path(_SLUG, "get-gender-identity-fields"), body)
        return AthenaHealthGetGenderIdentityFieldsResponse.from_dict(raw)

    def get_patient_search_types(self) -> AthenaHealthGetPatientSearchTypesResponse:
        body = dict(self._creds)
        raw = self._post_raw(self._make_path(_SLUG, "get-patient-search-types"), body)
        return AthenaHealthGetPatientSearchTypesResponse.from_dict(raw)

    def get_patient_change_events(self) -> AthenaHealthGetPatientChangeEventsResponse:
        body = dict(self._creds)
        raw = self._post_raw(self._make_path(_SLUG, "get-patient-change-events"), body)
        return AthenaHealthGetPatientChangeEventsResponse.from_dict(raw)

    def get_patient_change_subscription(self) -> AthenaHealthGetPatientChangeSubscriptionResponse:
        body = dict(self._creds)
        raw = self._post_raw(self._make_path(_SLUG, "get-patient-change-subscription"), body)
        return AthenaHealthGetPatientChangeSubscriptionResponse.from_dict(raw)

    def list_changed_patients(self) -> AthenaHealthListChangedPatientsResponse:
        body = dict(self._creds)
        raw = self._post_raw(self._make_path(_SLUG, "list-changed-patients"), body)
        return AthenaHealthListChangedPatientsResponse.from_dict(raw)

    def list_races(self) -> AthenaHealthListRacesResponse:
        body = dict(self._creds)
        raw = self._post_raw(self._make_path(_SLUG, "list-races"), body)
        return AthenaHealthListRacesResponse.from_dict(raw)

    def list_ethnicities(self) -> AthenaHealthListEthnicitiesResponse:
        body = dict(self._creds)
        raw = self._post_raw(self._make_path(_SLUG, "list-ethnicities"), body)
        return AthenaHealthListEthnicitiesResponse.from_dict(raw)

    def search_allergens(self, request: AthenaSearchAllergensRequest) -> AthenaHealthSearchAllergensResponse:
        search_value = request.search_value
        body = self._merge(self._creds, {"search_value": search_value})
        raw = self._post_raw(self._make_path(_SLUG, "search-allergens"), body)
        return AthenaHealthSearchAllergensResponse.from_dict(raw)

    def list_allergy_reactions(self) -> AthenaHealthListAllergyReactionsResponse:
        body = dict(self._creds)
        raw = self._post_raw(self._make_path(_SLUG, "list-allergy-reactions"), body)
        return AthenaHealthListAllergyReactionsResponse.from_dict(raw)

    def list_allergies(self, request: AthenaListAllergiesRequest) -> AthenaHealthListAllergiesResponse:
        patient_id = request.patient_id
        department_id = request.department_id
        body = self._merge(self._creds, {"patient_id": patient_id, "department_id": department_id})
        raw = self._post_raw(self._make_path(_SLUG, "list-allergies"), body)
        return AthenaHealthListAllergiesResponse.from_dict(raw)

    def create_allergy(self, request: AthenaCreateAllergyRequest) -> AthenaHealthCreateAllergyResponse:
        patient_id = request.patient_id
        allergen_id = request.allergen_id
        allergen_name = request.allergen_name
        onset_date = request.onset_date
        reactions = request.reactions
        department_id = request.department_id
        body = self._merge(
            self._creds,
            {
                "patient_id": patient_id,
                "allergen_id": allergen_id,
                "allergen_name": allergen_name,
                "onset_date": onset_date,
                "reactions": reactions,
                "department_id": department_id,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "create-allergy"), body)
        return AthenaHealthCreateAllergyResponse.from_dict(raw)

    def update_allergies(self, request: AthenaUpdateAllergiesRequest) -> AthenaHealthUpdateAllergiesResponse:
        patient_id = request.patient_id
        allergies = request.allergies
        department_id = request.department_id
        body = self._merge(
            self._creds, {"patient_id": patient_id, "allergies": allergies, "department_id": department_id}
        )
        raw = self._post_raw(self._make_path(_SLUG, "update-allergies"), body)
        return AthenaHealthUpdateAllergiesResponse.from_dict(raw)

    def search_medications(self, request: AthenaSearchMedicationsRequest) -> AthenaHealthSearchMedicationsResponse:
        search_value = request.search_value
        body = self._merge(self._creds, {"search_value": search_value})
        raw = self._post_raw(self._make_path(_SLUG, "search-medications"), body)
        return AthenaHealthSearchMedicationsResponse.from_dict(raw)

    def list_medications(self, request: AthenaListMedicationsRequest) -> AthenaHealthListMedicationsResponse:
        patient_id = request.patient_id
        department_id = request.department_id
        body = self._merge(self._creds, {"patient_id": patient_id, "department_id": department_id})
        raw = self._post_raw(self._make_path(_SLUG, "list-medications"), body)
        return AthenaHealthListMedicationsResponse.from_dict(raw)

    def create_medication(self, request: AthenaCreateMedicationRequest) -> AthenaHealthCreateMedicationResponse:
        patient_id = request.patient_id
        medication_id = request.medication_id
        sig = request.sig
        hidden = request.hidden
        department_id = request.department_id
        body = self._merge(
            self._creds,
            {
                "patient_id": patient_id,
                "medication_id": medication_id,
                "sig": sig,
                "hidden": hidden,
                "department_id": department_id,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "create-medication"), body)
        return AthenaHealthCreateMedicationResponse.from_dict(raw)

    def update_medications_section(
        self, request: AthenaUpdateMedicationsSectionRequest
    ) -> AthenaHealthUpdateMedicationsSectionResponse:
        patient_id = request.patient_id
        section_note = request.section_note
        department_id = request.department_id
        body = self._merge(
            self._creds, {"patient_id": patient_id, "section_note": section_note, "department_id": department_id}
        )
        raw = self._post_raw(self._make_path(_SLUG, "update-medications-section"), body)
        return AthenaHealthUpdateMedicationsSectionResponse.from_dict(raw)

    def update_medication(self, request: AthenaUpdateMedicationRequest) -> AthenaHealthUpdateMedicationResponse:
        patient_id = request.patient_id
        medication_entry_id = request.medication_entry_id
        start_date = request.start_date
        end_date = request.end_date
        department_id = request.department_id
        body = self._merge(
            self._creds,
            {
                "patient_id": patient_id,
                "medication_entry_id": medication_entry_id,
                "start_date": start_date,
                "end_date": end_date,
                "department_id": department_id,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "update-medication"), body)
        return AthenaHealthUpdateMedicationResponse.from_dict(raw)

    def delete_medication(self, request: AthenaDeleteMedicationRequest) -> AthenaHealthDeleteMedicationResponse:
        patient_id = request.patient_id
        medication_entry_id = request.medication_entry_id
        body = self._merge(self._creds, {"patient_id": patient_id, "medication_entry_id": medication_entry_id})
        raw = self._post_raw(self._make_path(_SLUG, "delete-medication"), body)
        return AthenaHealthDeleteMedicationResponse.from_dict(raw)

    def get_medication_change_events(self) -> AthenaHealthGetMedicationChangeEventsResponse:
        body = dict(self._creds)
        raw = self._post_raw(self._make_path(_SLUG, "get-medication-change-events"), body)
        return AthenaHealthGetMedicationChangeEventsResponse.from_dict(raw)

    def subscribe_medication_changes(
        self, request: AthenaSubscribeMedicationChangesRequest
    ) -> AthenaHealthSubscribeMedicationChangesResponse:
        event_name = request.event_name
        department_ids = request.department_ids
        body = self._merge(self._creds, {"event_name": event_name, "department_ids": department_ids})
        raw = self._post_raw(self._make_path(_SLUG, "subscribe-medication-changes"), body)
        return AthenaHealthSubscribeMedicationChangesResponse.from_dict(raw)

    def get_medication_change_subscription(self) -> AthenaHealthGetMedicationChangeSubscriptionResponse:
        body = dict(self._creds)
        raw = self._post_raw(self._make_path(_SLUG, "get-medication-change-subscription"), body)
        return AthenaHealthGetMedicationChangeSubscriptionResponse.from_dict(raw)

    def list_medication_changes(
        self, request: AthenaListMedicationChangesRequest
    ) -> AthenaHealthListMedicationChangesResponse:
        leave_unprocessed = request.leave_unprocessed
        show_processed_start = request.show_processed_start
        show_processed_end = request.show_processed_end
        patient_ids = request.patient_ids
        limit = request.limit
        offset = request.offset
        body = self._merge(
            self._creds,
            {
                "leave_unprocessed": leave_unprocessed,
                "show_processed_start": show_processed_start,
                "show_processed_end": show_processed_end,
                "patient_ids": patient_ids,
                "limit": limit,
                "offset": offset,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "list-medication-changes"), body)
        return AthenaHealthListMedicationChangesResponse.from_dict(raw)

    def unsubscribe_medication_changes(self) -> AthenaHealthUnsubscribeMedicationChangesResponse:
        body = dict(self._creds)
        raw = self._post_raw(self._make_path(_SLUG, "unsubscribe-medication-changes"), body)
        return AthenaHealthUnsubscribeMedicationChangesResponse.from_dict(raw)

    def list_problems(self, request: AthenaListProblemsRequest) -> AthenaHealthListProblemsResponse:
        patient_id = request.patient_id
        department_id = request.department_id
        body = self._merge(self._creds, {"patient_id": patient_id, "department_id": department_id})
        raw = self._post_raw(self._make_path(_SLUG, "list-problems"), body)
        return AthenaHealthListProblemsResponse.from_dict(raw)

    def create_problem(self, request: AthenaCreateProblemRequest) -> AthenaHealthCreateProblemResponse:
        patient_id = request.patient_id
        snomed_code = request.snomed_code
        status = request.status
        department_id = request.department_id
        body = self._merge(
            self._creds,
            {"patient_id": patient_id, "snomed_code": snomed_code, "status": status, "department_id": department_id},
        )
        raw = self._post_raw(self._make_path(_SLUG, "create-problem"), body)
        return AthenaHealthCreateProblemResponse.from_dict(raw)

    def update_problems_section(
        self, request: AthenaUpdateProblemsSectionRequest
    ) -> AthenaHealthUpdateProblemsSectionResponse:
        patient_id = request.patient_id
        section_note = request.section_note
        replace_note = request.replace_note
        department_id = request.department_id
        body = self._merge(
            self._creds,
            {
                "patient_id": patient_id,
                "section_note": section_note,
                "replace_note": replace_note,
                "department_id": department_id,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "update-problems-section"), body)
        return AthenaHealthUpdateProblemsSectionResponse.from_dict(raw)

    def get_problem_change_events(self) -> AthenaHealthGetProblemChangeEventsResponse:
        body = dict(self._creds)
        raw = self._post_raw(self._make_path(_SLUG, "get-problem-change-events"), body)
        return AthenaHealthGetProblemChangeEventsResponse.from_dict(raw)

    def get_problem_change_subscription(self) -> AthenaHealthGetProblemChangeSubscriptionResponse:
        body = dict(self._creds)
        raw = self._post_raw(self._make_path(_SLUG, "get-problem-change-subscription"), body)
        return AthenaHealthGetProblemChangeSubscriptionResponse.from_dict(raw)

    def list_problem_changes(self, request: AthenaListProblemChangesRequest) -> AthenaHealthListProblemChangesResponse:
        leave_unprocessed = request.leave_unprocessed
        show_processed_start = request.show_processed_start
        show_processed_end = request.show_processed_end
        patient_ids = request.patient_ids
        limit = request.limit
        offset = request.offset
        body = self._merge(
            self._creds,
            {
                "leave_unprocessed": leave_unprocessed,
                "show_processed_start": show_processed_start,
                "show_processed_end": show_processed_end,
                "patient_ids": patient_ids,
                "limit": limit,
                "offset": offset,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "list-problem-changes"), body)
        return AthenaHealthListProblemChangesResponse.from_dict(raw)

    def list_vitals(self, request: AthenaListVitalsRequest) -> AthenaHealthListVitalsResponse:
        patient_id = request.patient_id
        department_id = request.department_id
        body = self._merge(self._creds, {"patient_id": patient_id, "department_id": department_id})
        raw = self._post_raw(self._make_path(_SLUG, "list-vitals"), body)
        return AthenaHealthListVitalsResponse.from_dict(raw)

    def create_vital(self, request: AthenaCreateVitalRequest) -> AthenaHealthCreateVitalResponse:
        patient_id = request.patient_id
        readings = request.readings
        source = request.source
        department_id = request.department_id
        body = self._merge(
            self._creds,
            {"patient_id": patient_id, "readings": readings, "source": source, "department_id": department_id},
        )
        raw = self._post_raw(self._make_path(_SLUG, "create-vital"), body)
        return AthenaHealthCreateVitalResponse.from_dict(raw)

    def list_vitals_ccda(self, request: AthenaListVitalsCcdaRequest) -> AthenaHealthListVitalsCcdaResponse:
        patient_id = request.patient_id
        encounter_id = request.encounter_id
        department_id = request.department_id
        limit = request.limit
        body = self._merge(
            self._creds,
            {"patient_id": patient_id, "encounter_id": encounter_id, "department_id": department_id, "limit": limit},
        )
        raw = self._post_raw(self._make_path(_SLUG, "list-vitals-ccda"), body)
        return AthenaHealthListVitalsCcdaResponse.from_dict(raw)

    def update_vital(self, request: AthenaUpdateVitalRequest) -> AthenaHealthUpdateVitalResponse:
        patient_id = request.patient_id
        vital_id = request.vital_id
        value = request.value
        department_id = request.department_id
        body = self._merge(
            self._creds,
            {"patient_id": patient_id, "vital_id": vital_id, "value": value, "department_id": department_id},
        )
        raw = self._post_raw(self._make_path(_SLUG, "update-vital"), body)
        return AthenaHealthUpdateVitalResponse.from_dict(raw)

    def get_vitals_configuration(
        self, request: AthenaGetVitalsConfigurationRequest
    ) -> AthenaHealthGetVitalsConfigurationResponse:
        show_unconfigured = request.show_unconfigured
        specialty_id = request.specialty_id
        limit = request.limit
        offset = request.offset
        body = self._merge(
            self._creds,
            {"show_unconfigured": show_unconfigured, "specialty_id": specialty_id, "limit": limit, "offset": offset},
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-vitals-configuration"), body)
        return AthenaHealthGetVitalsConfigurationResponse.from_dict(raw)

    def list_lab_results(self, request: AthenaListLabResultsRequest) -> AthenaHealthListLabResultsResponse:
        patient_id = request.patient_id
        department_id = request.department_id
        body = self._merge(self._creds, {"patient_id": patient_id, "department_id": department_id})
        raw = self._post_raw(self._make_path(_SLUG, "list-lab-results"), body)
        return AthenaHealthListLabResultsResponse.from_dict(raw)

    def get_lab_result(self, request: AthenaGetLabResultRequest) -> AthenaHealthGetLabResultResponse:
        patient_id = request.patient_id
        lab_result_id = request.lab_result_id
        department_id = request.department_id
        body = self._merge(
            self._creds, {"patient_id": patient_id, "lab_result_id": lab_result_id, "department_id": department_id}
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-lab-result"), body)
        return AthenaHealthGetLabResultResponse.from_dict(raw)

    def list_lab_analytes(self, request: AthenaListLabAnalytesRequest) -> AthenaHealthListLabAnalytesResponse:
        patient_id = request.patient_id
        department_id = request.department_id
        body = self._merge(self._creds, {"patient_id": patient_id, "department_id": department_id})
        raw = self._post_raw(self._make_path(_SLUG, "list-lab-analytes"), body)
        return AthenaHealthListLabAnalytesResponse.from_dict(raw)

    def add_lab_result_document(
        self, request: AthenaAddLabResultDocumentRequest
    ) -> AthenaHealthAddLabResultDocumentResponse:
        patient_id = request.patient_id
        attachment_contents = request.attachment_contents
        attachment_type = request.attachment_type
        accession_id = request.accession_id
        codified_result_data = request.codified_result_data
        tieto_order_id = request.tieto_order_id
        analytes = request.analytes
        department_id = request.department_id
        body = self._merge(
            self._creds,
            {
                "patient_id": patient_id,
                "attachment_contents": attachment_contents,
                "attachment_type": attachment_type,
                "accession_id": accession_id,
                "codified_result_data": codified_result_data,
                "tieto_order_id": tieto_order_id,
                "analytes": analytes,
                "department_id": department_id,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "add-lab-result-document"), body)
        return AthenaHealthAddLabResultDocumentResponse.from_dict(raw)

    def list_lab_result_documents(
        self, request: AthenaListLabResultDocumentsRequest
    ) -> AthenaHealthListLabResultDocumentsResponse:
        patient_id = request.patient_id
        department_id = request.department_id
        limit = request.limit
        body = self._merge(self._creds, {"patient_id": patient_id, "department_id": department_id, "limit": limit})
        raw = self._post_raw(self._make_path(_SLUG, "list-lab-result-documents"), body)
        return AthenaHealthListLabResultDocumentsResponse.from_dict(raw)

    def get_lab_result_original_document(
        self, request: AthenaGetLabResultOriginalDocumentRequest
    ) -> AthenaHealthGetLabResultOriginalDocumentResponse:
        patient_id = request.patient_id
        lab_result_id = request.lab_result_id
        body = self._merge(self._creds, {"patient_id": patient_id, "lab_result_id": lab_result_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-lab-result-original-document"), body)
        return AthenaHealthGetLabResultOriginalDocumentResponse.from_dict(raw)

    def list_immunizations(self, request: AthenaListImmunizationsRequest) -> AthenaHealthListImmunizationsResponse:
        patient_id = request.patient_id
        department_id = request.department_id
        body = self._merge(self._creds, {"patient_id": patient_id, "department_id": department_id})
        raw = self._post_raw(self._make_path(_SLUG, "list-immunizations"), body)
        return AthenaHealthListImmunizationsResponse.from_dict(raw)

    def create_immunization(self, request: AthenaCreateImmunizationRequest) -> AthenaHealthCreateImmunizationResponse:
        patient_id = request.patient_id
        cvx = request.cvx
        administer_date = request.administer_date
        department_id = request.department_id
        body = self._merge(
            self._creds,
            {"patient_id": patient_id, "cvx": cvx, "administer_date": administer_date, "department_id": department_id},
        )
        raw = self._post_raw(self._make_path(_SLUG, "create-immunization"), body)
        return AthenaHealthCreateImmunizationResponse.from_dict(raw)

    def update_vaccine(self, request: AthenaUpdateVaccineRequest) -> AthenaHealthUpdateVaccineResponse:
        patient_id = request.patient_id
        vaccine_id = request.vaccine_id
        administer_date = request.administer_date
        cvx = request.cvx
        department_id = request.department_id
        body = self._merge(
            self._creds,
            {
                "patient_id": patient_id,
                "vaccine_id": vaccine_id,
                "administer_date": administer_date,
                "cvx": cvx,
                "department_id": department_id,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "update-vaccine"), body)
        return AthenaHealthUpdateVaccineResponse.from_dict(raw)

    def delete_vaccine(self, request: AthenaDeleteVaccineRequest) -> AthenaHealthDeleteVaccineResponse:
        patient_id = request.patient_id
        vaccine_id = request.vaccine_id
        body = self._merge(self._creds, {"patient_id": patient_id, "vaccine_id": vaccine_id})
        raw = self._post_raw(self._make_path(_SLUG, "delete-vaccine"), body)
        return AthenaHealthDeleteVaccineResponse.from_dict(raw)

    def list_immunizations_fhir(
        self, request: AthenaListImmunizationsFhirRequest
    ) -> AthenaHealthListImmunizationsFhirResponse:
        patient_id = request.patient_id
        body = self._merge(self._creds, {"patient_id": patient_id})
        raw = self._post_raw(self._make_path(_SLUG, "list-immunizations-fhir"), body)
        return AthenaHealthListImmunizationsFhirResponse.from_dict(raw)

    def list_social_history(self, request: AthenaListSocialHistoryRequest) -> AthenaHealthListSocialHistoryResponse:
        patient_id = request.patient_id
        department_id = request.department_id
        show_unanswered = request.show_unanswered
        body = self._merge(
            self._creds, {"patient_id": patient_id, "department_id": department_id, "show_unanswered": show_unanswered}
        )
        raw = self._post_raw(self._make_path(_SLUG, "list-social-history"), body)
        return AthenaHealthListSocialHistoryResponse.from_dict(raw)

    def create_social_history(
        self, request: AthenaCreateSocialHistoryRequest
    ) -> AthenaHealthCreateSocialHistoryResponse:
        patient_id = request.patient_id
        answers = request.answers
        department_id = request.department_id
        body = self._merge(self._creds, {"patient_id": patient_id, "answers": answers, "department_id": department_id})
        raw = self._post_raw(self._make_path(_SLUG, "create-social-history"), body)
        return AthenaHealthCreateSocialHistoryResponse.from_dict(raw)

    def get_social_history_templates(
        self, request: AthenaGetSocialHistoryTemplatesRequest
    ) -> AthenaHealthGetSocialHistoryTemplatesResponse:
        patient_id = request.patient_id
        department_id = request.department_id
        body = self._merge(self._creds, {"patient_id": patient_id, "department_id": department_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-social-history-templates"), body)
        return AthenaHealthGetSocialHistoryTemplatesResponse.from_dict(raw)

    def list_social_history_questions(self) -> AthenaHealthListSocialHistoryQuestionsResponse:
        body = dict(self._creds)
        raw = self._post_raw(self._make_path(_SLUG, "list-social-history-questions"), body)
        return AthenaHealthListSocialHistoryQuestionsResponse.from_dict(raw)

    def list_family_history(self, request: AthenaListFamilyHistoryRequest) -> AthenaHealthListFamilyHistoryResponse:
        patient_id = request.patient_id
        department_id = request.department_id
        body = self._merge(self._creds, {"patient_id": patient_id, "department_id": department_id})
        raw = self._post_raw(self._make_path(_SLUG, "list-family-history"), body)
        return AthenaHealthListFamilyHistoryResponse.from_dict(raw)

    def create_family_history(
        self, request: AthenaCreateFamilyHistoryRequest
    ) -> AthenaHealthCreateFamilyHistoryResponse:
        patient_id = request.patient_id
        relation_key_id = request.relation_key_id
        relation = request.relation
        snomed_codes = request.snomed_codes
        department_id = request.department_id
        body = self._merge(
            self._creds,
            {
                "patient_id": patient_id,
                "relation_key_id": relation_key_id,
                "relation": relation,
                "snomed_codes": snomed_codes,
                "department_id": department_id,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "create-family-history"), body)
        return AthenaHealthCreateFamilyHistoryResponse.from_dict(raw)

    def list_procedures(self, request: AthenaListProceduresRequest) -> AthenaHealthListProceduresResponse:
        patient_id = request.patient_id
        department_id = request.department_id
        body = self._merge(self._creds, {"patient_id": patient_id, "department_id": department_id})
        raw = self._post_raw(self._make_path(_SLUG, "list-procedures"), body)
        return AthenaHealthListProceduresResponse.from_dict(raw)

    def create_procedure(self, request: AthenaCreateProcedureRequest) -> AthenaHealthCreateProcedureResponse:
        patient_id = request.patient_id
        procedure_code = request.procedure_code
        procedure_date = request.procedure_date
        department_id = request.department_id
        body = self._merge(
            self._creds,
            {
                "patient_id": patient_id,
                "procedure_code": procedure_code,
                "procedure_date": procedure_date,
                "department_id": department_id,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "create-procedure"), body)
        return AthenaHealthCreateProcedureResponse.from_dict(raw)

    def list_surgical_history(
        self, request: AthenaListSurgicalHistoryRequest
    ) -> AthenaHealthListSurgicalHistoryResponse:
        patient_id = request.patient_id
        department_id = request.department_id
        body = self._merge(self._creds, {"patient_id": patient_id, "department_id": department_id})
        raw = self._post_raw(self._make_path(_SLUG, "list-surgical-history"), body)
        return AthenaHealthListSurgicalHistoryResponse.from_dict(raw)

    def list_health_history(self, request: AthenaListHealthHistoryRequest) -> AthenaHealthListHealthHistoryResponse:
        patient_id = request.patient_id
        department_id = request.department_id
        body = self._merge(self._creds, {"patient_id": patient_id, "department_id": department_id})
        raw = self._post_raw(self._make_path(_SLUG, "list-health-history"), body)
        return AthenaHealthListHealthHistoryResponse.from_dict(raw)

    def answer_health_question(
        self, request: AthenaAnswerHealthQuestionRequest
    ) -> AthenaHealthAnswerHealthQuestionResponse:
        patient_id = request.patient_id
        question_id = request.question_id
        answer = request.answer
        department_id = request.department_id
        body = self._merge(
            self._creds,
            {"patient_id": patient_id, "question_id": question_id, "answer": answer, "department_id": department_id},
        )
        raw = self._post_raw(self._make_path(_SLUG, "answer-health-question"), body)
        return AthenaHealthAnswerHealthQuestionResponse.from_dict(raw)

    def list_medical_history_questions(
        self, request: AthenaListMedicalHistoryQuestionsRequest
    ) -> AthenaHealthListMedicalHistoryQuestionsResponse:
        specialty = request.specialty
        patient_facing = request.patient_facing
        show_deleted = request.show_deleted
        limit = request.limit
        offset = request.offset
        body = self._merge(
            self._creds,
            {
                "specialty": specialty,
                "patient_facing": patient_facing,
                "show_deleted": show_deleted,
                "limit": limit,
                "offset": offset,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "list-medical-history-questions"), body)
        return AthenaHealthListMedicalHistoryQuestionsResponse.from_dict(raw)

    def list_prescriptions(self, request: AthenaListPrescriptionsRequest) -> AthenaHealthListPrescriptionsResponse:
        patient_id = request.patient_id
        department_id = request.department_id
        body = self._merge(self._creds, {"patient_id": patient_id, "department_id": department_id})
        raw = self._post_raw(self._make_path(_SLUG, "list-prescriptions"), body)
        return AthenaHealthListPrescriptionsResponse.from_dict(raw)

    def list_referrals(self, request: AthenaListReferralsRequest) -> AthenaHealthListReferralsResponse:
        patient_id = request.patient_id
        body = self._merge(self._creds, {"patient_id": patient_id})
        raw = self._post_raw(self._make_path(_SLUG, "list-referrals"), body)
        return AthenaHealthListReferralsResponse.from_dict(raw)

    def list_cancer_cases(self, request: AthenaListCancerCasesRequest) -> AthenaHealthListCancerCasesResponse:
        patient_id = request.patient_id
        department_id = request.department_id
        body = self._merge(self._creds, {"patient_id": patient_id, "department_id": department_id})
        raw = self._post_raw(self._make_path(_SLUG, "list-cancer-cases"), body)
        return AthenaHealthListCancerCasesResponse.from_dict(raw)

    def get_care_team(self, request: AthenaGetCareTeamRequest) -> AthenaHealthGetCareTeamResponse:
        patient_id = request.patient_id
        department_id = request.department_id
        body = self._merge(self._creds, {"patient_id": patient_id, "department_id": department_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-care-team"), body)
        return AthenaHealthGetCareTeamResponse.from_dict(raw)

    def get_recipient_classes(self) -> AthenaHealthGetRecipientClassesResponse:
        body = dict(self._creds)
        raw = self._post_raw(self._make_path(_SLUG, "get-recipient-classes"), body)
        return AthenaHealthGetRecipientClassesResponse.from_dict(raw)

    def get_gpal(self, request: AthenaGetGpalRequest) -> AthenaHealthGetGpalResponse:
        patient_id = request.patient_id
        department_id = request.department_id
        body = self._merge(self._creds, {"patient_id": patient_id, "department_id": department_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-gpal"), body)
        return AthenaHealthGetGpalResponse.from_dict(raw)

    def get_gyn_history(self, request: AthenaGetGynHistoryRequest) -> AthenaHealthGetGynHistoryResponse:
        patient_id = request.patient_id
        department_id = request.department_id
        body = self._merge(self._creds, {"patient_id": patient_id, "department_id": department_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-gyn-history"), body)
        return AthenaHealthGetGynHistoryResponse.from_dict(raw)

    def get_gyn_history_question_configuration(self) -> AthenaHealthGetGynHistoryQuestionConfigurationResponse:
        body = dict(self._creds)
        raw = self._post_raw(self._make_path(_SLUG, "get-gyn-history-question-configuration"), body)
        return AthenaHealthGetGynHistoryQuestionConfigurationResponse.from_dict(raw)

    def get_perinatal_history(
        self, request: AthenaGetPerinatalHistoryRequest
    ) -> AthenaHealthGetPerinatalHistoryResponse:
        patient_id = request.patient_id
        department_id = request.department_id
        body = self._merge(self._creds, {"patient_id": patient_id, "department_id": department_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-perinatal-history"), body)
        return AthenaHealthGetPerinatalHistoryResponse.from_dict(raw)

    def list_physical_therapy_episodes(
        self, request: AthenaListPhysicalTherapyEpisodesRequest
    ) -> AthenaHealthListPhysicalTherapyEpisodesResponse:
        patient_id = request.patient_id
        department_id = request.department_id
        body = self._merge(self._creds, {"patient_id": patient_id, "department_id": department_id})
        raw = self._post_raw(self._make_path(_SLUG, "list-physical-therapy-episodes"), body)
        return AthenaHealthListPhysicalTherapyEpisodesResponse.from_dict(raw)

    def list_insurance(self, request: AthenaListInsuranceRequest) -> AthenaHealthListInsuranceResponse:
        patient_id = request.patient_id
        body = self._merge(self._creds, {"patient_id": patient_id})
        raw = self._post_raw(self._make_path(_SLUG, "list-insurance"), body)
        return AthenaHealthListInsuranceResponse.from_dict(raw)

    def create_insurance(self, request: AthenaCreateInsuranceRequest) -> AthenaHealthCreateInsuranceResponse:
        patient_id = request.patient_id
        insurance_package_id = request.insurance_package_id
        policy_holder_first_name = request.policy_holder_first_name
        policy_holder_last_name = request.policy_holder_last_name
        policy_holder_sex = request.policy_holder_sex
        member_id = request.member_id
        body = self._merge(
            self._creds,
            {
                "patient_id": patient_id,
                "insurance_package_id": insurance_package_id,
                "policy_holder_first_name": policy_holder_first_name,
                "policy_holder_last_name": policy_holder_last_name,
                "policy_holder_sex": policy_holder_sex,
                "member_id": member_id,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "create-insurance"), body)
        return AthenaHealthCreateInsuranceResponse.from_dict(raw)

    def create_insurance_package(
        self, request: AthenaCreateInsurancePackageRequest
    ) -> AthenaHealthCreateInsurancePackageResponse:
        patient_id = request.patient_id
        package_id = request.package_id
        first_name = request.first_name
        last_name = request.last_name
        sex = request.sex
        insurance_id = request.insurance_id
        body = self._merge(
            self._creds,
            {
                "patient_id": patient_id,
                "package_id": package_id,
                "first_name": first_name,
                "last_name": last_name,
                "sex": sex,
                "insurance_id": insurance_id,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "create-insurance-package"), body)
        return AthenaHealthCreateInsurancePackageResponse.from_dict(raw)

    def delete_insurance_package(
        self, request: AthenaDeleteInsurancePackageRequest
    ) -> AthenaHealthDeleteInsurancePackageResponse:
        patient_id = request.patient_id
        insurance_id = request.insurance_id
        body = self._merge(self._creds, {"patient_id": patient_id, "insurance_id": insurance_id})
        raw = self._post_raw(self._make_path(_SLUG, "delete-insurance-package"), body)
        return AthenaHealthDeleteInsurancePackageResponse.from_dict(raw)

    def get_insurance_packages(
        self, request: AthenaGetInsurancePackagesRequest
    ) -> AthenaHealthGetInsurancePackagesResponse:
        member_id = request.member_id
        plan_name = request.plan_name
        max_pages = request.max_pages
        body = self._merge(self._creds, {"member_id": member_id, "plan_name": plan_name, "max_pages": max_pages})
        raw = self._post_raw(self._make_path(_SLUG, "get-insurance-packages"), body)
        return AthenaHealthGetInsurancePackagesResponse.from_dict(raw)

    def get_top_insurance_packages(self) -> AthenaHealthGetTopInsurancePackagesResponse:
        body = dict(self._creds)
        raw = self._post_raw(self._make_path(_SLUG, "get-top-insurance-packages"), body)
        return AthenaHealthGetTopInsurancePackagesResponse.from_dict(raw)

    def get_eligibility_benefit_details(
        self, request: AthenaGetEligibilityBenefitDetailsRequest
    ) -> AthenaHealthGetEligibilityBenefitDetailsResponse:
        patient_id = request.patient_id
        insurance_id = request.insurance_id
        body = self._merge(self._creds, {"patient_id": patient_id, "insurance_id": insurance_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-eligibility-benefit-details"), body)
        return AthenaHealthGetEligibilityBenefitDetailsResponse.from_dict(raw)

    def create_eligibility_benefit_details(
        self, request: AthenaCreateEligibilityBenefitDetailsRequest
    ) -> AthenaHealthCreateEligibilityBenefitDetailsResponse:
        patient_id = request.patient_id
        insurance_id = request.insurance_id
        body = self._merge(self._creds, {"patient_id": patient_id, "insurance_id": insurance_id})
        raw = self._post_raw(self._make_path(_SLUG, "create-eligibility-benefit-details"), body)
        return AthenaHealthCreateEligibilityBenefitDetailsResponse.from_dict(raw)

    def upload_insurance_card(
        self, request: AthenaUploadInsuranceCardRequest
    ) -> AthenaHealthUploadInsuranceCardResponse:
        patient_id = request.patient_id
        insurance_id = request.insurance_id
        image_base64 = request.image_base64
        body = self._merge(
            self._creds, {"patient_id": patient_id, "insurance_id": insurance_id, "image_base64": image_base64}
        )
        raw = self._post_raw(self._make_path(_SLUG, "upload-insurance-card"), body)
        return AthenaHealthUploadInsuranceCardResponse.from_dict(raw)

    def get_insurance_card(self, request: AthenaGetInsuranceCardRequest) -> AthenaHealthGetInsuranceCardResponse:
        patient_id = request.patient_id
        insurance_id = request.insurance_id
        body = self._merge(self._creds, {"patient_id": patient_id, "insurance_id": insurance_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-insurance-card"), body)
        return AthenaHealthGetInsuranceCardResponse.from_dict(raw)

    def update_insurance_card(
        self, request: AthenaUpdateInsuranceCardRequest
    ) -> AthenaHealthUpdateInsuranceCardResponse:
        patient_id = request.patient_id
        insurance_id = request.insurance_id
        image_base64 = request.image_base64
        body = self._merge(
            self._creds, {"patient_id": patient_id, "insurance_id": insurance_id, "image_base64": image_base64}
        )
        raw = self._post_raw(self._make_path(_SLUG, "update-insurance-card"), body)
        return AthenaHealthUpdateInsuranceCardResponse.from_dict(raw)

    def delete_insurance_card(
        self, request: AthenaDeleteInsuranceCardRequest
    ) -> AthenaHealthDeleteInsuranceCardResponse:
        patient_id = request.patient_id
        insurance_id = request.insurance_id
        body = self._merge(self._creds, {"patient_id": patient_id, "insurance_id": insurance_id})
        raw = self._post_raw(self._make_path(_SLUG, "delete-insurance-card"), body)
        return AthenaHealthDeleteInsuranceCardResponse.from_dict(raw)

    def get_prescription_card_image(
        self, request: AthenaGetPrescriptionCardImageRequest
    ) -> AthenaHealthGetPrescriptionCardImageResponse:
        patient_id = request.patient_id
        body = self._merge(self._creds, {"patient_id": patient_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-prescription-card-image"), body)
        return AthenaHealthGetPrescriptionCardImageResponse.from_dict(raw)

    def upload_prescription_card_image(
        self, request: AthenaUploadPrescriptionCardImageRequest
    ) -> AthenaHealthUploadPrescriptionCardImageResponse:
        patient_id = request.patient_id
        image_b64 = request.image_b64
        department_id = request.department_id
        body = self._merge(
            self._creds, {"patient_id": patient_id, "image_b64": image_b64, "department_id": department_id}
        )
        raw = self._post_raw(self._make_path(_SLUG, "upload-prescription-card-image"), body)
        return AthenaHealthUploadPrescriptionCardImageResponse.from_dict(raw)

    def list_documents(self, request: AthenaListDocumentsRequest) -> AthenaHealthListDocumentsResponse:
        patient_id = request.patient_id
        document_subclass = request.document_subclass
        department_id = request.department_id
        body = self._merge(
            self._creds,
            {"patient_id": patient_id, "document_subclass": document_subclass, "department_id": department_id},
        )
        raw = self._post_raw(self._make_path(_SLUG, "list-documents"), body)
        return AthenaHealthListDocumentsResponse.from_dict(raw)

    def upload_document(self, request: AthenaUploadDocumentRequest) -> AthenaHealthUploadDocumentResponse:
        patient_id = request.patient_id
        file_bytes = request.file_bytes
        file_name = request.file_name
        document_subclass = request.document_subclass
        content_type = request.content_type
        department_id = request.department_id
        body = self._merge(
            self._creds,
            {
                "patient_id": patient_id,
                "file_bytes": file_bytes,
                "file_name": file_name,
                "document_subclass": document_subclass,
                "content_type": content_type,
                "department_id": department_id,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "upload-document"), body)
        return AthenaHealthUploadDocumentResponse.from_dict(raw)

    def get_clinical_document_xml(
        self, request: AthenaGetClinicalDocumentXmlRequest
    ) -> AthenaHealthGetClinicalDocumentXmlResponse:
        patient_id = request.patient_id
        document_id = request.document_id
        body = self._merge(self._creds, {"patient_id": patient_id, "document_id": document_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-clinical-document-xml"), body)
        return AthenaHealthGetClinicalDocumentXmlResponse.from_dict(raw)

    def get_drivers_license(self, request: AthenaGetDriversLicenseRequest) -> AthenaHealthGetDriversLicenseResponse:
        patient_id = request.patient_id
        body = self._merge(self._creds, {"patient_id": patient_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-drivers-license"), body)
        return AthenaHealthGetDriversLicenseResponse.from_dict(raw)

    def update_drivers_license(
        self, request: AthenaUpdateDriversLicenseRequest
    ) -> AthenaHealthUpdateDriversLicenseResponse:
        patient_id = request.patient_id
        image_base64 = request.image_base64
        department_id = request.department_id
        body = self._merge(
            self._creds, {"patient_id": patient_id, "image_base64": image_base64, "department_id": department_id}
        )
        raw = self._post_raw(self._make_path(_SLUG, "update-drivers-license"), body)
        return AthenaHealthUpdateDriversLicenseResponse.from_dict(raw)

    def upload_imaging_result_document(
        self, request: AthenaUploadImagingResultDocumentRequest
    ) -> AthenaHealthUploadImagingResultDocumentResponse:
        patient_id = request.patient_id
        fields = request.fields
        department_id = request.department_id
        body = self._merge(self._creds, {"patient_id": patient_id, "fields": fields, "department_id": department_id})
        raw = self._post_raw(self._make_path(_SLUG, "upload-imaging-result-document"), body)
        return AthenaHealthUploadImagingResultDocumentResponse.from_dict(raw)

    def list_imaging_result_documents(
        self, request: AthenaListImagingResultDocumentsRequest
    ) -> AthenaHealthListImagingResultDocumentsResponse:
        body = self._merge_request(self._creds, request)
        raw = self._post_raw(self._make_path(_SLUG, "list-imaging-result-documents"), body)
        return AthenaHealthListImagingResultDocumentsResponse.from_dict(raw)

    def get_imaging_result_document(
        self, request: AthenaGetImagingResultDocumentRequest
    ) -> AthenaHealthGetImagingResultDocumentResponse:
        patient_id = request.patient_id
        imaging_result_id = request.imaging_result_id
        include_pacs_link = request.include_pacs_link
        show_template = request.show_template
        get_entity_info = request.get_entity_info
        body = self._merge(
            self._creds,
            {
                "patient_id": patient_id,
                "imaging_result_id": imaging_result_id,
                "include_pacs_link": include_pacs_link,
                "show_template": show_template,
                "get_entity_info": get_entity_info,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-imaging-result-document"), body)
        return AthenaHealthGetImagingResultDocumentResponse.from_dict(raw)

    def get_imaging_result_original_document(
        self, request: AthenaGetImagingResultOriginalDocumentRequest
    ) -> AthenaHealthGetImagingResultOriginalDocumentResponse:
        patient_id = request.patient_id
        imaging_result_id = request.imaging_result_id
        body = self._merge(self._creds, {"patient_id": patient_id, "imaging_result_id": imaging_result_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-imaging-result-original-document"), body)
        return AthenaHealthGetImagingResultOriginalDocumentResponse.from_dict(raw)

    def delete_imaging_result_document(
        self, request: AthenaDeleteImagingResultDocumentRequest
    ) -> AthenaHealthDeleteImagingResultDocumentResponse:
        patient_id = request.patient_id
        imaging_result_id = request.imaging_result_id
        body = self._merge(self._creds, {"patient_id": patient_id, "imaging_result_id": imaging_result_id})
        raw = self._post_raw(self._make_path(_SLUG, "delete-imaging-result-document"), body)
        return AthenaHealthDeleteImagingResultDocumentResponse.from_dict(raw)

    def get_patient_ccda(self, request: AthenaGetPatientCcdaRequest) -> AthenaHealthGetPatientCcdaResponse:
        patient_id = request.patient_id
        purpose = request.purpose
        department_id = request.department_id
        body = self._merge(self._creds, {"patient_id": patient_id, "purpose": purpose, "department_id": department_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-patient-ccda"), body)
        return AthenaHealthGetPatientCcdaResponse.from_dict(raw)

    def update_patient_ccda(self, request: AthenaUpdatePatientCcdaRequest) -> AthenaHealthUpdatePatientCcdaResponse:
        patient_id = request.patient_id
        ccda = request.ccda
        department_id = request.department_id
        body = self._merge(self._creds, {"patient_id": patient_id, "ccda": ccda, "department_id": department_id})
        raw = self._post_raw(self._make_path(_SLUG, "update-patient-ccda"), body)
        return AthenaHealthUpdatePatientCcdaResponse.from_dict(raw)

    def export_certified_ccda(
        self, request: AthenaExportCertifiedCcdaRequest
    ) -> AthenaHealthExportCertifiedCcdaResponse:
        patient_id = request.patient_id
        document_type = request.document_type
        inpatient = request.inpatient
        version = request.version
        department_id = request.department_id
        body = self._merge(
            self._creds,
            {
                "patient_id": patient_id,
                "document_type": document_type,
                "inpatient": inpatient,
                "version": version,
                "department_id": department_id,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "export-certified-ccda"), body)
        return AthenaHealthExportCertifiedCcdaResponse.from_dict(raw)

    def get_patient_photo(self, request: AthenaGetPatientPhotoRequest) -> AthenaHealthGetPatientPhotoResponse:
        patient_id = request.patient_id
        body = self._merge(self._creds, {"patient_id": patient_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-patient-photo"), body)
        return AthenaHealthGetPatientPhotoResponse.from_dict(raw)

    def upload_patient_photo(self, request: AthenaUploadPatientPhotoRequest) -> AthenaHealthUploadPatientPhotoResponse:
        patient_id = request.patient_id
        file_bytes = request.file_bytes
        body = self._merge(self._creds, {"patient_id": patient_id, "file_bytes": file_bytes})
        raw = self._post_raw(self._make_path(_SLUG, "upload-patient-photo"), body)
        return AthenaHealthUploadPatientPhotoResponse.from_dict(raw)

    def get_portal_access(self, request: AthenaGetPortalAccessRequest) -> AthenaHealthGetPortalAccessResponse:
        patient_id = request.patient_id
        body = self._merge(self._creds, {"patient_id": patient_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-portal-access"), body)
        return AthenaHealthGetPortalAccessResponse.from_dict(raw)

    def list_consents(self, request: AthenaListConsentsRequest) -> AthenaHealthListConsentsResponse:
        patient_id = request.patient_id
        department_id = request.department_id
        body = self._merge(self._creds, {"patient_id": patient_id, "department_id": department_id})
        raw = self._post_raw(self._make_path(_SLUG, "list-consents"), body)
        return AthenaHealthListConsentsResponse.from_dict(raw)

    def create_consent(self, request: AthenaCreateConsentRequest) -> AthenaHealthCreateConsentResponse:
        patient_id = request.patient_id
        signature_name = request.signature_name
        signature_datetime = request.signature_datetime
        privacy_notice = request.privacy_notice
        patient_signature = request.patient_signature
        department_id = request.department_id
        body = self._merge(
            self._creds,
            {
                "patient_id": patient_id,
                "signature_name": signature_name,
                "signature_datetime": signature_datetime,
                "privacy_notice": privacy_notice,
                "patient_signature": patient_signature,
                "department_id": department_id,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "create-consent"), body)
        return AthenaHealthCreateConsentResponse.from_dict(raw)

    def get_default_pharmacy(self, request: AthenaGetDefaultPharmacyRequest) -> AthenaHealthGetDefaultPharmacyResponse:
        patient_id = request.patient_id
        department_id = request.department_id
        body = self._merge(self._creds, {"patient_id": patient_id, "department_id": department_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-default-pharmacy"), body)
        return AthenaHealthGetDefaultPharmacyResponse.from_dict(raw)

    def set_default_pharmacy(self, request: AthenaSetDefaultPharmacyRequest) -> AthenaHealthSetDefaultPharmacyResponse:
        patient_id = request.patient_id
        clinical_provider_id = request.clinical_provider_id
        department_id = request.department_id
        body = self._merge(
            self._creds,
            {"patient_id": patient_id, "clinical_provider_id": clinical_provider_id, "department_id": department_id},
        )
        raw = self._post_raw(self._make_path(_SLUG, "set-default-pharmacy"), body)
        return AthenaHealthSetDefaultPharmacyResponse.from_dict(raw)

    def get_preferred_pharmacy(
        self, request: AthenaGetPreferredPharmacyRequest
    ) -> AthenaHealthGetPreferredPharmacyResponse:
        patient_id = request.patient_id
        department_id = request.department_id
        body = self._merge(self._creds, {"patient_id": patient_id, "department_id": department_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-preferred-pharmacy"), body)
        return AthenaHealthGetPreferredPharmacyResponse.from_dict(raw)

    def add_preferred_pharmacy(
        self, request: AthenaAddPreferredPharmacyRequest
    ) -> AthenaHealthAddPreferredPharmacyResponse:
        patient_id = request.patient_id
        clinical_provider_id = request.clinical_provider_id
        department_id = request.department_id
        body = self._merge(
            self._creds,
            {"patient_id": patient_id, "clinical_provider_id": clinical_provider_id, "department_id": department_id},
        )
        raw = self._post_raw(self._make_path(_SLUG, "add-preferred-pharmacy"), body)
        return AthenaHealthAddPreferredPharmacyResponse.from_dict(raw)

    def delete_preferred_pharmacy(
        self, request: AthenaDeletePreferredPharmacyRequest
    ) -> AthenaHealthDeletePreferredPharmacyResponse:
        patient_id = request.patient_id
        clinical_provider_id = request.clinical_provider_id
        department_id = request.department_id
        body = self._merge(
            self._creds,
            {"patient_id": patient_id, "clinical_provider_id": clinical_provider_id, "department_id": department_id},
        )
        raw = self._post_raw(self._make_path(_SLUG, "delete-preferred-pharmacy"), body)
        return AthenaHealthDeletePreferredPharmacyResponse.from_dict(raw)

    def send_secure_message(self, request: AthenaSendSecureMessageRequest) -> AthenaHealthSendSecureMessageResponse:
        patient_id = request.patient_id
        subject = request.subject
        text = request.text
        message_type = request.message_type
        provider_id = request.provider_id
        department_id = request.department_id
        body = self._merge(
            self._creds,
            {
                "patient_id": patient_id,
                "subject": subject,
                "text": text,
                "message_type": message_type,
                "provider_id": provider_id,
                "department_id": department_id,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "send-secure-message"), body)
        return AthenaHealthSendSecureMessageResponse.from_dict(raw)

    def get_available_message_types(self) -> AthenaHealthGetAvailableMessageTypesResponse:
        body = dict(self._creds)
        raw = self._post_raw(self._make_path(_SLUG, "get-available-message-types"), body)
        return AthenaHealthGetAvailableMessageTypesResponse.from_dict(raw)

    def list_sent_messages(self, request: AthenaListSentMessagesRequest) -> AthenaHealthListSentMessagesResponse:
        patient_id = request.patient_id
        body = self._merge(self._creds, {"patient_id": patient_id})
        raw = self._post_raw(self._make_path(_SLUG, "list-sent-messages"), body)
        return AthenaHealthListSentMessagesResponse.from_dict(raw)

    def list_inbox_messages(self, request: AthenaListInboxMessagesRequest) -> AthenaHealthListInboxMessagesResponse:
        patient_id = request.patient_id
        body = self._merge(self._creds, {"patient_id": patient_id})
        raw = self._post_raw(self._make_path(_SLUG, "list-inbox-messages"), body)
        return AthenaHealthListInboxMessagesResponse.from_dict(raw)

    def list_appointments(self, request: AthenaListAppointmentsRequest) -> AthenaHealthListAppointmentsResponse:
        date = request.date
        provider_id = request.provider_id
        patient_id = request.patient_id
        department_id = request.department_id
        body = self._merge(
            self._creds,
            {"date": date, "provider_id": provider_id, "patient_id": patient_id, "department_id": department_id},
        )
        raw = self._post_raw(self._make_path(_SLUG, "list-appointments"), body)
        return AthenaHealthListAppointmentsResponse.from_dict(raw)

    def create_appointment(self, request: AthenaCreateAppointmentRequest) -> AthenaHealthCreateAppointmentResponse:
        patient_id = request.patient_id
        appointment_type_id = request.appointment_type_id
        appointment_time = request.appointment_time
        date = request.date
        department_id = request.department_id
        provider_id = request.provider_id
        body = self._merge(
            self._creds,
            {
                "patient_id": patient_id,
                "appointment_type_id": appointment_type_id,
                "appointment_time": appointment_time,
                "date": date,
                "department_id": department_id,
                "provider_id": provider_id,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "create-appointment"), body)
        return AthenaHealthCreateAppointmentResponse.from_dict(raw)

    def get_encounter(self, request: AthenaGetEncounterRequest) -> AthenaHealthGetEncounterResponse:
        appointment_id = request.appointment_id
        body = self._merge(self._creds, {"appointment_id": appointment_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-encounter"), body)
        return AthenaHealthGetEncounterResponse.from_dict(raw)

    def cancel_appointment(self, request: AthenaCancelAppointmentRequest) -> AthenaHealthCancelAppointmentResponse:
        appointment_id = request.appointment_id
        cancel_reason = request.cancel_reason
        patient_id = request.patient_id
        body = self._merge(
            self._creds, {"appointment_id": appointment_id, "cancel_reason": cancel_reason, "patient_id": patient_id}
        )
        raw = self._post_raw(self._make_path(_SLUG, "cancel-appointment"), body)
        return AthenaHealthCancelAppointmentResponse.from_dict(raw)

    def retrieve_available_appointment_slots(
        self, request: AthenaRetrieveAvailableAppointmentSlotsRequest
    ) -> AthenaHealthRetrieveAvailableAppointmentSlotsResponse:
        start_date = request.start_date
        end_date = request.end_date
        department_id = request.department_id
        body = self._merge(
            self._creds, {"start_date": start_date, "end_date": end_date, "department_id": department_id}
        )
        raw = self._post_raw(self._make_path(_SLUG, "retrieve-available-appointment-slots"), body)
        return AthenaHealthRetrieveAvailableAppointmentSlotsResponse.from_dict(raw)

    def book_appointment(self, request: AthenaBookAppointmentRequest) -> AthenaHealthBookAppointmentResponse:
        appointment_id = request.appointment_id
        patient_id = request.patient_id
        appointment_type_id = request.appointment_type_id
        note = request.note
        body = self._merge(
            self._creds,
            {
                "appointment_id": appointment_id,
                "patient_id": patient_id,
                "appointment_type_id": appointment_type_id,
                "note": note,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "book-appointment"), body)
        return AthenaHealthBookAppointmentResponse.from_dict(raw)

    def get_appointment_details(
        self, request: AthenaGetAppointmentDetailsRequest
    ) -> AthenaHealthGetAppointmentDetailsResponse:
        appointment_id = request.appointment_id
        body = self._merge(self._creds, {"appointment_id": appointment_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-appointment-details"), body)
        return AthenaHealthGetAppointmentDetailsResponse.from_dict(raw)

    def get_booked_appointments(
        self, request: AthenaGetBookedAppointmentsRequest
    ) -> AthenaHealthGetBookedAppointmentsResponse:
        start_date = request.start_date
        end_date = request.end_date
        department_id = request.department_id
        body = self._merge(
            self._creds, {"start_date": start_date, "end_date": end_date, "department_id": department_id}
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-booked-appointments"), body)
        return AthenaHealthGetBookedAppointmentsResponse.from_dict(raw)

    def create_open_appointment_slot(
        self, request: AthenaCreateOpenAppointmentSlotRequest
    ) -> AthenaHealthCreateOpenAppointmentSlotResponse:
        appointment_date = request.appointment_date
        appointment_time = request.appointment_time
        appointment_type_id = request.appointment_type_id
        reason_id = request.reason_id
        provider_id = request.provider_id
        department_id = request.department_id
        body = self._merge(
            self._creds,
            {
                "appointment_date": appointment_date,
                "appointment_time": appointment_time,
                "appointment_type_id": appointment_type_id,
                "reason_id": reason_id,
                "provider_id": provider_id,
                "department_id": department_id,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "create-open-appointment-slot"), body)
        return AthenaHealthCreateOpenAppointmentSlotResponse.from_dict(raw)

    def list_patient_appointments(
        self, request: AthenaListPatientAppointmentsRequest
    ) -> AthenaHealthListPatientAppointmentsResponse:
        patient_id = request.patient_id
        body = self._merge(self._creds, {"patient_id": patient_id})
        raw = self._post_raw(self._make_path(_SLUG, "list-patient-appointments"), body)
        return AthenaHealthListPatientAppointmentsResponse.from_dict(raw)

    def create_telehealth_deeplink(
        self, request: AthenaCreateTelehealthDeeplinkRequest
    ) -> AthenaHealthCreateTelehealthDeeplinkResponse:
        patient_id = request.patient_id
        appointment_id = request.appointment_id
        body = self._merge(self._creds, {"patient_id": patient_id, "appointment_id": appointment_id})
        raw = self._post_raw(self._make_path(_SLUG, "create-telehealth-deeplink"), body)
        return AthenaHealthCreateTelehealthDeeplinkResponse.from_dict(raw)

    def create_appointment_note(
        self, request: AthenaCreateAppointmentNoteRequest
    ) -> AthenaHealthCreateAppointmentNoteResponse:
        appointment_id = request.appointment_id
        note = request.note
        body = self._merge(self._creds, {"appointment_id": appointment_id, "note": note})
        raw = self._post_raw(self._make_path(_SLUG, "create-appointment-note"), body)
        return AthenaHealthCreateAppointmentNoteResponse.from_dict(raw)

    def update_appointment_custom_field(
        self, request: AthenaUpdateAppointmentCustomFieldRequest
    ) -> AthenaHealthUpdateAppointmentCustomFieldResponse:
        appointment_id = request.appointment_id
        name = request.name
        value = request.value
        body = self._merge(self._creds, {"appointment_id": appointment_id, "name": name, "value": value})
        raw = self._post_raw(self._make_path(_SLUG, "update-appointment-custom-field"), body)
        return AthenaHealthUpdateAppointmentCustomFieldResponse.from_dict(raw)

    def list_patient_appointment_reasons(self) -> AthenaHealthListPatientAppointmentReasonsResponse:
        body = dict(self._creds)
        raw = self._post_raw(self._make_path(_SLUG, "list-patient-appointment-reasons"), body)
        return AthenaHealthListPatientAppointmentReasonsResponse.from_dict(raw)

    def list_new_patient_appointment_reasons(self) -> AthenaHealthListNewPatientAppointmentReasonsResponse:
        body = dict(self._creds)
        raw = self._post_raw(self._make_path(_SLUG, "list-new-patient-appointment-reasons"), body)
        return AthenaHealthListNewPatientAppointmentReasonsResponse.from_dict(raw)

    def list_existing_patient_appointment_reasons(self) -> AthenaHealthListExistingPatientAppointmentReasonsResponse:
        body = dict(self._creds)
        raw = self._post_raw(self._make_path(_SLUG, "list-existing-patient-appointment-reasons"), body)
        return AthenaHealthListExistingPatientAppointmentReasonsResponse.from_dict(raw)

    def list_appointment_confirmation_statuses(self) -> AthenaHealthListAppointmentConfirmationStatusesResponse:
        body = dict(self._creds)
        raw = self._post_raw(self._make_path(_SLUG, "list-appointment-confirmation-statuses"), body)
        return AthenaHealthListAppointmentConfirmationStatusesResponse.from_dict(raw)

    def list_appointment_types(
        self, request: AthenaListAppointmentTypesRequest
    ) -> AthenaHealthListAppointmentTypesResponse:
        show_appointment_type_classes = request.show_appointment_type_classes
        body = self._merge(self._creds, {"show_appointment_type_classes": show_appointment_type_classes})
        raw = self._post_raw(self._make_path(_SLUG, "list-appointment-types"), body)
        return AthenaHealthListAppointmentTypesResponse.from_dict(raw)

    def get_appointment_slot_subscription(self) -> AthenaHealthGetAppointmentSlotSubscriptionResponse:
        body = dict(self._creds)
        raw = self._post_raw(self._make_path(_SLUG, "get-appointment-slot-subscription"), body)
        return AthenaHealthGetAppointmentSlotSubscriptionResponse.from_dict(raw)

    def subscribe_appointment_slots(self) -> AthenaHealthSubscribeAppointmentSlotsResponse:
        body = dict(self._creds)
        raw = self._post_raw(self._make_path(_SLUG, "subscribe-appointment-slots"), body)
        return AthenaHealthSubscribeAppointmentSlotsResponse.from_dict(raw)

    def list_encounters_for_patient(
        self, request: AthenaListEncountersForPatientRequest
    ) -> AthenaHealthListEncountersForPatientResponse:
        patient_id = request.patient_id
        department_id = request.department_id
        body = self._merge(self._creds, {"patient_id": patient_id, "department_id": department_id})
        raw = self._post_raw(self._make_path(_SLUG, "list-encounters-for-patient"), body)
        return AthenaHealthListEncountersForPatientResponse.from_dict(raw)

    def get_soap_notes(self, request: AthenaGetSoapNotesRequest) -> AthenaHealthGetSoapNotesResponse:
        encounter_id = request.encounter_id
        body = self._merge(self._creds, {"encounter_id": encounter_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-soap-notes"), body)
        return AthenaHealthGetSoapNotesResponse.from_dict(raw)

    def update_soap_note(self, request: AthenaUpdateSoapNoteRequest) -> AthenaHealthUpdateSoapNoteResponse:
        encounter_id = request.encounter_id
        subjective = request.subjective
        objective = request.objective
        assessment = request.assessment
        plan = request.plan
        body = self._merge(
            self._creds,
            {
                "encounter_id": encounter_id,
                "subjective": subjective,
                "objective": objective,
                "assessment": assessment,
                "plan": plan,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "update-soap-note"), body)
        return AthenaHealthUpdateSoapNoteResponse.from_dict(raw)

    def get_appointment_encounter_summary(
        self, request: AthenaGetAppointmentEncounterSummaryRequest
    ) -> AthenaHealthGetAppointmentEncounterSummaryResponse:
        patient_id = request.patient_id
        appointment_id = request.appointment_id
        skip_amendments = request.skip_amendments
        mobile = request.mobile
        body = self._merge(
            self._creds,
            {
                "patient_id": patient_id,
                "appointment_id": appointment_id,
                "skip_amendments": skip_amendments,
                "mobile": mobile,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-appointment-encounter-summary"), body)
        return AthenaHealthGetAppointmentEncounterSummaryResponse.from_dict(raw)

    def get_encounter_summary(
        self, request: AthenaGetEncounterSummaryRequest
    ) -> AthenaHealthGetEncounterSummaryResponse:
        encounter_id = request.encounter_id
        skip_amendments = request.skip_amendments
        mobile = request.mobile
        body = self._merge(
            self._creds, {"encounter_id": encounter_id, "skip_amendments": skip_amendments, "mobile": mobile}
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-encounter-summary"), body)
        return AthenaHealthGetEncounterSummaryResponse.from_dict(raw)

    def get_encounter_assessment(
        self, request: AthenaGetEncounterAssessmentRequest
    ) -> AthenaHealthGetEncounterAssessmentResponse:
        encounter_id = request.encounter_id
        body = self._merge(self._creds, {"encounter_id": encounter_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-encounter-assessment"), body)
        return AthenaHealthGetEncounterAssessmentResponse.from_dict(raw)

    def update_encounter_assessment(
        self, request: AthenaUpdateEncounterAssessmentRequest
    ) -> AthenaHealthUpdateEncounterAssessmentResponse:
        encounter_id = request.encounter_id
        assessment_text = request.assessment_text
        replace_text = request.replace_text
        body = self._merge(
            self._creds,
            {"encounter_id": encounter_id, "assessment_text": assessment_text, "replace_text": replace_text},
        )
        raw = self._post_raw(self._make_path(_SLUG, "update-encounter-assessment"), body)
        return AthenaHealthUpdateEncounterAssessmentResponse.from_dict(raw)

    def create_lab_order(self, request: AthenaCreateLabOrderRequest) -> AthenaHealthCreateLabOrderResponse:
        encounter_id = request.encounter_id
        diagnosis_snomed_code = request.diagnosis_snomed_code
        loinc = request.loinc
        provider_note = request.provider_note
        body = self._merge(
            self._creds,
            {
                "encounter_id": encounter_id,
                "diagnosis_snomed_code": diagnosis_snomed_code,
                "loinc": loinc,
                "provider_note": provider_note,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "create-lab-order"), body)
        return AthenaHealthCreateLabOrderResponse.from_dict(raw)

    def submit_order(self, request: AthenaSubmitOrderRequest) -> AthenaHealthSubmitOrderResponse:
        encounter_id = request.encounter_id
        order_id = request.order_id
        submit_via = request.submit_via
        body = self._merge(self._creds, {"encounter_id": encounter_id, "order_id": order_id, "submit_via": submit_via})
        raw = self._post_raw(self._make_path(_SLUG, "submit-order"), body)
        return AthenaHealthSubmitOrderResponse.from_dict(raw)

    def list_encounter_orders(
        self, request: AthenaListEncounterOrdersRequest
    ) -> AthenaHealthListEncounterOrdersResponse:
        encounter_id = request.encounter_id
        body = self._merge(self._creds, {"encounter_id": encounter_id})
        raw = self._post_raw(self._make_path(_SLUG, "list-encounter-orders"), body)
        return AthenaHealthListEncounterOrdersResponse.from_dict(raw)

    def list_encounter_reasons(
        self, request: AthenaListEncounterReasonsRequest
    ) -> AthenaHealthListEncounterReasonsResponse:
        encounter_id = request.encounter_id
        body = self._merge(self._creds, {"encounter_id": encounter_id})
        raw = self._post_raw(self._make_path(_SLUG, "list-encounter-reasons"), body)
        return AthenaHealthListEncounterReasonsResponse.from_dict(raw)

    def add_encounter_reason(self, request: AthenaAddEncounterReasonRequest) -> AthenaHealthAddEncounterReasonResponse:
        encounter_id = request.encounter_id
        encounter_reason_id = request.encounter_reason_id
        body = self._merge(self._creds, {"encounter_id": encounter_id, "encounter_reason_id": encounter_reason_id})
        raw = self._post_raw(self._make_path(_SLUG, "add-encounter-reason"), body)
        return AthenaHealthAddEncounterReasonResponse.from_dict(raw)

    def set_encounter_reason_note(
        self, request: AthenaSetEncounterReasonNoteRequest
    ) -> AthenaHealthSetEncounterReasonNoteResponse:
        encounter_id = request.encounter_id
        note_text = request.note_text
        append_text = request.append_text
        body = self._merge(
            self._creds, {"encounter_id": encounter_id, "note_text": note_text, "append_text": append_text}
        )
        raw = self._post_raw(self._make_path(_SLUG, "set-encounter-reason-note"), body)
        return AthenaHealthSetEncounterReasonNoteResponse.from_dict(raw)

    def list_configured_encounter_reasons(
        self, request: AthenaListConfiguredEncounterReasonsRequest
    ) -> AthenaHealthListConfiguredEncounterReasonsResponse:
        limit = request.limit
        body = self._merge(self._creds, {"limit": limit})
        raw = self._post_raw(self._make_path(_SLUG, "list-configured-encounter-reasons"), body)
        return AthenaHealthListConfiguredEncounterReasonsResponse.from_dict(raw)

    def create_encounter_diagnosis(
        self, request: AthenaCreateEncounterDiagnosisRequest
    ) -> AthenaHealthCreateEncounterDiagnosisResponse:
        encounter_id = request.encounter_id
        snomed_code = request.snomed_code
        note = request.note
        body = self._merge(self._creds, {"encounter_id": encounter_id, "snomed_code": snomed_code, "note": note})
        raw = self._post_raw(self._make_path(_SLUG, "create-encounter-diagnosis"), body)
        return AthenaHealthCreateEncounterDiagnosisResponse.from_dict(raw)

    def list_encounter_diagnoses(
        self, request: AthenaListEncounterDiagnosesRequest
    ) -> AthenaHealthListEncounterDiagnosesResponse:
        encounter_id = request.encounter_id
        body = self._merge(self._creds, {"encounter_id": encounter_id})
        raw = self._post_raw(self._make_path(_SLUG, "list-encounter-diagnoses"), body)
        return AthenaHealthListEncounterDiagnosesResponse.from_dict(raw)

    def update_encounter_diagnosis(
        self, request: AthenaUpdateEncounterDiagnosisRequest
    ) -> AthenaHealthUpdateEncounterDiagnosisResponse:
        encounter_id = request.encounter_id
        diagnosis_id = request.diagnosis_id
        snomed_code = request.snomed_code
        note = request.note
        body = self._merge(
            self._creds,
            {"encounter_id": encounter_id, "diagnosis_id": diagnosis_id, "snomed_code": snomed_code, "note": note},
        )
        raw = self._post_raw(self._make_path(_SLUG, "update-encounter-diagnosis"), body)
        return AthenaHealthUpdateEncounterDiagnosisResponse.from_dict(raw)

    def delete_encounter_diagnosis(
        self, request: AthenaDeleteEncounterDiagnosisRequest
    ) -> AthenaHealthDeleteEncounterDiagnosisResponse:
        encounter_id = request.encounter_id
        diagnosis_id = request.diagnosis_id
        body = self._merge(self._creds, {"encounter_id": encounter_id, "diagnosis_id": diagnosis_id})
        raw = self._post_raw(self._make_path(_SLUG, "delete-encounter-diagnosis"), body)
        return AthenaHealthDeleteEncounterDiagnosisResponse.from_dict(raw)

    def get_encounter_hpi(self, request: AthenaGetEncounterHpiRequest) -> AthenaHealthGetEncounterHpiResponse:
        encounter_id = request.encounter_id
        body = self._merge(self._creds, {"encounter_id": encounter_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-encounter-hpi"), body)
        return AthenaHealthGetEncounterHpiResponse.from_dict(raw)

    def update_encounter_hpi(self, request: AthenaUpdateEncounterHpiRequest) -> AthenaHealthUpdateEncounterHpiResponse:
        encounter_id = request.encounter_id
        hpi = request.hpi
        template_ids = request.template_ids
        template_data = request.template_data
        hpi_to_ros = request.hpi_to_ros
        replace_section_note = request.replace_section_note
        section_note = request.section_note
        reported_by = request.reported_by
        body = self._merge(
            self._creds,
            {
                "encounter_id": encounter_id,
                "hpi": hpi,
                "template_ids": template_ids,
                "template_data": template_data,
                "hpi_to_ros": hpi_to_ros,
                "replace_section_note": replace_section_note,
                "section_note": section_note,
                "reported_by": reported_by,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "update-encounter-hpi"), body)
        return AthenaHealthUpdateEncounterHpiResponse.from_dict(raw)

    def get_hpi_templates(self, request: AthenaGetHpiTemplatesRequest) -> AthenaHealthGetHpiTemplatesResponse:
        encounter_id = request.encounter_id
        body = self._merge(self._creds, {"encounter_id": encounter_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-hpi-templates"), body)
        return AthenaHealthGetHpiTemplatesResponse.from_dict(raw)

    def get_review_of_systems(self, request: AthenaGetReviewOfSystemsRequest) -> AthenaHealthGetReviewOfSystemsResponse:
        encounter_id = request.encounter_id
        body = self._merge(self._creds, {"encounter_id": encounter_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-review-of-systems"), body)
        return AthenaHealthGetReviewOfSystemsResponse.from_dict(raw)

    def update_review_of_systems(
        self, request: AthenaUpdateReviewOfSystemsRequest
    ) -> AthenaHealthUpdateReviewOfSystemsResponse:
        encounter_id = request.encounter_id
        hpi_to_ros = request.hpi_to_ros
        reported_by = request.reported_by
        section_note = request.section_note
        template_ids = request.template_ids
        well_child_ros = request.well_child_ros
        review_of_systems = request.review_of_systems
        replace_section_note = request.replace_section_note
        well_child_reported_by = request.well_child_reported_by
        body = self._merge(
            self._creds,
            {
                "encounter_id": encounter_id,
                "hpi_to_ros": hpi_to_ros,
                "reported_by": reported_by,
                "section_note": section_note,
                "template_ids": template_ids,
                "well_child_ros": well_child_ros,
                "review_of_systems": review_of_systems,
                "replace_section_note": replace_section_note,
                "well_child_reported_by": well_child_reported_by,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "update-review-of-systems"), body)
        return AthenaHealthUpdateReviewOfSystemsResponse.from_dict(raw)

    def create_encounter_document(
        self, request: AthenaCreateEncounterDocumentRequest
    ) -> AthenaHealthCreateEncounterDocumentResponse:
        patient_id = request.patient_id
        appointment_id = request.appointment_id
        encounter_id = request.encounter_id
        document = request.document
        document_subclass = request.document_subclass
        body = self._merge(
            self._creds,
            {
                "patient_id": patient_id,
                "appointment_id": appointment_id,
                "encounter_id": encounter_id,
                "document": document,
                "document_subclass": document_subclass,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "create-encounter-document"), body)
        return AthenaHealthCreateEncounterDocumentResponse.from_dict(raw)

    def list_encounter_documents(
        self, request: AthenaListEncounterDocumentsRequest
    ) -> AthenaHealthListEncounterDocumentsResponse:
        patient_id = request.patient_id
        encounter_id = request.encounter_id
        department_id = request.department_id
        body = self._merge(
            self._creds, {"patient_id": patient_id, "encounter_id": encounter_id, "department_id": department_id}
        )
        raw = self._post_raw(self._make_path(_SLUG, "list-encounter-documents"), body)
        return AthenaHealthListEncounterDocumentsResponse.from_dict(raw)

    def delete_encounter_document(
        self, request: AthenaDeleteEncounterDocumentRequest
    ) -> AthenaHealthDeleteEncounterDocumentResponse:
        patient_id = request.patient_id
        encounter_document_id = request.encounter_document_id
        body = self._merge(self._creds, {"patient_id": patient_id, "encounter_document_id": encounter_document_id})
        raw = self._post_raw(self._make_path(_SLUG, "delete-encounter-document"), body)
        return AthenaHealthDeleteEncounterDocumentResponse.from_dict(raw)

    def get_questionnaire_screeners(
        self, request: AthenaGetQuestionnaireScreenersRequest
    ) -> AthenaHealthGetQuestionnaireScreenersResponse:
        patient_id = request.patient_id
        appointment_id = request.appointment_id
        limit = request.limit
        body = self._merge(self._creds, {"patient_id": patient_id, "appointment_id": appointment_id, "limit": limit})
        raw = self._post_raw(self._make_path(_SLUG, "get-questionnaire-screeners"), body)
        return AthenaHealthGetQuestionnaireScreenersResponse.from_dict(raw)

    def submit_questionnaire_screener(
        self, request: AthenaSubmitQuestionnaireScreenerRequest
    ) -> AthenaHealthSubmitQuestionnaireScreenerResponse:
        encounter_id = request.encounter_id
        template_id = request.template_id
        body = self._merge(self._creds, {"encounter_id": encounter_id, "template_id": template_id})
        raw = self._post_raw(self._make_path(_SLUG, "submit-questionnaire-screener"), body)
        return AthenaHealthSubmitQuestionnaireScreenerResponse.from_dict(raw)

    def get_questionnaire_screeners_encounter(
        self, request: AthenaGetQuestionnaireScreenersEncounterRequest
    ) -> AthenaHealthGetQuestionnaireScreenersEncounterResponse:
        encounter_id = request.encounter_id
        body = self._merge(self._creds, {"encounter_id": encounter_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-questionnaire-screeners-encounter"), body)
        return AthenaHealthGetQuestionnaireScreenersEncounterResponse.from_dict(raw)

    def submit_screener_questionnaire_encounter(
        self, request: AthenaSubmitScreenerQuestionnaireEncounterRequest
    ) -> AthenaHealthSubmitScreenerQuestionnaireEncounterResponse:
        encounter_id = request.encounter_id
        score = request.score
        questionnaire_id = request.questionnaire_id
        questions = request.questions
        document_id = request.document_id
        body = self._merge(
            self._creds,
            {
                "encounter_id": encounter_id,
                "score": score,
                "questionnaire_id": questionnaire_id,
                "questions": questions,
                "document_id": document_id,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "submit-screener-questionnaire-encounter"), body)
        return AthenaHealthSubmitScreenerQuestionnaireEncounterResponse.from_dict(raw)

    def list_administered_questionnaire_screeners(
        self, request: AthenaListAdministeredQuestionnaireScreenersRequest
    ) -> AthenaHealthListAdministeredQuestionnaireScreenersResponse:
        patient_id = request.patient_id
        department_id = request.department_id
        show_freetext_answers = request.show_freetext_answers
        limit = request.limit
        offset = request.offset
        body = self._merge(
            self._creds,
            {
                "patient_id": patient_id,
                "department_id": department_id,
                "show_freetext_answers": show_freetext_answers,
                "limit": limit,
                "offset": offset,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "list-administered-questionnaire-screeners"), body)
        return AthenaHealthListAdministeredQuestionnaireScreenersResponse.from_dict(raw)

    def list_questionnaire_screeners(self) -> AthenaHealthListQuestionnaireScreenersResponse:
        body = dict(self._creds)
        raw = self._post_raw(self._make_path(_SLUG, "list-questionnaire-screeners"), body)
        return AthenaHealthListQuestionnaireScreenersResponse.from_dict(raw)

    def list_providers(self) -> AthenaHealthListProvidersResponse:
        body = dict(self._creds)
        raw = self._post_raw(self._make_path(_SLUG, "list-providers"), body)
        return AthenaHealthListProvidersResponse.from_dict(raw)

    def get_provider(self, request: AthenaGetProviderRequest) -> AthenaHealthGetProviderResponse:
        provider_id = request.provider_id
        body = self._merge(self._creds, {"provider_id": provider_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-provider"), body)
        return AthenaHealthGetProviderResponse.from_dict(raw)

    def get_department(self, request: AthenaGetDepartmentRequest) -> AthenaHealthGetDepartmentResponse:
        department_id = request.department_id
        body = self._merge(self._creds, {"department_id": department_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-department"), body)
        return AthenaHealthGetDepartmentResponse.from_dict(raw)

    def list_departments(self) -> AthenaHealthListDepartmentsResponse:
        body = dict(self._creds)
        raw = self._post_raw(self._make_path(_SLUG, "list-departments"), body)
        return AthenaHealthListDepartmentsResponse.from_dict(raw)

    def get_practice_info(self) -> AthenaHealthGetPracticeInfoResponse:
        body = dict(self._creds)
        raw = self._post_raw(self._make_path(_SLUG, "get-practice-info"), body)
        return AthenaHealthGetPracticeInfoResponse.from_dict(raw)

    def check_in_patient(self, request: AthenaCheckInPatientRequest) -> AthenaHealthCheckInPatientResponse:
        appointment_id = request.appointment_id
        body = self._merge(self._creds, {"appointment_id": appointment_id})
        raw = self._post_raw(self._make_path(_SLUG, "check-in-patient"), body)
        return AthenaHealthCheckInPatientResponse.from_dict(raw)

    def list_closed_claims(self, request: AthenaListClosedClaimsRequest) -> AthenaHealthListClosedClaimsResponse:
        patient_id = request.patient_id
        department_id = request.department_id
        body = self._merge(self._creds, {"patient_id": patient_id, "department_id": department_id})
        raw = self._post_raw(self._make_path(_SLUG, "list-closed-claims"), body)
        return AthenaHealthListClosedClaimsResponse.from_dict(raw)

    def list_open_claims(self, request: AthenaListOpenClaimsRequest) -> AthenaHealthListOpenClaimsResponse:
        patient_id = request.patient_id
        department_id = request.department_id
        body = self._merge(self._creds, {"patient_id": patient_id, "department_id": department_id})
        raw = self._post_raw(self._make_path(_SLUG, "list-open-claims"), body)
        return AthenaHealthListOpenClaimsResponse.from_dict(raw)

    def list_open_claims_detailed(
        self, request: AthenaListOpenClaimsDetailedRequest
    ) -> AthenaHealthListOpenClaimsDetailedResponse:
        patient_id = request.patient_id
        department_id = request.department_id
        body = self._merge(self._creds, {"patient_id": patient_id, "department_id": department_id})
        raw = self._post_raw(self._make_path(_SLUG, "list-open-claims-detailed"), body)
        return AthenaHealthListOpenClaimsDetailedResponse.from_dict(raw)

    def get_claim(self, request: AthenaGetClaimRequest) -> AthenaHealthGetClaimResponse:
        claim_id = request.claim_id
        body = self._merge(self._creds, {"claim_id": claim_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-claim"), body)
        return AthenaHealthGetClaimResponse.from_dict(raw)

    def get_clinical_provider(
        self, request: AthenaGetClinicalProviderRequest
    ) -> AthenaHealthGetClinicalProviderResponse:
        clinical_provider_id = request.clinical_provider_id
        body = self._merge(self._creds, {"clinical_provider_id": clinical_provider_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-clinical-provider"), body)
        return AthenaHealthGetClinicalProviderResponse.from_dict(raw)

    def search_clinical_providers(
        self, request: AthenaSearchClinicalProvidersRequest
    ) -> AthenaHealthSearchClinicalProvidersResponse:
        name = request.name
        state = request.state
        city = request.city
        body = self._merge(self._creds, {"name": name, "state": state, "city": city})
        raw = self._post_raw(self._make_path(_SLUG, "search-clinical-providers"), body)
        return AthenaHealthSearchClinicalProvidersResponse.from_dict(raw)

    def list_care_plans(self, request: AthenaListCarePlansRequest) -> AthenaHealthListCarePlansResponse:
        patient_id = request.patient_id
        status = request.status
        category = request.category
        date = request.date
        third_party_username = request.third_party_username
        patient_facing_call = request.patient_facing_call
        department_id = request.department_id
        body = self._merge(
            self._creds,
            {
                "patient_id": patient_id,
                "status": status,
                "category": category,
                "date": date,
                "third_party_username": third_party_username,
                "patient_facing_call": patient_facing_call,
                "department_id": department_id,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "list-care-plans"), body)
        return AthenaHealthListCarePlansResponse.from_dict(raw)

    def get_assess_plan_care_plan(
        self, request: AthenaGetAssessPlanCarePlanRequest
    ) -> AthenaHealthGetAssessPlanCarePlanResponse:
        patient_id = request.patient_id
        assess_plan_id = request.assess_plan_id
        department_id = request.department_id
        body = self._merge(
            self._creds, {"patient_id": patient_id, "assess_plan_id": assess_plan_id, "department_id": department_id}
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-assess-plan-care-plan"), body)
        return AthenaHealthGetAssessPlanCarePlanResponse.from_dict(raw)

    def get_care_team_care_plan(
        self, request: AthenaGetCareTeamCarePlanRequest
    ) -> AthenaHealthGetCareTeamCarePlanResponse:
        patient_id = request.patient_id
        care_team_id = request.care_team_id
        department_id = request.department_id
        body = self._merge(
            self._creds, {"patient_id": patient_id, "care_team_id": care_team_id, "department_id": department_id}
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-care-team-care-plan"), body)
        return AthenaHealthGetCareTeamCarePlanResponse.from_dict(raw)

    def get_fhir_resource(self, request: AthenaGetFhirResourceRequest) -> AthenaHealthGetFhirResourceResponse:
        resource_path = request.resource_path
        department_id = request.department_id
        body = self._merge(self._creds, {"resource_path": resource_path, "department_id": department_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-fhir-resource"), body)
        return AthenaHealthGetFhirResourceResponse.from_dict(raw)

    def get_fhir_resource_binary(
        self, request: AthenaGetFhirResourceBinaryRequest
    ) -> AthenaHealthGetFhirResourceBinaryResponse:
        resource_path = request.resource_path
        department_id = request.department_id
        body = self._merge(self._creds, {"resource_path": resource_path, "department_id": department_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-fhir-resource-binary"), body)
        return AthenaHealthGetFhirResourceBinaryResponse.from_dict(raw)
