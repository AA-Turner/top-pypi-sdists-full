from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsWordPressConfigTagType0")


@_attrs_define
class AdsWordPressConfigTagType0:
    """The site's Zinn® Ads tag (the same `AdsSiteTag` "Install on any site" edits; claiming a host creates or links it).
    Browser mode loads `script_url` and hands each conversion to it. `null` when the tag was deleted or switched off
    there.

        Attributes:
            script_url (str):
            public_key (str):
            version (int):
    """

    script_url: str
    public_key: str
    version: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        script_url = self.script_url

        public_key = self.public_key

        version = self.version

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "script_url": script_url,
                "public_key": public_key,
                "version": version,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        script_url = d.pop("script_url")

        public_key = d.pop("public_key")

        version = d.pop("version")

        ads_word_press_config_tag_type_0 = cls(
            script_url=script_url,
            public_key=public_key,
            version=version,
        )

        ads_word_press_config_tag_type_0.additional_properties = d
        return ads_word_press_config_tag_type_0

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
