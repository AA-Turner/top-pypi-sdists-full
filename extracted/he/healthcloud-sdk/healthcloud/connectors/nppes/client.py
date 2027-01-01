from __future__ import annotations

from ...models.base import JsonValue
from ..base import ConnectorClient
from .generated_requests import (
    NppesGetProviderRequest,
    NppesSearchProvidersRequest,
    NppesVerifyProviderRequest,
)
from .models import (
    NPPESGetProviderResponse,
    NPPESSearchProvidersResponse,
    NPPESVerifyProviderResponse,
)

#: Slug used in every gateway path for this connector.
_SLUG = "nppes"


class NPPESClient(ConnectorClient):
    """SDK client for the Nppes connector."""

    def __init__(
        self,
        gateway_url: str,
        *,
        access_token: str | None = None,
        timeout: float = 30.0,
    ) -> None:
        super().__init__(gateway_url, access_token=access_token, timeout=timeout)
        self._creds: dict[str, JsonValue] = {}

    def verify_provider(self, request: NppesVerifyProviderRequest) -> NPPESVerifyProviderResponse:
        npi = request.npi
        provider_type = request.provider_type
        body = self._merge(self._creds, {"npi": npi, "provider_type": provider_type})
        raw = self._post_raw(self._make_path(_SLUG, "verify-provider"), body)
        return NPPESVerifyProviderResponse.from_dict(raw)

    def get_provider(self, request: NppesGetProviderRequest) -> NPPESGetProviderResponse:
        npi = request.npi
        body = self._merge(self._creds, {"npi": npi})
        raw = self._post_raw(self._make_path(_SLUG, "get-provider"), body)
        return NPPESGetProviderResponse.from_dict(raw)

    def search_providers(self, request: NppesSearchProvidersRequest) -> NPPESSearchProvidersResponse:
        first_name = request.first_name
        last_name = request.last_name
        organization_name = request.organization_name
        taxonomy_description = request.taxonomy_description
        city = request.city
        state = request.state
        postal_code = request.postal_code
        enumeration_type = request.enumeration_type
        limit = request.limit
        body = self._merge(
            self._creds,
            {
                "first_name": first_name,
                "last_name": last_name,
                "organization_name": organization_name,
                "taxonomy_description": taxonomy_description,
                "city": city,
                "state": state,
                "postal_code": postal_code,
                "enumeration_type": enumeration_type,
                "limit": limit,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "search-providers"), body)
        return NPPESSearchProvidersResponse.from_dict(raw)
