from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdminGoogleAdsPerformanceCounts")


@_attrs_define
class AdminGoogleAdsPerformanceCounts:
    """
    Attributes:
        needs_you (int):
        autopilot (int):
        information (int):
        watching (int): Ideas not proven yet; re-checked every audit
    """

    needs_you: int
    autopilot: int
    information: int
    watching: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        needs_you = self.needs_you

        autopilot = self.autopilot

        information = self.information

        watching = self.watching

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "needs_you": needs_you,
                "autopilot": autopilot,
                "information": information,
                "watching": watching,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        needs_you = d.pop("needs_you")

        autopilot = d.pop("autopilot")

        information = d.pop("information")

        watching = d.pop("watching")

        admin_google_ads_performance_counts = cls(
            needs_you=needs_you,
            autopilot=autopilot,
            information=information,
            watching=watching,
        )

        admin_google_ads_performance_counts.additional_properties = d
        return admin_google_ads_performance_counts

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
