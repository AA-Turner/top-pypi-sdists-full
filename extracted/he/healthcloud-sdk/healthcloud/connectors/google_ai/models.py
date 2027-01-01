from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from ...models.base import ApiModel, JsonValue
from ..models import ConnectorResponse
from .vendor_models import GoogleAIA1CVisionResult as GoogleAIA1CVisionResultPayload
from .vendor_models import GoogleAIEmbedding as GoogleAIEmbeddingPayload
from .vendor_models import GoogleAIGenerateContentResponse as GoogleAIGenerateContentResponsePayload


@dataclass
class GoogleAIInvokeA1cVisionCaptureResponse(ConnectorResponse):
    data: GoogleAIA1CVisionResultPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = GoogleAIA1CVisionResultPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> GoogleAIInvokeA1cVisionCaptureResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class GoogleAIGenerateResponse(ConnectorResponse):
    data: GoogleAIGenerateContentResponsePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = GoogleAIGenerateContentResponsePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> GoogleAIGenerateResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class GoogleAIEmbedResponse(ConnectorResponse):
    data: GoogleAIEmbeddingPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = GoogleAIEmbeddingPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> GoogleAIEmbedResponse:  # type: ignore[override]
        return cls(data=data)
