from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.get_lead_store_share_outbound_boxes_response_200_boxes_item_pool import (
    GetLeadStoreShareOutboundBoxesResponse200BoxesItemPool,
)
from ..models.get_lead_store_share_outbound_boxes_response_200_boxes_item_status import (
    GetLeadStoreShareOutboundBoxesResponse200BoxesItemStatus,
)

if TYPE_CHECKING:
    from ..models.get_lead_store_share_outbound_boxes_response_200_boxes_item_score_parts import (
        GetLeadStoreShareOutboundBoxesResponse200BoxesItemScoreParts,
    )
    from ..models.get_lead_store_share_outbound_boxes_response_200_boxes_item_signals import (
        GetLeadStoreShareOutboundBoxesResponse200BoxesItemSignals,
    )


T = TypeVar("T", bound="GetLeadStoreShareOutboundBoxesResponse200BoxesItem")


@_attrs_define
class GetLeadStoreShareOutboundBoxesResponse200BoxesItem:
    """
    Attributes:
        email (str):
        pool (GetLeadStoreShareOutboundBoxesResponse200BoxesItemPool):
        warmup_score (int):
        daily_limit (int):
        sent_today (int):
        status (GetLeadStoreShareOutboundBoxesResponse200BoxesItemStatus):
        score_parts (GetLeadStoreShareOutboundBoxesResponse200BoxesItemScoreParts):
        signals (GetLeadStoreShareOutboundBoxesResponse200BoxesItemSignals):
    """

    email: str
    pool: GetLeadStoreShareOutboundBoxesResponse200BoxesItemPool
    warmup_score: int
    daily_limit: int
    sent_today: int
    status: GetLeadStoreShareOutboundBoxesResponse200BoxesItemStatus
    score_parts: GetLeadStoreShareOutboundBoxesResponse200BoxesItemScoreParts
    signals: GetLeadStoreShareOutboundBoxesResponse200BoxesItemSignals
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        email = self.email

        pool = self.pool.value

        warmup_score = self.warmup_score

        daily_limit = self.daily_limit

        sent_today = self.sent_today

        status = self.status.value

        score_parts = self.score_parts.to_dict()

        signals = self.signals.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "email": email,
                "pool": pool,
                "warmup_score": warmup_score,
                "daily_limit": daily_limit,
                "sent_today": sent_today,
                "status": status,
                "score_parts": score_parts,
                "signals": signals,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.get_lead_store_share_outbound_boxes_response_200_boxes_item_score_parts import (
            GetLeadStoreShareOutboundBoxesResponse200BoxesItemScoreParts,  # noqa: PLC0415
        )
        from ..models.get_lead_store_share_outbound_boxes_response_200_boxes_item_signals import (
            GetLeadStoreShareOutboundBoxesResponse200BoxesItemSignals,  # noqa: PLC0415
        )

        d = dict(src_dict)
        email = d.pop("email")

        pool = GetLeadStoreShareOutboundBoxesResponse200BoxesItemPool(d.pop("pool"))

        warmup_score = d.pop("warmup_score")

        daily_limit = d.pop("daily_limit")

        sent_today = d.pop("sent_today")

        status = GetLeadStoreShareOutboundBoxesResponse200BoxesItemStatus(d.pop("status"))

        score_parts = GetLeadStoreShareOutboundBoxesResponse200BoxesItemScoreParts.from_dict(d.pop("score_parts"))

        signals = GetLeadStoreShareOutboundBoxesResponse200BoxesItemSignals.from_dict(d.pop("signals"))

        get_lead_store_share_outbound_boxes_response_200_boxes_item = cls(
            email=email,
            pool=pool,
            warmup_score=warmup_score,
            daily_limit=daily_limit,
            sent_today=sent_today,
            status=status,
            score_parts=score_parts,
            signals=signals,
        )

        get_lead_store_share_outbound_boxes_response_200_boxes_item.additional_properties = d
        return get_lead_store_share_outbound_boxes_response_200_boxes_item

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
