"""Generic FHIR R4 reads, searches, writes and batches."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from ovok_sdk.errors import OvokErrorDetails, OvokValidationError
from ovok_sdk.http.client import HttpClient
from ovok_sdk.http.request import HttpRequest, RequestOptions
from ovok_sdk.http.url import QueryParams, path_segment, to_search_query
from ovok_sdk.paging import Page, bundle_page

Resource = dict[str, Any]
PatchOperation = Mapping[str, Any]

FHIR_JSON = "application/fhir+json"
READ_HEADERS = {"Accept": FHIR_JSON}
WRITE_HEADERS = {"Accept": FHIR_JSON, "Content-Type": FHIR_JSON}
PATCH_HEADERS = {"Accept": FHIR_JSON, "Content-Type": "application/json-patch+json"}
IF_NONE_EXIST_HEADER = "If-None-Exist"
FHIR_BASE = ""
SINGLE_MATCH = 1


class FhirResource:
    """Generic FHIR R4 on `{base_url}/{fhir_path}`.

    Created by `Ovok`; access it as `ovok.fhir`. Resources are plain dicts in FHIR JSON shape.

    Examples:
        ```python
        patient = ovok.fhir.read("Patient", "patient-id")
        page = ovok.fhir.search("Observation", {"patient": "Patient/patient-id"})
        ```
    """

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def read(self, resource_type: str, resource_id: str, *, options: RequestOptions | None = None) -> Resource:
        """Read one resource by type and ID.

        Args:
            resource_type: FHIR resource type, such as `"Patient"`.
            resource_id: The resource's logical ID.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The resource.

        Raises:
            OvokNotFoundError: The resource does not exist.
        """
        request = HttpRequest("GET", _resource_path(resource_type, resource_id), headers=READ_HEADERS)
        return self._http.send(request, options=options)

    def search(
        self,
        resource_type: str,
        params: QueryParams | None = None,
        *,
        options: RequestOptions | None = None,
    ) -> Page[Resource]:
        """Search one resource type and return the first page of matches.

        A list value repeats its parameter, which FHIR reads as AND.

        Args:
            resource_type: FHIR resource type to search.
            params: FHIR search parameters.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The first page; call `next_page()` or `auto_paging_iter()` for the rest.
        """
        return self._search_page(resource_type, to_search_query(params or {}), options=options)

    def search_one(
        self,
        resource_type: str,
        params: QueryParams | None = None,
        *,
        options: RequestOptions | None = None,
    ) -> Resource | None:
        """Return the first resource matching a search, or None.

        Args:
            resource_type: FHIR resource type to search.
            params: FHIR search parameters; `_count` is set to 1.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The first match, or None when nothing matches.
        """
        page = self.search(resource_type, {**(params or {}), "_count": SINGLE_MATCH}, options=options)
        return next(iter(page.data), None)

    def create(
        self,
        resource: Resource,
        *,
        if_none_exist: str | None = None,
        options: RequestOptions | None = None,
    ) -> Resource:
        """Create a resource of its `resourceType`.

        With `if_none_exist`, a retry cannot create a duplicate, so the request is safe to repeat.

        Args:
            resource: The resource to create; it needs `resourceType`.
            if_none_exist: FHIR search query for a conditional create, such as `"identifier=x|1"`.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The created (or matched) resource.

        Raises:
            OvokValidationError: The resource has no `resourceType`.
        """
        condition = {} if if_none_exist is None else {IF_NONE_EXIST_HEADER: if_none_exist}
        request = HttpRequest(
            "POST",
            path_segment(_type_of(resource)),
            resource,
            {**WRITE_HEADERS, **condition},
            idempotent=if_none_exist is not None,
        )
        return self._http.send(request, options=options)

    def update(self, resource: Resource, *, options: RequestOptions | None = None) -> Resource:
        """Replace a resource with a PUT to its type and ID.

        Args:
            resource: The full resource; it needs `resourceType` and `id`.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The updated resource.

        Raises:
            OvokValidationError: The resource has no `resourceType` or `id`.
        """
        path = _resource_path(_type_of(resource), _id_of(resource))
        return self._http.send(HttpRequest("PUT", path, resource, WRITE_HEADERS), options=options)

    def patch(
        self,
        resource_type: str,
        resource_id: str,
        operations: Sequence[PatchOperation],
        *,
        options: RequestOptions | None = None,
    ) -> Resource:
        """Apply JSON Patch operations to a resource.

        Args:
            resource_type: FHIR resource type.
            resource_id: The resource's logical ID.
            operations: JSON Patch operations, such as `{"op": "replace", "path": "/active", "value": False}`.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The patched resource.
        """
        path = _resource_path(resource_type, resource_id)
        return self._http.send(HttpRequest("PATCH", path, list(operations), PATCH_HEADERS), options=options)

    def delete(self, resource_type: str, resource_id: str, *, options: RequestOptions | None = None) -> None:
        """Delete a resource.

        Args:
            resource_type: FHIR resource type.
            resource_id: The resource's logical ID.
            options: Per-request options; `timeout` overrides the client's.
        """
        request = HttpRequest("DELETE", _resource_path(resource_type, resource_id), headers=READ_HEADERS)
        self._http.send(request, options=options)

    def batch(self, bundle: Resource, *, options: RequestOptions | None = None) -> Resource:
        """Post a `batch` or `transaction` Bundle to the FHIR base.

        Args:
            bundle: The Bundle resource.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The response Bundle.
        """
        return self._http.send(HttpRequest("POST", FHIR_BASE, bundle, WRITE_HEADERS), options=options)

    def _search_page(self, resource_type: str, query: str, *, options: RequestOptions | None = None) -> Page[Resource]:
        path = f"{path_segment(resource_type)}{query}"
        bundle = self._http.send(HttpRequest("GET", path, headers=READ_HEADERS), options=options)
        return bundle_page(bundle, lambda next_query: self._search_page(resource_type, next_query, options=options))


def _resource_path(resource_type: str, resource_id: str) -> str:
    return f"{path_segment(resource_type)}/{path_segment(resource_id)}"


def _type_of(resource: Resource) -> str:
    return _require(resource, "resourceType")


def _id_of(resource: Resource) -> str:
    return _require(resource, "id")


def _require(resource: Resource, member: str) -> str:
    value = resource.get(member)
    if isinstance(value, str) and value:
        return value
    raise OvokValidationError(OvokErrorDetails(f"The resource needs {member}."))
