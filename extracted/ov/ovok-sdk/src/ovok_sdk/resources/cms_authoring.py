"""CMS authoring: the tenant's collections, read and written by a CMS editor."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from ovok_sdk.http.client import HttpClient
from ovok_sdk.http.request import RequestOptions
from ovok_sdk.http.url import QueryValue, path_segment, to_query_string
from ovok_sdk.paging import Page, payload_pages

CONTENT_PATH = "v1/content"

CmsWhere = Mapping[str, Mapping[str, str | int | float | bool]]


class CmsAuthoringResource:
    """Draft and published documents of the signed-in editor's tenant; access it as `ovok.cms.authoring`.

    Args:
        http: The client's HTTP client.
    """

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def list(
        self,
        collection: str,
        params: Mapping[str, Any] | None = None,
        *,
        options: RequestOptions | None = None,
    ) -> Page[Any]:
        """List a collection's documents.

        Args:
            collection: The collection slug.
            params: Optional `where` (`{field: {operator: value}}`), `page` (1-based first page),
                `limit`, `sort`, `depth` and `locale`.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            A page of documents that loads later pages on demand.

        Examples:
            >>> ovok.cms.authoring.list("faqs", {"where": {"status": {"equals": "draft"}}})
        """
        query = dict(params or {})
        where = _where_query(query.pop("where", None) or {})
        path = _collection_path(collection)
        return payload_pages(
            lambda page: self._http.get(f"{path}{to_query_string({**where, **query, 'page': page})}", options=options),
            query.get("page"),
        )

    def retrieve(self, collection: str, document_id: int | str, *, options: RequestOptions | None = None) -> Any:
        """Read one document by its ID.

        Args:
            collection: The collection slug.
            document_id: The document ID.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The document.
        """
        return self._http.get(_document_path(collection, document_id), options=options)

    def create(self, collection: str, document: Mapping[str, Any], *, options: RequestOptions | None = None) -> Any:
        """Create a document.

        Args:
            collection: The collection slug.
            document: The document's fields.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The created document.
        """
        return self._http.post(_collection_path(collection), document, options=options)["doc"]

    def update(
        self,
        collection: str,
        document_id: int | str,
        fields: Mapping[str, Any],
        *,
        options: RequestOptions | None = None,
    ) -> Any:
        """Change some fields of a document.

        Args:
            collection: The collection slug.
            document_id: The document ID.
            fields: The fields to change.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The document after the change.
        """
        return self._http.patch(_document_path(collection, document_id), fields, options=options)["doc"]

    def delete(self, collection: str, document_id: int | str, *, options: RequestOptions | None = None) -> None:
        """Delete a document.

        Args:
            collection: The collection slug.
            document_id: The document ID.
            options: Per-request options; `timeout` overrides the client's.
        """
        self._http.delete(_document_path(collection, document_id), options=options)


def _collection_path(collection: str) -> str:
    return f"{CONTENT_PATH}/{path_segment(collection)}"


def _document_path(collection: str, document_id: int | str) -> str:
    return f"{_collection_path(collection)}/{path_segment(str(document_id))}"


def _where_query(where: CmsWhere) -> dict[str, QueryValue]:
    return {
        f"where[{field}][{operator}]": value
        for field, conditions in where.items()
        for operator, value in conditions.items()
    }
