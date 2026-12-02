from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_payout_queue_rail_payout_mode import MarketplacePayoutQueueRailPayoutMode

T = TypeVar("T", bound="MarketplacePayoutQueueRail")


@_attrs_define
class MarketplacePayoutQueueRail:
    """
    Attributes:
        code (str):
        name (str):
        payout_mode (MarketplacePayoutQueueRailPayoutMode): ⛔ `manual` means a human sends it. Measured on production
            2026-09-06, four of the cash rails are manual — paypal, crypto and bank (Payoneer withdrawn 2026-10-25) — and
            only account credit is automated until each passes its staff test payout.
    """

    code: str
    name: str
    payout_mode: MarketplacePayoutQueueRailPayoutMode
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        name = self.name

        payout_mode = self.payout_mode.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "name": name,
                "payout_mode": payout_mode,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        name = d.pop("name")

        payout_mode = MarketplacePayoutQueueRailPayoutMode(d.pop("payout_mode"))

        marketplace_payout_queue_rail = cls(
            code=code,
            name=name,
            payout_mode=payout_mode,
        )

        marketplace_payout_queue_rail.additional_properties = d
        return marketplace_payout_queue_rail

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
