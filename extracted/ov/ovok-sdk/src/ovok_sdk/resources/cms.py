"""Published CMS content for the configured tenant: documents, legal pages and translations."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from ovok_sdk.errors import OvokError, OvokErrorDetails, OvokValidationError
from ovok_sdk.http.client import HttpClient
from ovok_sdk.http.request import HttpRequest, RequestOptions
from ovok_sdk.http.url import path_segment, to_query_string
from ovok_sdk.paging import Page, payload_pages
from ovok_sdk.resources.cms_authoring import CmsAuthoringResource

CMS_PATH = "v1/public/cms"
COLLECTIONS_PATH = f"{CMS_PATH}/collections"
API_KEY_HEADER = "x-api-key"
FIRST_PAGE = 1
PAGE_LIMIT = 50
MAX_TRANSLATION_PAGES = 500
TRANSLATION_PAGE_LIMIT_CODE = "cms_translations_page_limit"
UNSAFE_TRANSLATION_KEYS = frozenset({"__proto__", "constructor", "prototype"})


class CmsDelivery:
    """Reads public CMS content, adding the configured tenant and API key to every request.

    Args:
        http: The client's HTTP client.
        tenant_code: The tenant whose published content is read.
        api_key: The tenant's CMS public API key, sent as `x-api-key`; None sends none.
    """

    def __init__(self, http: HttpClient, tenant_code: str, api_key: str | None = None) -> None:
        self._http = http
        self._tenant_code = tenant_code
        self._headers = {} if api_key is None else {API_KEY_HEADER: api_key}

    def list_page(self, collection: str, params: Mapping[str, Any], *, options: RequestOptions | None = None) -> Any:
        """Read one page of a collection.

        Args:
            collection: The collection slug, such as `"release-notes"`.
            params: Optional `locale`, `page`, `limit` and `sort`.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The Payload CMS page: `{docs, totalDocs, nextPage, ...}`.
        """
        query = self._query_for(params)
        return self._get(f"{_items_path(collection)}{query}", options=options)

    def retrieve(
        self,
        collection: str,
        slug: str,
        params: Mapping[str, Any],
        *,
        options: RequestOptions | None = None,
    ) -> Any:
        """Read one document of a collection by its slug.

        Args:
            collection: The collection slug.
            slug: The document slug.
            params: Optional `locale`.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The document.

        Raises:
            OvokValidationError: `slug` is empty.
        """
        if slug == "":
            raise OvokValidationError(OvokErrorDetails("A CMS document read needs a slug."))
        query = self._query_for(params)
        return self._get(f"{_items_path(collection)}/{path_segment(slug)}{query}", options=options)

    def content_items(self, content_type_slug: str, *, options: RequestOptions | None = None) -> Any:
        """Read the published items of a content type.

        Args:
            content_type_slug: The content type's slug.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The Payload CMS page of items.

        Raises:
            OvokValidationError: `content_type_slug` is empty.
        """
        if content_type_slug == "":
            raise OvokValidationError(OvokErrorDetails("A content type read needs the type's slug."))
        query = to_query_string({"tenant": self._tenant_code})
        return self._get(f"{CMS_PATH}/{path_segment(content_type_slug)}/items{query}", options=options)

    def _get(self, path: str, *, options: RequestOptions | None = None) -> Any:
        return self._http.send(HttpRequest("GET", path, headers=self._headers), options=options)

    def _query_for(self, params: Mapping[str, Any]) -> str:
        locale = params.get("locale")
        sort = params.get("sort")
        query = {
            "locale": _cms_locale(locale) if locale else None,
            "tenant": self._tenant_code,
            "page": params.get("page"),
            "limit": params.get("limit"),
            "sort": sort or None,
        }
        return to_query_string(query)


class CmsDocumentsResource:
    """Documents of any published CMS collection; access it as `ovok.cms.documents`.

    Args:
        delivery: The tenant-scoped CMS reader.
    """

    def __init__(self, delivery: CmsDelivery) -> None:
        self._delivery = delivery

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
            params: Optional `locale`, `page` (1-based first page), `limit` and `sort`.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            A page of documents that loads later pages on demand.
        """
        query = params or {}
        return payload_pages(
            lambda page: self._delivery.list_page(collection, {**query, "page": page}, options=options),
            query.get("page"),
        )

    def retrieve(
        self,
        collection: str,
        slug: str,
        params: Mapping[str, Any] | None = None,
        *,
        options: RequestOptions | None = None,
    ) -> Any:
        """Read one document by its slug.

        Args:
            collection: The collection slug.
            slug: The document slug.
            params: Optional `locale`.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The document.

        Raises:
            OvokValidationError: `slug` is empty.
        """
        return self._delivery.retrieve(collection, slug, params or {}, options=options)


