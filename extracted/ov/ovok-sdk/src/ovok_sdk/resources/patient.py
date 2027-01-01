"""FHIR reads for the signed-in patient: appointments, measurements, care plans and more."""

from __future__ import annotations

from typing import Any

from ovok_sdk.http.client import HttpClient
from ovok_sdk.http.request import RequestOptions
from ovok_sdk.http.url import QueryParams, to_query_string
from ovok_sdk.resources.fhir import FhirResource

Resource = dict[str, Any]


class FhirListResource:
    """Lists one FHIR resource type, returning the first page as a list.

    Args:
        fhir: The FHIR client.
        resource_type: FHIR resource type to list.
    """

    def __init__(self, fhir: FhirResource, resource_type: str) -> None:
        self._fhir = fhir
        self._resource_type = resource_type

    def list(self, params: QueryParams | None = None, *, options: RequestOptions | None = None) -> list[Resource]:
        """List resources of this type.

        Args:
            params: FHIR search parameters.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The resources on the first page of results.
        """
        return self._fhir.search(self._resource_type, params, options=options).data


class FhirRecordsResource(FhirListResource):
    """Lists and reads one FHIR resource type."""

    def retrieve(self, resource_id: str, *, options: RequestOptions | None = None) -> Resource:
        """Read one resource by ID.

        Args:
            resource_id: The resource's logical ID.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The resource.

        Raises:
            OvokNotFoundError: The resource does not exist.
        """
        return self._fhir.read(self._resource_type, resource_id, options=options)


class AppointmentsResource(FhirRecordsResource):
    """Lists, reads, creates and updates FHIR Appointments.

    Args:
        fhir: The FHIR client.
    """

    def __init__(self, fhir: FhirResource) -> None:
        super().__init__(fhir, "Appointment")

    def create(self, appointment: Resource, *, options: RequestOptions | None = None) -> Resource:
        """Create an Appointment.

        Args:
            appointment: The Appointment resource.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The created Appointment.
        """
        return self._fhir.create(appointment, options=options)

    def update(self, appointment_id: str, appointment: Resource, *, options: RequestOptions | None = None) -> Resource:
        """Replace an Appointment.

        Args:
            appointment_id: The Appointment's ID; it overrides any `id` in `appointment`.
            appointment: The full Appointment resource.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The updated Appointment.
        """
        return self._fhir.update({**appointment, "id": appointment_id}, options=options)


class PatientResource:
    """Patient-facing FHIR data, one attribute per resource type.

    Created by `Ovok`; access it as `ovok.patient`. Attributes: `appointments`, `schedules`,
    `slots`, `measurements` (Observations), `care_plans`, `questionnaires`,
    `questionnaire_responses`, `devices` and `notifications` (CommunicationRequests).
    """

    def __init__(self, http: HttpClient, fhir: FhirResource) -> None:
        self._http = http
        self.appointments = AppointmentsResource(fhir)
        self.schedules = FhirListResource(fhir, "Schedule")
        self.slots = FhirListResource(fhir, "Slot")
        self.measurements = FhirRecordsResource(fhir, "Observation")
        self.care_plans = FhirRecordsResource(fhir, "CarePlan")
        self.questionnaires = FhirRecordsResource(fhir, "Questionnaire")
        self.questionnaire_responses = FhirRecordsResource(
            fhir, "QuestionnaireResponse"
        )
        self.devices = FhirRecordsResource(fhir, "Device")
        self.notifications = FhirRecordsResource(fhir, "CommunicationRequest")

    def latest_observations(
        self,
        params: QueryParams | None = None,
        *,
        options: RequestOptions | None = None,
    ) -> Resource:
        """Read the latest Observations per code with FHIR `$lastn`.

        Args:
            params: `$lastn` search parameters, such as `patient`, `code` or `max`.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            A searchset Bundle.
        """
        return self._http.get(f"fhir/Observation/$lastn{to_query_string(params or {})}", options=options)

    def dashboard(
        self,
        params: dict[str, Any] | None = None,
        *,
        options: RequestOptions | None = None,
    ) -> dict[str, Any]:
        """Load the signed-in patient's profile, latest Observations, history and care plans.

        Each search defaults its `patient` parameter to the signed-in patient.

        Args:
            params: Optional search parameters keyed by `latest_observations`,
                `measurement_history` and `care_plans`.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            A dict with `profile`, `latest_observations`, `measurement_history` and `care_plans`.
        """
        queries = params or {}
        profile = self._http.get("auth/me", options=options)
        patient = f"Patient/{profile['profile']['id']}"
        latest = self.latest_observations(
            _with_patient(queries.get("latest_observations"), patient)
        )
        history = self.measurements.list(
            _with_patient(queries.get("measurement_history"), patient)
        )
        care_plans = self.care_plans.list(
            _with_patient(queries.get("care_plans"), patient)
        )

        return {
            "profile": profile,
            "latest_observations": latest,
            "measurement_history": history,
            "care_plans": care_plans,
        }


def _with_patient(query: QueryParams | None, patient: str) -> QueryParams:
    values = dict(query or {})
    if values.get("patient") is None:
        values["patient"] = patient
    return values
