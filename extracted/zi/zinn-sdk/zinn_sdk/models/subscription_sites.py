from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SubscriptionSites")


@_attrs_define
class SubscriptionSites:
    """How many sites draw on this plan (every site holding a slot: not failed and not being removed) and the first few of
    their addresses, ordered by site name (P2-113), so several plans with the same name can be told apart on the plan
    picker. The list carries at most three; `count` is the full number.

        Attributes:
            count (int):
            sample (list[str]):
    """

    count: int
    sample: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        count = self.count

        sample = self.sample

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "count": count,
                "sample": sample,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        count = d.pop("count")

        sample = cast(list[str], d.pop("sample"))

        subscription_sites = cls(
            count=count,
            sample=sample,
        )

        subscription_sites.additional_properties = d
        return subscription_sites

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
