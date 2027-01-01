from __future__ import annotations

from ..config import Environment
from ..models.openapi_generated.ehr.models import (
    GetHealthRecordResponse,
    ListAllergiesResponse,
    ListConditionsResponse,
    ListDiagnosticsResponse,
    ListDirectivesResponse,
    ListEncountersResponse,
    ListFamilyHistoryResponse,
    ListFunctionalStatusResponse,
    ListImmunizationsResponse,
    ListMedicationsResponse,
    ListObservationsResponse,
    ListProceduresResponse,
    ListQuestionnaireResponsesResponse,
    ListSocialHistoryResponse,
    ListVitalsResponse,
)
from .base import TypedClient


class EhrClient(TypedClient):
    """Client for the HC EHR API.

    Provides read-only consolidated clinical record access for a patient:
    allergies, conditions, diagnostics, directives, encounters, family history,
    functional status, immunizations, medications, observations, procedures,
    questionnaire responses, social history, vitals, and the consolidated health
    record.

    Every method takes an explicit `patient_id`. When the caller holds a
    PATIENT-pool token, the backend enforces server-side that `patient_id`
    must be that patient's own FHIR id (403 otherwise).
    """

    def __init__(
        self,
        environment: Environment,
        access_token: str | None = None,
        timeout: float = 30.0,
        *,
        base_url_override: str | None = None,
    ):
        super().__init__(environment, "ehr", access_token, timeout, base_url_override=base_url_override)

    def connect(self) -> dict:
        """Health-check — GET /connect (no auth)."""
        return self.get("/connect", auth=False)

    def list_allergies(self, patient_id: str) -> ListAllergiesResponse:
        """List a patient's allergies."""
        return self.model(ListAllergiesResponse, self.get(f"/patients/{patient_id}/allergies"))

    def list_conditions(self, patient_id: str, clinical_status: str | None = None) -> ListConditionsResponse:
        """List a patient's conditions, optionally filtered by clinical_status."""
        params = {"clinical_status": clinical_status} if clinical_status else None
        return self.model(ListConditionsResponse, self.get(f"/patients/{patient_id}/conditions", params=params))

    def list_diagnostics(self, patient_id: str, code: str | None = None) -> ListDiagnosticsResponse:
        """List a patient's diagnostic/lab observations, optionally filtered by LOINC code."""
        params = {"code": code} if code else None
        return self.model(ListDiagnosticsResponse, self.get(f"/patients/{patient_id}/diagnostics", params=params))

    def list_directives(self, patient_id: str) -> ListDirectivesResponse:
        """List a patient's advance directives."""
        return self.model(ListDirectivesResponse, self.get(f"/patients/{patient_id}/directives"))

    def list_encounters(self, patient_id: str, status: str | None = None) -> ListEncountersResponse:
        """List a patient's encounters, optionally filtered by status."""
        params = {"status": status} if status else None
        return self.model(ListEncountersResponse, self.get(f"/patients/{patient_id}/encounters", params=params))

    def list_family_history(self, patient_id: str) -> ListFamilyHistoryResponse:
        """List a patient's family history."""
        return self.model(ListFamilyHistoryResponse, self.get(f"/patients/{patient_id}/family-history"))

    def list_functional_status(self, patient_id: str) -> ListFunctionalStatusResponse:
        """List a patient's functional status as serialized ClinicalObservation domain models (never raw FHIR)."""
        return self.model(ListFunctionalStatusResponse, self.get(f"/patients/{patient_id}/functional-status"))

    def list_immunizations(self, patient_id: str) -> ListImmunizationsResponse:
        """List a patient's immunizations."""
        return self.model(ListImmunizationsResponse, self.get(f"/patients/{patient_id}/immunizations"))

    def list_medications(self, patient_id: str, resource_type: str | None = None) -> ListMedicationsResponse:
        """List a patient's medications, optionally filtered by resource_type."""
        params = {"resource_type": resource_type} if resource_type else None
        return self.model(ListMedicationsResponse, self.get(f"/patients/{patient_id}/medications", params=params))

    def list_observations(self, patient_id: str, category: str | None = None) -> ListObservationsResponse:
        """List a patient's observations, optionally filtered by category.

        Returns serialized ``ClinicalObservation`` domain models — never raw
        FHIR. Vital-sign observations are excluded by default (use
        ``list_vitals`` for those); pass ``category="vital-signs"`` explicitly
        to include them here.
        """
        params = {"category": category} if category else None
        return self.model(ListObservationsResponse, self.get(f"/patients/{patient_id}/observations", params=params))

    def list_procedures(self, patient_id: str) -> ListProceduresResponse:
        """List a patient's procedures."""
        return self.model(ListProceduresResponse, self.get(f"/patients/{patient_id}/procedures"))

    def list_questionnaire_responses(
        self, patient_id: str, questionnaire_url: str | None = None
    ) -> ListQuestionnaireResponsesResponse:
        """List a patient's questionnaire responses, optionally filtered by questionnaire_url."""
        params = {"questionnaire_url": questionnaire_url} if questionnaire_url else None
        return self.model(
            ListQuestionnaireResponsesResponse,
            self.get(f"/patients/{patient_id}/questionnaire-responses", params=params),
        )

    def get_health_record(self, patient_id: str) -> GetHealthRecordResponse:
        """Get a patient's consolidated health record.

        The record carries its mapped domain sections (social/functional/
        gyn/perinatal history, encounters, vitals, diagnostics, ...) but no
        raw ``observations`` bucket — list general observations with
        ``list_observations`` (vital signs excluded) and vital signs with
        ``list_vitals``. The vitals section is the full history serialized
        as ``VitalReading`` domain models (never raw FHIR).
        """
        return self.model(GetHealthRecordResponse, self.get(f"/patients/{patient_id}/record"))

    def list_social_history(self, patient_id: str) -> ListSocialHistoryResponse:
        """List a patient's social history as serialized ClinicalObservation domain models (never raw FHIR)."""
        return self.model(ListSocialHistoryResponse, self.get(f"/patients/{patient_id}/social-history"))

    def list_vitals(
        self, patient_id: str, date_from: str | None = None, date_to: str | None = None, type: str | None = None
    ) -> ListVitalsResponse:
        """List a patient's vitals, optionally filtered by date range and type.

        Returns the full history serialized as ``VitalReading`` domain models
        (never raw FHIR; blood-pressure panels carry systolic and diastolic).
        The only place vital-sign observations are returned —
        ``list_observations`` excludes them by default.
        """
        params = {k: v for k, v in {"date_from": date_from, "date_to": date_to, "type": type}.items() if v is not None}
        return self.model(ListVitalsResponse, self.get(f"/patients/{patient_id}/vitals", params=params or None))
