from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_payout_schedule_instant_type_0_reasons_item import (
    MarketplacePayoutScheduleInstantType0ReasonsItem,
)

T = TypeVar("T", bound="MarketplacePayoutScheduleInstantType0")


@_attrs_define
class MarketplacePayoutScheduleInstantType0:
    """The instant tier, evaluated live — `null` when the caller is not a seller. Eligible sellers (20+ completed orders,
    no refund, dispute or chargeback in 90 days) are paid when a sale completes instead of on Friday.

        Attributes:
            eligible (bool):
            completed_orders (int):
            required_orders (int):
            clean_days (int):
            reasons (list[MarketplacePayoutScheduleInstantType0ReasonsItem]):
    """

    eligible: bool
    completed_orders: int
    required_orders: int
    clean_days: int
    reasons: list[MarketplacePayoutScheduleInstantType0ReasonsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        eligible = self.eligible

        completed_orders = self.completed_orders

        required_orders = self.required_orders

        clean_days = self.clean_days

        reasons = []
        for reasons_item_data in self.reasons:
            reasons_item = reasons_item_data.value
            reasons.append(reasons_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "eligible": eligible,
                "completed_orders": completed_orders,
                "required_orders": required_orders,
                "clean_days": clean_days,
                "reasons": reasons,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        eligible = d.pop("eligible")

        completed_orders = d.pop("completed_orders")

        required_orders = d.pop("required_orders")

        clean_days = d.pop("clean_days")

        reasons = []
        _reasons = d.pop("reasons")
        for reasons_item_data in _reasons:
            reasons_item = MarketplacePayoutScheduleInstantType0ReasonsItem(reasons_item_data)

            reasons.append(reasons_item)

        marketplace_payout_schedule_instant_type_0 = cls(
            eligible=eligible,
            completed_orders=completed_orders,
            required_orders=required_orders,
            clean_days=clean_days,
            reasons=reasons,
        )

        marketplace_payout_schedule_instant_type_0.additional_properties = d
        return marketplace_payout_schedule_instant_type_0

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
