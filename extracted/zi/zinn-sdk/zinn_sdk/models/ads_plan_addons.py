from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsPlanAddons")


@_attrs_define
class AdsPlanAddons:
    """
    Attributes:
        extra_account_blocks (int):
        extra_spend_blocks (int):
    """

    extra_account_blocks: int
    extra_spend_blocks: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        extra_account_blocks = self.extra_account_blocks

        extra_spend_blocks = self.extra_spend_blocks

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "extra_account_blocks": extra_account_blocks,
                "extra_spend_blocks": extra_spend_blocks,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        extra_account_blocks = d.pop("extra_account_blocks")

        extra_spend_blocks = d.pop("extra_spend_blocks")

        ads_plan_addons = cls(
            extra_account_blocks=extra_account_blocks,
            extra_spend_blocks=extra_spend_blocks,
        )

        ads_plan_addons.additional_properties = d
        return ads_plan_addons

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
