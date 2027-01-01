"""Typed request and response models for the Google Places connector."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import ClassVar

from ...models.base import ApiModel, JsonValue
from ..models import ConnectorListResponse, ConnectorResponse
from .vendor_models import GooglePlace as GooglePlacePayload

# ---------------------------------------------------------------------------
# Request models
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Response models
# ---------------------------------------------------------------------------


@dataclass
class GooglePlacesNearbySearchResponse(ConnectorListResponse):
    """Response envelope for POST /connectors/google-places/nearby-search."""

    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> GooglePlacesNearbySearchResponse:
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("results", "items", "data"):
                if key in data and isinstance(data[key], list):
                    return cls(items=data[key])
        return cls(items=[data] if data is not None else [])


@dataclass
class GooglePlacesPlaceDetailsResponse(ConnectorResponse):
    """Response envelope for POST /connectors/google-places/place-details."""

    payload_type: ClassVar[type[ApiModel]] = GooglePlacePayload
    data: GooglePlacePayload | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> GooglePlacesPlaceDetailsResponse:
        return cls(data=data)


@dataclass
class GooglePlacesTextSearchResponse(ConnectorListResponse):
    """Response envelope for POST /connectors/google-places/text-search."""

    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> GooglePlacesTextSearchResponse:
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("results", "items", "data"):
                if key in data and isinstance(data[key], list):
                    return cls(items=data[key])
        return cls(items=[data] if data is not None else [])
