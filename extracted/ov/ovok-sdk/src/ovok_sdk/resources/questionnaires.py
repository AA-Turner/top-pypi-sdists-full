"""Questionnaire population and QuestionnaireResponse submission and extraction."""

from __future__ import annotations

from typing import Any

from ovok_sdk.http.client import HttpClient
from ovok_sdk.http.request import RequestOptions
from ovok_sdk.http.url import path_segment
from ovok_sdk.resources.fhir import FhirResource

Resource = dict[str, Any]


class QuestionnairesResource:
    """Questionnaire operations. Created by `Ovok`; access it as `ovok.questionnaires`."""

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def populate(
        self,
        questionnaire_id: str,
        parameters: Resource | None = None,
        *,
        options: RequestOptions | None = None,
    ) -> Resource:
        """Populate a Questionnaire into a draft QuestionnaireResponse with FHIR `$populate`.

        Args:
            questionnaire_id: The Questionnaire's ID.
            parameters: A FHIR Parameters resource; defaults to an empty one.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The `$populate` result, usually Parameters holding the QuestionnaireResponse.
        """
        body = (
            parameters
            if parameters is not None
            else {"resourceType": "Parameters", "parameter": []}
        )
        return self._http.post(
            f"fhir/Questionnaire/{path_segment(questionnaire_id)}/$populate", body, options=options
        )


class QuestionnaireResponsesResource:
    """Submits and extracts QuestionnaireResponses.

    Created by `Ovok`; access it as `ovok.questionnaire_responses`.
    """

    def __init__(self, http: HttpClient, fhir: FhirResource) -> None:
        self._http = http
        self._fhir = fhir

    def submit(self, response: Resource, *, options: RequestOptions | None = None) -> Resource:
        """Create a QuestionnaireResponse in a transaction Bundle.

        Args:
            response: The QuestionnaireResponse resource.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The transaction-response Bundle.
        """
        return self.submit_with_observations(response, [], options=options)

    def submit_with_observations(
        self,
        response: Resource,
        observations: list[Resource],
        *,
        options: RequestOptions | None = None,
    ) -> Resource:
        """Create a QuestionnaireResponse and its Observations in one transaction.

        A resource with an `id` is sent with that `fullUrl`, so the others can reference it.

        Args:
            response: The QuestionnaireResponse resource.
            observations: Observations to create alongside it.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The transaction-response Bundle.
        """
        entries = [
            _create_entry(response),
            *(_create_entry(observation) for observation in observations),
        ]
        return self._fhir.batch(
            {"resourceType": "Bundle", "type": "transaction", "entry": entries}, options=options
        )

    def extract(self, response_id: str, *, options: RequestOptions | None = None) -> Resource:
        """Extract resources from a stored QuestionnaireResponse with FHIR `$extract`.

        Args:
            response_id: The QuestionnaireResponse's ID.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The `$extract` result.
        """
        return self._http.post(
            f"fhir/QuestionnaireResponse/{path_segment(response_id)}/$extract", {}, options=options
        )


def _create_entry(resource: Resource) -> dict[str, Any]:
    entry: dict[str, Any] = {
        "request": {"method": "POST", "url": resource["resourceType"]},
        "resource": resource,
    }
    if resource.get("id") is not None:
        entry["fullUrl"] = resource["id"]
    return entry
