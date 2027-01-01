"""SDK client for the Google Places connector.

Routes
------
POST /connectors/google-places/nearby-search
POST /connectors/google-places/place-details
POST /connectors/google-places/text-search
"""

from __future__ import annotations

from typing import Literal

from ...models.base import JsonValue
from ..base import ConnectorClient
from .generated_requests import (
    GooglePlacesNearbySearchRequest,
    GooglePlacesPlaceDetailsRequest,
    GooglePlacesTextSearchRequest,
)
from .models import (
    GooglePlacesNearbySearchResponse,
    GooglePlacesPlaceDetailsResponse,
    GooglePlacesTextSearchResponse,
)

#: Slug used in every gateway path for this connector (kebab-case).
_SLUG = "google-places"


class GooglePlacesClient(ConnectorClient):
    """SDK client for the Google Places connector.

    Parameters
    ----------
    gateway_url:
        Resolved connectors base URL, e.g.
        ``https://dev-api-connectors.health.cloud``.  Do NOT hardcode a
        hostname here; use :func:`healthcloud.config.resolve_base_url` or
        the ``connectors_gateway_url`` override on ``HCSDK``.
    api_key:
        Google Places API key supplied explicitly by the application.
    mode:
        ``"sandbox"`` (default) or ``"live"``. Live mode must be selected
        explicitly when creating the connector client.
    """

    def __init__(
        self,
        gateway_url: str,
        *,
        api_key: str,
        mode: Literal["sandbox", "live"] = "sandbox",
        access_token: str | None = None,
        timeout: float = 30.0,
    ) -> None:
        super().__init__(gateway_url, access_token=access_token, timeout=timeout)
        self._require_credentials("google_places", api_key=api_key)
        self._validate_mode(mode)
        self._creds: dict[str, JsonValue] = {"api_key": api_key, "mode": mode}

    def nearby_search(self, request: GooglePlacesNearbySearchRequest) -> GooglePlacesNearbySearchResponse:
        location = request.location
        radius = request.radius
        place_type = request.place_type
        max_results = request.max_results
        """Search for places near a geographic location.

        Routes to ``POST /connectors/google-places/nearby-search``.

        Parameters
        ----------
        location:
            Comma-separated WGS-84 coordinates, e.g. ``"44.7866,20.4489"``.
        radius:
            Search radius in metres (max 50 000).
        place_type:
            Place type filter (e.g. ``"hospital"``, ``"pharmacy"``).
        max_results:
            Maximum number of places to return.
        """
        body = self._merge(
            self._creds,
            {
                "location": location,
                "radius": radius,
                "place_type": place_type,
                "max_results": max_results,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "nearby-search"), body)
        return GooglePlacesNearbySearchResponse.from_dict(raw)

    def place_details(self, request: GooglePlacesPlaceDetailsRequest) -> GooglePlacesPlaceDetailsResponse:
        place_id = request.place_id
        """Retrieve full details for a single place.

        Routes to ``POST /connectors/google-places/place-details``.

        Parameters
        ----------
        place_id:
            Google Place ID (e.g. ``"ChIJN1t_tDeuEmsRUsoyG83frY4"``).
        """
        body = self._merge(
            self._creds,
            {
                "place_id": place_id,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "place-details"), body)
        return GooglePlacesPlaceDetailsResponse.from_dict(raw)

    def text_search(self, request: GooglePlacesTextSearchRequest) -> GooglePlacesTextSearchResponse:
        query = request.query
        location = request.location
        radius = request.radius
        max_results = request.max_results
        """Search for places matching a free-text query.

        Routes to ``POST /connectors/google-places/text-search``.

        Parameters
        ----------
        query:
            Free-text search string (e.g. ``"hospitals in San Francisco"``).
        location:
            Optional comma-separated WGS-84 coordinates used to bias results.
        radius:
            Bias radius in metres.
        max_results:
            Maximum number of places to return.
        """
        body = self._merge(
            self._creds,
            {
                "query": query,
                "location": location,
                "radius": radius,
                "max_results": max_results,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "text-search"), body)
        return GooglePlacesTextSearchResponse.from_dict(raw)
