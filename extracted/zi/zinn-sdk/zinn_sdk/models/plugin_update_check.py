from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="PluginUpdateCheck")


@_attrs_define
class PluginUpdateCheck:
    """What the plugin sends. Its shape is fixed by the code already installed on customer sites; it is not ours to change
    without shipping a new plugin first.

        Attributes:
            slug (str): The plugin asking, e.g. `zinn-cache`.
            version (str): The version currently installed.
            site (str | Unset): The site's own home URL, for our logs.
    """

    slug: str
    version: str
    site: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        slug = self.slug

        version = self.version

        site = self.site

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "slug": slug,
                "version": version,
            }
        )
        if site is not UNSET:
            field_dict["site"] = site

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        slug = d.pop("slug")

        version = d.pop("version")

        site = d.pop("site", UNSET)

        plugin_update_check = cls(
            slug=slug,
            version=version,
            site=site,
        )

        plugin_update_check.additional_properties = d
        return plugin_update_check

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
