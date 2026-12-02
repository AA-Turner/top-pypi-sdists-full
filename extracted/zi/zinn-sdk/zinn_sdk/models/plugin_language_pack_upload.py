from __future__ import annotations

from collections.abc import Mapping
from io import BytesIO
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from .. import types
from ..types import File

T = TypeVar("T", bound="PluginLanguagePackUpload")


@_attrs_define
class PluginLanguagePackUpload:
    """
    Attributes:
        slug (str): The plugin's text domain.
        version (str):
        locale (str):
        package_sha256 (str):
        package (File): The pack zip.
    """

    slug: str
    version: str
    locale: str
    package_sha256: str
    package: File
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        slug = self.slug

        version = self.version

        locale = self.locale

        package_sha256 = self.package_sha256

        package = self.package.to_tuple()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "slug": slug,
                "version": version,
                "locale": locale,
                "package_sha256": package_sha256,
                "package": package,
            }
        )

        return field_dict

    def to_multipart(self) -> types.RequestFiles:
        files: types.RequestFiles = []

        files.append(("slug", (None, str(self.slug).encode(), "text/plain")))

        files.append(("version", (None, str(self.version).encode(), "text/plain")))

        files.append(("locale", (None, str(self.locale).encode(), "text/plain")))

        files.append(("package_sha256", (None, str(self.package_sha256).encode(), "text/plain")))

        files.append(("package", self.package.to_tuple()))

        for prop_name, prop in self.additional_properties.items():
            files.append((prop_name, (None, str(prop).encode(), "text/plain")))

        return files

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        slug = d.pop("slug")

        version = d.pop("version")

        locale = d.pop("locale")

        package_sha256 = d.pop("package_sha256")

        package = File(payload=BytesIO(d.pop("package")))

        plugin_language_pack_upload = cls(
            slug=slug,
            version=version,
            locale=locale,
            package_sha256=package_sha256,
            package=package,
        )

        plugin_language_pack_upload.additional_properties = d
        return plugin_language_pack_upload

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
