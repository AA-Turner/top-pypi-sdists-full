from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SeoAutopilotAnchorProfileMixType1")


@_attrs_define
class SeoAutopilotAnchorProfileMixType1:
    """
    Attributes:
        branded (int):
        keyword (int):
        other (int):
    """

    branded: int
    keyword: int
    other: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        branded = self.branded

        keyword = self.keyword

        other = self.other

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "branded": branded,
                "keyword": keyword,
                "other": other,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        branded = d.pop("branded")

        keyword = d.pop("keyword")

        other = d.pop("other")

        seo_autopilot_anchor_profile_mix_type_1 = cls(
            branded=branded,
            keyword=keyword,
            other=other,
        )

        seo_autopilot_anchor_profile_mix_type_1.additional_properties = d
        return seo_autopilot_anchor_profile_mix_type_1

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
