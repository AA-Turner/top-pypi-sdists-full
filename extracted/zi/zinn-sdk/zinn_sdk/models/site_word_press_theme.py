from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="SiteWordPressTheme")


@_attrs_define
class SiteWordPressTheme:
    """One theme installed on a site's WordPress — the same four facts as a plugin.

    Attributes:
        name (str): The theme's slug, as WordPress knows it. Example: twentytwentyfive.
        status (str): The theme's activation status, in the vendor's own words. Example: active.
        version (str): The installed version, or `""` when the vendor did not state one. Example: 1.2.
        update_version (str): The version waiting, or `""` when the theme is current. Example: 1.3.
    """

    name: str
    status: str
    version: str
    update_version: str

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        status = self.status

        version = self.version

        update_version = self.update_version

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "name": name,
                "status": status,
                "version": version,
                "update_version": update_version,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        status = d.pop("status")

        version = d.pop("version")

        update_version = d.pop("update_version")

        site_word_press_theme = cls(
            name=name,
            status=status,
            version=version,
            update_version=update_version,
        )

        return site_word_press_theme
