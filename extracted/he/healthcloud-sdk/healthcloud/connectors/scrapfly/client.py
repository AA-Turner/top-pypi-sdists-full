from __future__ import annotations

from ...models.base import JsonValue
from ..base import ConnectorClient
from .generated_requests import (
    ScrapflyGetDocumentLinksRequest,
    ScrapflyScrapeRequest,
)
from .models import (
    ScrapflyGetDocumentLinksResponse,
    ScrapflyScrapeResponse,
)

#: Slug used in every gateway path for this connector.
_SLUG = "scrapfly"


class ScrapflyClient(ConnectorClient):
    """SDK client for the Scrapfly connector."""

    def __init__(
        self,
        gateway_url: str,
        *,
        api_key: str,
        access_token: str | None = None,
        timeout: float = 30.0,
    ) -> None:
        super().__init__(gateway_url, access_token=access_token, timeout=timeout)
        self._require_credentials("scrapfly", api_key=api_key)
        self._creds: dict[str, JsonValue] = {"api_key": api_key}

    def scrape(self, request: ScrapflyScrapeRequest) -> ScrapflyScrapeResponse:
        request = request.request
        body = self._merge_request(self._creds, request)
        raw = self._post_raw(self._make_path(_SLUG, "scrape"), body)
        return ScrapflyScrapeResponse.from_dict(raw)

    def get_document_links(self, request: ScrapflyGetDocumentLinksRequest) -> ScrapflyGetDocumentLinksResponse:
        source_url = request.source_url
        body = self._merge(self._creds, {"source_url": source_url})
        raw = self._post_raw(self._make_path(_SLUG, "get-document-links"), body)
        return ScrapflyGetDocumentLinksResponse.from_dict(raw)
