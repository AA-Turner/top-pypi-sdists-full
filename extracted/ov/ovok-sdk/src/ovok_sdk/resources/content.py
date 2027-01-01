"""Project-managed CMS content by content type and language."""

from __future__ import annotations

from typing import Any

from ovok_sdk.http.client import HttpClient
from ovok_sdk.http.request import RequestOptions
from ovok_sdk.http.url import QueryParams, path_segment, to_query_string

Resource = dict[str, Any]


class ContentResource:
    """Create, read, update and copy the project's CMS content entries.

    Every entry is addressed by its content type, language and key.
    Created by `Ovok`; access it as `ovok.content`.
    """

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def search(
        self,
        content_type: str,
        language: str,
        params: QueryParams | None = None,
        *,
        options: RequestOptions | None = None,
    ) -> Resource:
        """Search the entries of a content type in one language.

        Args:
            content_type: The content type, such as `"faq"`.
            language: The language code, such as `"en"`.
            params: Optional query parameters passed to the API.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The search result.
        """
        return self._http.get(
            f"{_language_path(content_type, language)}{to_query_string(params or {})}", options=options
        )

    def retrieve(
        self,
        content_type: str,
        language: str,
        key: str,
        *,
        options: RequestOptions | None = None,
    ) -> Resource:
        """Read one entry.

        Args:
            content_type: The content type.
            language: The language code.
            key: The entry key.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The entry.
        """
        return self._http.get(_key_path(content_type, language, key), options=options)

    def create(
        self,
        content_type: str,
        language: str,
        body: Resource,
        *,
        options: RequestOptions | None = None,
    ) -> Resource:
        """Create an entry.

        Args:
            content_type: The content type.
            language: The language code.
            body: The entry as the API takes it.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The created entry.
        """
        return self._http.post(_language_path(content_type, language), body, options=options)

    def update(
        self,
        content_type: str,
        language: str,
        key: str,
        body: Resource,
        *,
        options: RequestOptions | None = None,
    ) -> Resource:
        """Replace an entry.

        Args:
            content_type: The content type.
            language: The language code.
            key: The entry key.
            body: The new entry.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The updated entry.
        """
        return self._http.put(_key_path(content_type, language, key), body, options=options)

    def delete(self, content_type: str, language: str, key: str, *, options: RequestOptions | None = None) -> None:
        """Delete an entry.

        Args:
            content_type: The content type.
            language: The language code.
            key: The entry key.
            options: Per-request options; `timeout` overrides the client's.
        """
        self._http.delete(_key_path(content_type, language, key), options=options)

    def map(
        self,
        content_type: str,
        language: str,
        params: QueryParams | None = None,
        *,
        options: RequestOptions | None = None,
    ) -> Resource:
        """Read a content type's entries in one language as a key-to-entry map.

        Args:
            content_type: The content type.
            language: The language code.
            params: Optional query parameters passed to the API.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The map of entries by key.
        """
        path = f"cms/{path_segment(content_type)}/map/{path_segment(language)}"
        return self._http.get(f"{path}{to_query_string(params or {})}", options=options)

    def copy_from_parent(
        self,
        content_type: str,
        language: str,
        key: str,
        *,
        options: RequestOptions | None = None,
    ) -> Resource:
        """Copy one entry from the parent project into this project.

        Args:
            content_type: The content type.
            language: The language code.
            key: The entry key.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The copied entry.
        """
        return self._http.post(
            f"{_key_path(content_type, language, key)}/copy-from-parent-project", options=options
        )

    def copy_all_from_parent(
        self,
        content_type: str,
        language: str,
        *,
        options: RequestOptions | None = None,
    ) -> Resource:
        """Copy every entry of a content type and language from the parent project.

        Args:
            content_type: The content type.
            language: The language code.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The API's copy result.
        """
        return self._http.post(
            f"{_language_path(content_type, language)}/copy-from-parent-project", options=options
        )


def _language_path(content_type: str, language: str) -> str:
    return f"cms/{path_segment(content_type)}/{path_segment(language)}"


def _key_path(content_type: str, language: str, key: str) -> str:
    return f"{_language_path(content_type, language)}/{path_segment(key)}"
