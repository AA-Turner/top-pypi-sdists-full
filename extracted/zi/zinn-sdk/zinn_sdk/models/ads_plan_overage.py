from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsPlanOverage")


@_attrs_define
class AdsPlanOverage:
    """
    Attributes:
        automatic (bool):
        blocks (int):
        usd_minor (int): US cents a month billed for the overage
    """

    automatic: bool
    blocks: int
    usd_minor: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        automatic = self.automatic

        blocks = self.blocks

        usd_minor = self.usd_minor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "automatic": automatic,
                "blocks": blocks,
                "usd_minor": usd_minor,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        automatic = d.pop("automatic")

        blocks = d.pop("blocks")

        usd_minor = d.pop("usd_minor")

        ads_plan_overage = cls(
            automatic=automatic,
            blocks=blocks,
            usd_minor=usd_minor,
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