class ReleaseNotesResource:
    """Published release notes; access it as `ovok.cms.release_notes`.

    Args:
        documents: The CMS documents resource.
    """

    COLLECTION = "release-notes"
    NEWEST_FIRST = "-publishedAt"

    def __init__(self, documents: CmsDocumentsResource) -> None:
        self._documents = documents

    def list(self, params: Mapping[str, Any] | None = None, *, options: RequestOptions | None = None) -> Page[Any]:
        """List release notes, newest first unless `params` sets `sort`.

        Args:
            params: Optional `locale`, `page`, `limit` and `sort`.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            A page of release notes.
        """
        query = dict(params or {})
        if query.get("sort") is None:
            query["sort"] = self.NEWEST_FIRST
        return self._documents.list(self.COLLECTION, query, options=options)


class CmsResource:
    """Published CMS content for the configured tenant, and authoring for CMS editors.

    Created by `Ovok`; access it as `ovok.cms`.

    Args:
        http: The client's HTTP client.
        tenant_code: The tenant whose published content is read.
        api_key: The tenant's CMS public API key; see `Ovok`'s `cms_api_key`.
    """

    def __init__(self, http: HttpClient, tenant_code: str, api_key: str | None = None) -> None:
        self._delivery = CmsDelivery(http, tenant_code, api_key)
        self.documents = CmsDocumentsResource(self._delivery)
        self.release_notes = ReleaseNotesResource(self.documents)
        self.authoring = CmsAuthoringResource(http)

    def legal_page(
        self,
        slug: str,
        params: Mapping[str, Any] | None = None,
        *,
        options: RequestOptions | None = None,
    ) -> Any:
        """Read a legal page, such as the terms or privacy policy, by its slug.

        Args:
            slug: The legal page slug.
            params: Optional `locale`.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The legal page document.

        Raises:
            OvokValidationError: `slug` is empty.
        """
        return self.documents.retrieve("legal-pages", slug, params, options=options)

    def content_items(self, content_type_slug: str, *, options: RequestOptions | None = None) -> Any:
        """Read the published items of a content type, such as FAQs a tenant defined in the CMS.

        Args:
            content_type_slug: The content type's slug.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The Payload CMS page of items: `{docs, totalDocs, nextPage, ...}`.

        Raises:
            OvokValidationError: `content_type_slug` is empty.
        """
        return self._delivery.content_items(content_type_slug, options=options)

    def translations(self, locale: str | None = None, *, options: RequestOptions | None = None) -> dict[str, Any]:
        """Read every translation string as a nested dictionary.

        Keys are the document slug followed by the dotted key's parts. The first value
        wins on duplicates.

        Args:
            locale: A language tag such as `"de-CH"`; unsupported languages fall back to `"en"`.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The translation tree, such as `{"common": {"buttons": {"save": "Save"}}}`.

        Raises:
            OvokError: The CMS still had pages after 500 pages of 50 documents; code
                `cms_translations_page_limit`.

        Examples:
            >>> strings = ovok.cms.translations("de")
            >>> strings["common"]["buttons"]["save"]
        """
        return _translation_tree(self._translation_documents(locale, options=options))

    def _translation_documents(self, locale: str | None, *, options: RequestOptions | None = None) -> list[Any]:
        documents: list[Any] = []
        for page in range(FIRST_PAGE, MAX_TRANSLATION_PAGES + 1):
            params = {"locale": locale, "page": page, "limit": PAGE_LIMIT}
            result = self._delivery.list_page("translations", params, options=options)
            documents.extend(result.get("docs", []))
            if not result.get("hasNextPage"):
                return documents
        message = f"The CMS still had translation pages after {MAX_TRANSLATION_PAGES}; none were returned."
        raise OvokError(OvokErrorDetails(message, code=TRANSLATION_PAGE_LIMIT_CODE))


def _items_path(collection: str) -> str:
    return f"{COLLECTIONS_PATH}/{path_segment(collection)}/items"


def _cms_locale(language: str) -> str:
    primary = language.replace("_", "-").split("-", 1)[0].lower()
    return primary if primary in {"en", "de", "fr", "es"} else "en"


def _translation_tree(documents: list[Any]) -> dict[str, Any]:
    translations: dict[str, Any] = {}
    for document in documents:
        if not isinstance(document, Mapping):
            continue
        slug = document.get("slug")
        if not isinstance(slug, str) or slug == "":
            continue
        rows = document.get("strings")
        if not isinstance(rows, list):
            continue
        for row in rows:
            _add_translation_row(translations, slug, row)
    return translations


def _add_translation_row(translations: dict[str, Any], slug: str, row: Any) -> None:
    if not isinstance(row, Mapping):
        return
    key = row.get("key")
    value = row.get("value")
    if not isinstance(key, str) or not key or not isinstance(value, str) or not value:
        return

    keys = [slug, *key.split(".")]
    if any(member in UNSAFE_TRANSLATION_KEYS for member in keys):
        return
    group = _translation_group(translations, keys[:-1])
    leaf = keys[-1]
    if group is not None and leaf not in group:
        group[leaf] = value


def _translation_group(tree: dict[str, Any], keys: list[str]) -> dict[str, Any] | None:
    group = tree
    for key in keys:
        next_value = group.setdefault(key, {})
        if not isinstance(next_value, dict):
            return None
        group = next_value
    return group
