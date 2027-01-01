from __future__ import annotations

from ...models.base import JsonValue
from ..base import ConnectorClient
from .generated_requests import (
    GrokChooseEncounterReasonsFromListRequest,
    GrokChooseHealthServiceFromListRequest,
    GrokChooseTemplatesFromListRequest,
    GrokConvertCcdaToFhirRequest,
    GrokConvertFhirToCcdaRequest,
    GrokConvertFhirToCcdaWithChunkingRequest,
    GrokCreateClinicalNotesRequest,
    GrokCreateEhrSummaryRequest,
    GrokCreateHpiSummaryRequest,
    GrokCreateScreeningSummaryRequest,
    GrokGeneralGrokRequestRequest,
    GrokGetUmlsCodesRequest,
)
from .models import (
    GrokChooseEncounterReasonsFromListResponse,
    GrokChooseHealthServiceFromListResponse,
    GrokChooseTemplatesFromListResponse,
    GrokConvertCcdaToFhirResponse,
    GrokConvertFhirToCcdaResponse,
    GrokConvertFhirToCcdaWithChunkingResponse,
    GrokCreateClinicalNotesResponse,
    GrokCreateEhrSummaryResponse,
    GrokCreateHpiSummaryResponse,
    GrokCreateScreeningSummaryResponse,
    GrokGeneralGrokRequestResponse,
    GrokGetUmlsCodesResponse,
)

#: Slug used in every gateway path for this connector.
_SLUG = "grok"


