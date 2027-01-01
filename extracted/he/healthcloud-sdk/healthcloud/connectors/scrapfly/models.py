from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from ...models.base import ApiModel, JsonValue
from ..models import ConnectorResponse
from .vendor_models import ScrapflyScrapeResponse as ScrapflyScrapeResponsePayload


@dataclass
class ScrapflyScrapeResponse(ConnectorResponse):
    data: ScrapflyScrapeResponsePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ScrapflyScrapeResponsePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ScrapflyScrapeResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ScrapflyGetDocumentLinksResponse(ConnectorResponse):
    data: ScrapflyScrapeResponsePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ScrapflyScrapeResponsePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ScrapflyGetDocumentLinksResponse:  # type: ignore[override]
        return cls(data=data)
