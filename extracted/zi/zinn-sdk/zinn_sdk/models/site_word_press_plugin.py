from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="SiteWordPressPlugin")


@_attrs_define
class SiteWordPressPlugin:
    """One plugin installed on a site's WordPress.

    Attributes:
        name (str): The plugin's slug, as WordPress knows it. Example: woocommerce.
        title (str): The plugin header's Plugin Name as plain one-line text (P3-092), or `""` when the platform does not
            report it; a screen then shows the slug. Example: WooCommerce.
        author (str): The plugin header's Author as plain text (tags stripped), or `""`. Example: Automattic.
        description (str): The plugin header's Description folded to one line (tags stripped, clamped to 200
            characters), or `""`. Example: An ecommerce toolkit that helps you sell anything..
        status (str): The plugin's activation status, in the vendor's own words. Example: active.
        version (str): The installed version, or `""` when the vendor did not state one. Example: 9.4.2.
        update_version (str): The version waiting, or `""` when the plugin is current. ⛔ A string and not a boolean,
            because a screen that can name the waiting version is more useful than one that can only say "update" — and
            named `update_version` because `update` is a reserved method one layer down. Example: 9.5.0.
        managed (bool): A Zinn® plugin the platform depends on (the preinstalled platform set). Shown as "Managed by
            Zinn®"; deactivating or removing it is refused with 422 `refusal.wordpress.managedPlugin`. Example: False.
    """

    name: str
    title: str
    author: str
    description: str
    status: str
    version: str
    update_version: str
    managed: bool

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        title = self.title

        author = self.author

        description = self.description

        status = self.status

        version = self.version

        update_version = self.update_version

        managed = self.managed

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "name": name,
                "title": title,
                "author": author,
                "description": description,
                "status": status,
                "version": version,
                "update_version": update_version,
                "managed": managed,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        title = d.pop("title")

        author = d.pop("author")

        description = d.pop("description")

        status = d.pop("status")

        version = d.pop("version")

        update_version = d.pop("update_version")

        managed = d.pop("managed")

        site_word_press_plugin = cls(
            name=name,
            title=title,
            author=author,
            description=description,
            status=status,
            version=version,
            update_version=update_version,
            managed=managed,
        )

        return site_word_press_plugin
