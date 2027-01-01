from __future__ import annotations

from dataclasses import dataclass, field
from typing import ClassVar

from ...models.base import ApiModel, JsonValue
from ..models import ConnectorListResponse, ConnectorResponse
from .vendor_models import CMSCounty as CMSCountyPayload
from .vendor_models import CMSSearchPlace as CMSSearchPlacePayload


@dataclass
class CMSGetCountyFipsResponse(ConnectorResponse):
    data: CMSCountyPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = CMSCountyPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> CMSGetCountyFipsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class CMSSearchHealthPlansResponse(ConnectorListResponse):
    items: list[CMSSearchPlacePayload] = field(default_factory=list)
    item_type: ClassVar[type[ApiModel]] = CMSSearchPlacePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> CMSSearchHealthPlansResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])
