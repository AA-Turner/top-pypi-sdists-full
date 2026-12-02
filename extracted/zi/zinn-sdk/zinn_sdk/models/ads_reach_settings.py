from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsReachSettings")


@_attrs_define
class AdsReachSettings:
    """za-86 (PARITY86) — a connection's reach settings for campaigns that cannot enter the auction (stored, or the
    Recommended).

        Attributes:
            reach_min_searches (int):
            reach_test_days (int):
    """

    reach_min_searches: int
    reach_test_days: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        reach_min_searches = self.reach_min_searches

        reach_test_days = self.reach_test_days

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "reach_min_searches": reach_min_searches,
                "reach_test_days": reach_test_days,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        reach_min_searches = d.pop("reach_min_searches")

        reach_test_days = d.pop("reach_test_days")

        ads_reach_settings = cls(
            reach_min_searches=reach_min_searches,
            reach_test_days=reach_test_days,
        )

        ads_reach_settings.additional_properties = d
        return ads_reach_settings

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
