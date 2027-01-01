"""Stored documents: uploads, metadata and download links."""

from __future__ import annotations

from typing import Any

from ovok_sdk.http.client import HttpClient
from ovok_sdk.http.request import RequestOptions
from ovok_sdk.http.url import QueryParams, path_segment, to_query_string

Resource = dict[str, Any]


class DocumentsResource:
    """List, upload, replace and delete stored documents, and build download URLs.

    Created by `Ovok`; access it as `ovok.documents`.
    """

    def __init__(self, http: HttpClient, base_url: str) -> None:
        self._http = http
        self._base_url = base_url

    def list(self, params: QueryParams | None = None, *, options: RequestOptions | None = None) -> Resource:
        """List documents.

        Args:
            params: Optional query parameters passed to the API.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The API's list response.
        """
        return self._http.get(f"document{to_query_string(params or {})}", options=options)

    def create_upload(self, body: Resource, *, options: RequestOptions | None = None) -> Resource:
        """Create a document and start its upload.

        Args:
            body: The document metadata as the API takes it; a boolean `isPublic` is sent as
                `"true"` or `"false"`.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The created document, including where to upload the file.
        """
        is_public = body.get("isPublic")
        visibility = {} if is_public is None else {"isPublic": str(is_public).lower()}
        return self._http.post("document", {**body, **visibility}, options=options)

    def replace_upload(self, document_id: str, body: Resource, *, options: RequestOptions | None = None) -> Resource:
        """Start an upload that replaces a document's file.

        Args:
            document_id: The document ID.
            body: The new file's metadata.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The document, including where to upload the new file.
        """
        return self._http.post(f"document/{path_segment(document_id)}", body, options=options)

    def update_metadata(self, document_id: str, body: Resource, *, options: RequestOptions | None = None) -> Resource:
        """Update a document's metadata without touching its file.

        Args:
            document_id: The document ID.
            body: The metadata fields to change.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The updated document.
        """
        return self._http.patch(f"document/{path_segment(document_id)}", body, options=options)

    def delete(self, document_id: str, *, options: RequestOptions | None = None) -> Resource:
        """Delete a document.

        Args:
            document_id: The document ID.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The API's delete response.
        """
        return self._http.delete(f"document/{path_segment(document_id)}", options=options)

    def download_url(self, document_id: str, params: QueryParams | None = None) -> str:
        """Build the download URL of a document; no request is sent.

        Args:
            document_id: The document ID.
            params: Optional query parameters to append.

        Returns:
            The absolute download URL.
        """
        return self._download_url(f"document/{path_segment(document_id)}", params)

    def public_download_url(
        self, public_token: str, params: QueryParams | None = None
    ) -> str:
        """Build the public download URL for a shared document; no request is sent.

        Args:
            public_token: The document's public share token.
            params: Optional query parameters to append.

        Returns:
            The absolute download URL, usable without authentication.
        """
        path = f"document/public/{path_segment(public_token)}"
        return self._download_url(path, params)

    def _download_url(self, path: str, params: QueryParams | None) -> str:
        return f"{self._base_url}{path}{to_query_string(params or {})}"
