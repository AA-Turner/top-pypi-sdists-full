from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsQsLimit")


@_attrs_define
class AdsQsLimit:
    """
    Attributes:
        value (int): The value in force: the customer's own, else recommended.
        recommended (int):
        custom (bool): true = the customer set their own value.
        min_ (int):
        max_ (int):
    """

    value: int
    recommended: int
    custom: bool
    min_: int
    max_: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        value = self.value

        recommended = self.recommended

        custom = self.custom

        min_ = self.min_

        max_ = self.max_

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "value": value,
                "recommended": recommended,
                "custom": custom,
                "min": min_,
                "max": max_,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        value = d.pop("value")

        recommended = d.pop("recommended")

        custom = d.pop("custom")

        min_ = d.pop("min")

        max_ = d.pop("max")

        ads_qs_limit = cls(
            value=value,
            recommended=recommended,
            custom=custom,
            min_=min_,
            max_=max_,
        )

        ads_qs_limit.additional_properties = d
        return ads_qs_limit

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
