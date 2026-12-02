from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="PluginLanguagePackPublished")


@_attrs_define
class PluginLanguagePackPublished:
    """
    Attributes:
        slug (str):
        version (str):
        locale (str):
        package_sha256 (str): The digest of the pack the channel serves.
        created (bool): False when the same files were already published.
    """

    slug: str
    version: str
    locale: str
    package_sha256: str
    created: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        slug = self.slug

        version = self.version

        locale = self.locale

        package_sha256 = self.package_sha256

        created = self.created

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "slug": slug,
                "version": version,
                "locale": locale,
                "package_sha256": package_sha256,
                "created": created,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        slug = d.pop("slug")

        version = d.pop("version")

        locale = d.pop("locale")

        package_sha256 = d.pop("package_sha256")

        created = d.pop("created")

        plugin_language_pack_published = cls(
            slug=slug,
            version=version,
            locale=locale,
            package_sha256=package_sha256,
            created=created,
        )

        plugin_language_pack_published.additional_properties = d
        return plugin_language_pack_published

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
