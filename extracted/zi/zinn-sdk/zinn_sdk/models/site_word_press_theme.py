from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="SiteWordPressTheme")


@_attrs_define
class SiteWordPressTheme:
    """One theme installed on a site's WordPress: the same facts as a plugin, plus the theme's screenshot.

    Attributes:
        name (str): The theme's slug, as WordPress knows it. Example: twentytwentyfive.
        title (str): The theme header's Theme Name as plain one-line text (P3-091), or `""` when the platform does not
            report it; a screen then shows the slug. Example: Twenty Twenty-Five.
        author (str): The theme header's Author as plain text (tags stripped), or `""`. Example: the WordPress team.
        description (str): The theme header's Description folded to one line (tags stripped, clamped to 200 characters),
            or `""`. Example: Twenty Twenty-Five emphasizes simplicity and adaptability..
        screenshot_url (str): The https address of the theme's screenshot on the site itself (P3-091), or `""` when the
            theme has none, the site is not served over https, or it could not be read. Example: https://example.com/wp-
            content/themes/twentytwentyfive/screenshot.png.
        status (str): The theme's activation status, in the vendor's own words. Example: active.
        version (str): The installed version, or `""` when the vendor did not state one. Example: 1.2.
        update_version (str): The version waiting, or `""` when the theme is current. Example: 1.3.
    """

    name: str
    title: str
    author: str
    description: str
    screenshot_url: str
    status: str
    version: str
    update_version: str

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        title = self.title

        author = self.author

        description = self.description

        screenshot_url = self.screenshot_url

        status = self.status

        version = self.version

        update_version = self.update_version

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "name": name,
                "title": title,
                "author": author,
                "description": description,
                "screenshot_url": screenshot_url,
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

        title = d.pop("title")

        author = d.pop("author")

        description = d.pop("description")

        screenshot_url = d.pop("screenshot_url")

        status = d.pop("status")

        version = d.pop("version")

        update_version = d.pop("update_version")

        site_word_press_theme = cls(
            name=name,
            title=title,
            author=author,
            description=description,
            screenshot_url=screenshot_url,
            status=status,
            version=version,
            update_version=update_version,
        )

        return site_word_press_theme
