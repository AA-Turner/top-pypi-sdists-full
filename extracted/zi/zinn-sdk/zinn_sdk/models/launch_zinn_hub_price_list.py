from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="LaunchZinnHubPriceList")


@_attrs_define
class LaunchZinnHubPriceList:
    """Amounts are whole minor units of `currency`.

    Attributes:
        currency (str):
        free (bool): Whether a free launch exists as well.
        free_weeks_min (int):
        free_weeks_max (int):
        launch_minor (int):
        casino_launch_minor (int):
        featured_minor (int):
        featured_days (int):
        spotlight_7_minor (int): Seven days in the spotlight.
    """

    currency: str
    free: bool
    free_weeks_min: int
    free_weeks_max: int
    launch_minor: int
    casino_launch_minor: int
    featured_minor: int
    featured_days: int
    spotlight_7_minor: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        currency = self.currency

        free = self.free

        free_weeks_min = self.free_weeks_min

        free_weeks_max = self.free_weeks_max

        launch_minor = self.launch_minor

        casino_launch_minor = self.casino_launch_minor

        featured_minor = self.featured_minor

        featured_days = self.featured_days

        spotlight_7_minor = self.spotlight_7_minor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "currency": currency,
                "free": free,
                "free_weeks_min": free_weeks_min,
                "free_weeks_max": free_weeks_max,
                "launch_minor": launch_minor,
                "casino_launch_minor": casino_launch_minor,
                "featured_minor": featured_minor,
                "featured_days": featured_days,
                "spotlight_7_minor": spotlight_7_minor,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        currency = d.pop("currency")

        free = d.pop("free")

        free_weeks_min = d.pop("free_weeks_min")

        free_weeks_max = d.pop("free_weeks_max")

        launch_minor = d.pop("launch_minor")

        casino_launch_minor = d.pop("casino_launch_minor")

        featured_minor = d.pop("featured_minor")

        featured_days = d.pop("featured_days")

        spotlight_7_minor = d.pop("spotlight_7_minor")

        launch_zinn_hub_price_list = cls(
            currency=currency,
            free=free,
            free_weeks_min=free_weeks_min,
            free_weeks_max=free_weeks_max,
            launch_minor=launch_minor,
            casino_launch_minor=casino_launch_minor,
            featured_minor=featured_minor,
            featured_days=featured_days,
            spotlight_7_minor=spotlight_7_minor,
        )

        launch_zinn_hub_price_list.additional_properties = d
        return launch_zinn_hub_price_list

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
