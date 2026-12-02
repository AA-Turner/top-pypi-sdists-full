from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SiteBlueprintTitleSuggestion")


@_attrs_define
class SiteBlueprintTitleSuggestion:
    """
    Attributes:
        site_title (str):
        tagline (str):
    """

    site_title: str
    tagline: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_title = self.site_title

        tagline = self.tagline

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_title": site_title,
                "tagline": tagline,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_title = d.pop("site_title")

        tagline = d.pop("tagline")

        site_blueprint_title_suggestion = cls(
            site_title=site_title,
            tagline=tagline,
        )

        site_blueprint_title_suggestion.additional_properties = d
        return site_blueprint_title_suggestion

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
