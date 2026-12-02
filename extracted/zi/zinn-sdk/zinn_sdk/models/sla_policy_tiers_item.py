from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SlaPolicyTiersItem")


@_attrs_define
class SlaPolicyTiersItem:
    """
    Attributes:
        below_percent (str):  Example: 99.9.
        credit_percent (int):  Example: 10.
    """

    below_percent: str
    credit_percent: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        below_percent = self.below_percent

        credit_percent = self.credit_percent

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "below_percent": below_percent,
                "credit_percent": credit_percent,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        below_percent = d.pop("below_percent")

        credit_percent = d.pop("credit_percent")

        sla_policy_tiers_item = cls(
            below_percent=below_percent,
            credit_percent=credit_percent,
        )

        sla_policy_tiers_item.additional_properties = d
        return sla_policy_tiers_item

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