class GrokClient(ConnectorClient):
    """SDK client for the Grok connector."""

    def __init__(
        self,
        gateway_url: str,
        *,
        api_key: str,
        access_token: str | None = None,
        timeout: float = 30.0,
    ) -> None:
        super().__init__(gateway_url, access_token=access_token, timeout=timeout)
        self._require_credentials("grok", api_key=api_key)
        self._creds: dict[str, JsonValue] = {"api_key": api_key}

    def get_umls_codes(self, request: GrokGetUmlsCodesRequest) -> GrokGetUmlsCodesResponse:
        content = request.content
        model = request.model
        max_tokens = request.max_tokens
        temperature = request.temperature
        body = self._merge(
            self._creds, {"content": content, "model": model, "max_tokens": max_tokens, "temperature": temperature}
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-umls-codes"), body)
        return GrokGetUmlsCodesResponse.from_dict(raw)

    def convert_ccda_to_fhir(self, request: GrokConvertCcdaToFhirRequest) -> GrokConvertCcdaToFhirResponse:
        content = request.content
        model = request.model
        max_tokens = request.max_tokens
        temperature = request.temperature
        body = self._merge(
            self._creds, {"content": content, "model": model, "max_tokens": max_tokens, "temperature": temperature}
        )
        raw = self._post_raw(self._make_path(_SLUG, "convert-ccda-to-fhir"), body)
        return GrokConvertCcdaToFhirResponse.from_dict(raw)

    def convert_fhir_to_ccda(self, request: GrokConvertFhirToCcdaRequest) -> GrokConvertFhirToCcdaResponse:
        content = request.content
        birth_time = request.birth_time
        model = request.model
        max_tokens = request.max_tokens
        temperature = request.temperature
        body = self._merge(
            self._creds,
            {
                "content": content,
                "birth_time": birth_time,
                "model": model,
                "max_tokens": max_tokens,
                "temperature": temperature,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "convert-fhir-to-ccda"), body)
        return GrokConvertFhirToCcdaResponse.from_dict(raw)

    def general_grok_request(self, request: GrokGeneralGrokRequestRequest) -> GrokGeneralGrokRequestResponse:
        content = request.content
        model = request.model
        max_tokens = request.max_tokens
        temperature = request.temperature
        body = self._merge(
            self._creds, {"content": content, "model": model, "max_tokens": max_tokens, "temperature": temperature}
        )
        raw = self._post_raw(self._make_path(_SLUG, "general-grok-request"), body)
        return GrokGeneralGrokRequestResponse.from_dict(raw)

    def convert_fhir_to_ccda_with_chunking(
        self, request: GrokConvertFhirToCcdaWithChunkingRequest
    ) -> GrokConvertFhirToCcdaWithChunkingResponse:
        content = request.content
        model = request.model
        max_tokens = request.max_tokens
        temperature = request.temperature
        body = self._merge(
            self._creds, {"content": content, "model": model, "max_tokens": max_tokens, "temperature": temperature}
        )
        raw = self._post_raw(self._make_path(_SLUG, "convert-fhir-to-ccda-with-chunking"), body)
        return GrokConvertFhirToCcdaWithChunkingResponse.from_dict(raw)

    def create_clinical_notes(self, request: GrokCreateClinicalNotesRequest) -> GrokCreateClinicalNotesResponse:
        conversation_notes = request.conversation_notes
        model = request.model
        max_tokens = request.max_tokens
        temperature = request.temperature
        body = self._merge(
            self._creds,
            {
                "conversation_notes": conversation_notes,
                "model": model,
                "max_tokens": max_tokens,
                "temperature": temperature,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "create-clinical-notes"), body)
        return GrokCreateClinicalNotesResponse.from_dict(raw)

    def choose_encounter_reasons_from_list(
        self, request: GrokChooseEncounterReasonsFromListRequest
    ) -> GrokChooseEncounterReasonsFromListResponse:
        patient_summary_complaint = request.patient_summary_complaint
        encounter_configured_reasons = request.encounter_configured_reasons
        model = request.model
        max_tokens = request.max_tokens
        temperature = request.temperature
        body = self._merge(
            self._creds,
            {
                "patient_summary_complaint": patient_summary_complaint,
                "encounter_configured_reasons": encounter_configured_reasons,
                "model": model,
                "max_tokens": max_tokens,
                "temperature": temperature,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "choose-encounter-reasons-from-list"), body)
        return GrokChooseEncounterReasonsFromListResponse.from_dict(raw)

    def choose_templates_from_list(
        self, request: GrokChooseTemplatesFromListRequest
    ) -> GrokChooseTemplatesFromListResponse:
        patient_summary_hpi = request.patient_summary_hpi
        json_reference_templates = request.json_reference_templates
        model = request.model
        max_tokens = request.max_tokens
        temperature = request.temperature
        body = self._merge(
            self._creds,
            {
                "patient_summary_hpi": patient_summary_hpi,
                "json_reference_templates": json_reference_templates,
                "model": model,
                "max_tokens": max_tokens,
                "temperature": temperature,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "choose-templates-from-list"), body)
        return GrokChooseTemplatesFromListResponse.from_dict(raw)

    def create_hpi_summary(self, request: GrokCreateHpiSummaryRequest) -> GrokCreateHpiSummaryResponse:
        conversation_notes = request.conversation_notes
        model = request.model
        max_tokens = request.max_tokens
        temperature = request.temperature
        body = self._merge(
            self._creds,
            {
                "conversation_notes": conversation_notes,
                "model": model,
                "max_tokens": max_tokens,
                "temperature": temperature,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "create-hpi-summary"), body)
        return GrokCreateHpiSummaryResponse.from_dict(raw)

    def create_screening_summary(
        self, request: GrokCreateScreeningSummaryRequest
    ) -> GrokCreateScreeningSummaryResponse:
        conversation_notes = request.conversation_notes
        model = request.model
        max_tokens = request.max_tokens
        temperature = request.temperature
        body = self._merge(
            self._creds,
            {
                "conversation_notes": conversation_notes,
                "model": model,
                "max_tokens": max_tokens,
                "temperature": temperature,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "create-screening-summary"), body)
        return GrokCreateScreeningSummaryResponse.from_dict(raw)

    def choose_health_service_from_list(
        self, request: GrokChooseHealthServiceFromListRequest
    ) -> GrokChooseHealthServiceFromListResponse:
        patient_summary_hpi = request.patient_summary_hpi
        json_list_of_health_services = request.json_list_of_health_services
        model = request.model
        max_tokens = request.max_tokens
        temperature = request.temperature
        body = self._merge(
            self._creds,
            {
                "patient_summary_hpi": patient_summary_hpi,
                "json_list_of_health_services": json_list_of_health_services,
                "model": model,
                "max_tokens": max_tokens,
                "temperature": temperature,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "choose-health-service-from-list"), body)
        return GrokChooseHealthServiceFromListResponse.from_dict(raw)

    def create_ehr_summary(self, request: GrokCreateEhrSummaryRequest) -> GrokCreateEhrSummaryResponse:
        patient_data_json = request.patient_data_json
        is_kg_format = request.is_kg_format
        model = request.model
        max_tokens = request.max_tokens
        temperature = request.temperature
        body = self._merge(
            self._creds,
            {
                "patient_data_json": patient_data_json,
                "is_kg_format": is_kg_format,
                "model": model,
                "max_tokens": max_tokens,
                "temperature": temperature,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "create-ehr-summary"), body)
        return GrokCreateEhrSummaryResponse.from_dict(raw)
