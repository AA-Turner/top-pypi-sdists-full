from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsAnalyticsMarkerCounts")


@_attrs_define
class AdsAnalyticsMarkerCounts:
    """
    Attributes:
        zinn (int): Changes Zinn® Ads made (the audit, the autopilot, Simple mode, the assistant).
        you (int): Changes a person made in the dashboard or the customer's own API key made.
        google (int): Changes Google made in the account by itself.
    """

    zinn: int
    you: int
    google: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        zinn = self.zinn

        you = self.you

        google = self.google

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "zinn": zinn,
                "you": you,
                "google": google,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        zinn = d.pop("zinn")

        you = d.pop("you")

        google = d.pop("google")

        ads_analytics_marker_counts = cls(
            zinn=zinn,
            you=you,
            google=google,
        )

        ads_analytics_marker_counts.additional_properties = d
        return ads_analytics_marker_counts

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
