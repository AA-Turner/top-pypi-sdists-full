from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsPlanOverage")


@_attrs_define
class AdsPlanOverage:
    """
    Attributes:
        automatic (bool):
        blocks (int):
        usd_minor (int): The overage in US cents a month
        block_minor (int | Unset): One extra $25k of spend a month, in minor units of `currency`.
        price_minor (int | Unset): What the next renewal adds, in minor units of `currency`.
        currency (str | Unset): The currency the subscription renews in
    """

    automatic: bool
    blocks: int
    usd_minor: int
    block_minor: int | Unset = UNSET
    price_minor: int | Unset = UNSET
    currency: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        automatic = self.automatic

        blocks = self.blocks

        usd_minor = self.usd_minor

        block_minor = self.block_minor

        price_minor = self.price_minor

        currency = self.currency

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "automatic": automatic,
                "blocks": blocks,
                "usd_minor": usd_minor,
            }
        )
        if block_minor is not UNSET:
            field_dict["block_minor"] = block_minor
        if price_minor is not UNSET:
            field_dict["price_minor"] = price_minor
        if currency is not UNSET:
            field_dict["currency"] = currency

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        automatic = d.pop("automatic")

        blocks = d.pop("blocks")

        usd_minor = d.pop("usd_minor")

        block_minor = d.pop("block_minor", UNSET)

        price_minor = d.pop("price_minor", UNSET)

        currency = d.pop("currency", UNSET)

        ads_plan_overage = cls(
            automatic=automatic,
            blocks=blocks,
            usd_minor=usd_minor,
            block_minor=block_minor,
            price_minor=price_minor,
            currency=currency,
        )

        ads_plan_overage.additional_properties = d
        return ads_plan_overage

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
