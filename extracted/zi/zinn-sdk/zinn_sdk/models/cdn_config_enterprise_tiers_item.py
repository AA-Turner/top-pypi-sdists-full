from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="CdnConfigEnterpriseTiersItem")


@_attrs_define
class CdnConfigEnterpriseTiersItem:
    """
    Attributes:
        code (str):
        label (str):
        price_minor (int): Monthly price in integer minor units.
        currency (str): ISO-4217 code of price_minor.
        allowance_gb (int):
        overage_price_minor_per_block (int):
        overage_block_gb (int):
    """

    code: str
    label: str
    price_minor: int
    currency: str
    allowance_gb: int
    overage_price_minor_per_block: int
    overage_block_gb: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        label = self.label

        price_minor = self.price_minor

        currency = self.currency

        allowance_gb = self.allowance_gb

        overage_price_minor_per_block = self.overage_price_minor_per_block

        overage_block_gb = self.overage_block_gb

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "label": label,
                "price_minor": price_minor,
                "currency": currency,
                "allowance_gb": allowance_gb,
                "overage_price_minor_per_block": overage_price_minor_per_block,
                "overage_block_gb": overage_block_gb,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        label = d.pop("label")

        price_minor = d.pop("price_minor")

        currency = d.pop("currency")

        allowance_gb = d.pop("allowance_gb")

        overage_price_minor_per_block = d.pop("overage_price_minor_per_block")

        overage_block_gb = d.pop("overage_block_gb")

        cdn_config_enterprise_tiers_item = cls(
            code=code,
            label=label,
            price_minor=price_minor,
            currency=currency,
            allowance_gb=allowance_gb,
            overage_price_minor_per_block=overage_price_minor_per_block,
            overage_block_gb=overage_block_gb,
        )

        cdn_config_enterprise_tiers_item.additional_properties = d
        return cdn_config_enterprise_tiers_item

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
