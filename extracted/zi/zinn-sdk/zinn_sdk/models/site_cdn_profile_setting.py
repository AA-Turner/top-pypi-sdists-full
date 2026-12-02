from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SiteCdnProfileSetting")


@_attrs_define
class SiteCdnProfileSetting:
    """One knob of the recommended profile, with the provider's live value beside it.

    Attributes:
        key (str): The setting this row is about, e.g. `cache_level` or `ssl_mode`.
        recommended (str): The value we recommend, rendered as a string. Deliberately not a union of string and boolean:
            these are shown to a customer, never computed with, and a `oneOf` here would make every caller narrow a type
            before it could print a label.
        actual (str): The value the provider currently has, rendered the same way.
        matches (bool): Whether the provider's value equals the recommendation.
    """

    key: str
    recommended: str
    actual: str
    matches: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        recommended = self.recommended

        actual = self.actual

        matches = self.matches

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "recommended": recommended,
                "actual": actual,
                "matches": matches,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = d.pop("key")

        recommended = d.pop("recommended")

        actual = d.pop("actual")

        matches = d.pop("matches")

        site_cdn_profile_setting = cls(
            key=key,
            recommended=recommended,
            actual=actual,
            matches=matches,
        )

        site_cdn_profile_setting.additional_properties = d
        return site_cdn_profile_setting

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
