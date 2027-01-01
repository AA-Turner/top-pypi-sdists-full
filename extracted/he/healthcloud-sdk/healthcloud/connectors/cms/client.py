from __future__ import annotations

from ...models.base import JsonValue
from ..base import ConnectorClient
from .generated_requests import (
    CmsGetCountyFipsRequest,
    CmsSearchHealthPlansRequest,
)
from .models import (
    CMSGetCountyFipsResponse,
    CMSSearchHealthPlansResponse,
)

#: Slug used in every gateway path for this connector.
_SLUG = "cms"


class CMSClient(ConnectorClient):
    """SDK client for the Cms connector."""

    def __init__(
        self,
        gateway_url: str,
        *,
        api_key: str,
        access_token: str | None = None,
        timeout: float = 30.0,
    ) -> None:
        super().__init__(gateway_url, access_token=access_token, timeout=timeout)
        self._require_credentials("cms", api_key=api_key)
        self._creds: dict[str, JsonValue] = {"api_key": api_key}

    def get_county_fips(self, request: CmsGetCountyFipsRequest) -> CMSGetCountyFipsResponse:
        zip_code = request.zip_code
        body = self._merge(self._creds, {"zip_code": zip_code})
        raw = self._post_raw(self._make_path(_SLUG, "get-county-fips"), body)
        return CMSGetCountyFipsResponse.from_dict(raw)

    def search_health_plans(self, request: CmsSearchHealthPlansRequest) -> CMSSearchHealthPlansResponse:
        state = request.state
        zip_code = request.zip_code
        county_fips = request.county_fips
        year = request.year
        market = request.market
        order = request.order
        offset = request.offset
        limit = request.limit
        body = self._merge(
            self._creds,
            {
                "state": state,
                "zip_code": zip_code,
                "county_fips": county_fips,
                "year": year,
                "market": market,
                "order": order,
                "offset": offset,
                "limit": limit,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "search-health-plans"), body)
        return CMSSearchHealthPlansResponse.from_dict(raw)
