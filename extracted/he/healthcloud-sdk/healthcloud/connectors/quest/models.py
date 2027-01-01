from __future__ import annotations

from dataclasses import dataclass, field
from typing import ClassVar

from ...models.base import ApiModel, JsonValue
from ..models import ConnectorListResponse, ConnectorResponse
from .vendor_models import CompendiumSyncResult as CompendiumSyncResultPayload
from .vendor_models import QuestCompendiumAckResponse as QuestCompendiumAckResponsePayload
from .vendor_models import QuestCompendiumResponse as QuestCompendiumResponsePayload
from .vendor_models import QuestOrderDocumentsResponse as QuestOrderDocumentsResponsePayload
from .vendor_models import QuestOrderResponse as QuestOrderResponsePayload


@dataclass
class QuestGetAccessTokenResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> QuestGetAccessTokenResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class QuestClearTokenCacheResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> QuestClearTokenCacheResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class QuestSubmitOrderResponse(ConnectorResponse):
    data: QuestOrderResponsePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = QuestOrderResponsePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> QuestSubmitOrderResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class QuestGetOrderDocumentsResponse(ConnectorResponse):
    data: QuestOrderDocumentsResponsePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = QuestOrderDocumentsResponsePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> QuestGetOrderDocumentsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class QuestEvaluateAbnResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> QuestEvaluateAbnResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class QuestGetRequisitionResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> QuestGetRequisitionResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class QuestEvaluateAoeResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> QuestEvaluateAoeResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class QuestSubmitFullOrderResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> QuestSubmitFullOrderResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class QuestGetHl7ResultsResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> QuestGetHl7ResultsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class QuestGetPrintableResultsResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> QuestGetPrintableResultsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class QuestGetObservationResultsResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> QuestGetObservationResultsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class QuestAcknowledgeHl7ResultsResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> QuestAcknowledgeHl7ResultsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class QuestAcknowledgePrintableResultsResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> QuestAcknowledgePrintableResultsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class QuestAcknowledgeObservationResultsResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> QuestAcknowledgeObservationResultsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class QuestBuildResultsAckResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> QuestBuildResultsAckResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class QuestProcessPushedResultResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> QuestProcessPushedResultResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class QuestRequestCompendiumsResponse(ConnectorResponse):
    data: QuestCompendiumResponsePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = QuestCompendiumResponsePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> QuestRequestCompendiumsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class QuestRequestCompendiumsOnDemandResponse(ConnectorResponse):
    data: QuestCompendiumResponsePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = QuestCompendiumResponsePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> QuestRequestCompendiumsOnDemandResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class QuestRetrieveCompendiumResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> QuestRetrieveCompendiumResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class QuestRetrieveAndExtractCompendiumResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> QuestRetrieveAndExtractCompendiumResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class QuestAcknowledgeCompendiumResponse(ConnectorResponse):
    data: QuestCompendiumAckResponsePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = QuestCompendiumAckResponsePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> QuestAcknowledgeCompendiumResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class QuestSyncCompendiumsResponse(ConnectorResponse):
    data: CompendiumSyncResultPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = CompendiumSyncResultPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> QuestSyncCompendiumsResponse:  # type: ignore[override]
        return cls(data=data)


# ── REST-style order / results / catalog operations (merged from the former
#    quest_diagnostics connector; same gateway slug + credentials) ──────────


@dataclass
class QuestCreateOrderResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> QuestCreateOrderResponse:  # type: ignore[override]
        return cls(data=data if isinstance(data, dict) else {})


@dataclass
class QuestGetResultsResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> QuestGetResultsResponse:  # type: ignore[override]
        return cls(data=data if isinstance(data, dict) else {})


@dataclass
class QuestListTestCatalogResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> QuestListTestCatalogResponse:  # type: ignore[override]
        return cls(items=data if isinstance(data, list) else [])
