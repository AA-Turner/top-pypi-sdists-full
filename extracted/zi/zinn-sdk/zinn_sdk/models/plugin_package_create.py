from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.plugin_package_create_source import PluginPackageCreateSource
from ..types import UNSET, Unset

T = TypeVar("T", bound="PluginPackageCreate")


@_attrs_define
class PluginPackageCreate:
    """
    Attributes:
        slug (str): The wp.org directory name — letters, numbers, dashes, underscores.
        source (PluginPackageCreateSource):
        name (str | Unset):
        version (str | Unset):
        download_url (str | Unset):
        licence_key_ref (str | Unset): A **Vault path**, never the key itself.
        notes (str | Unset):
    """

    slug: str
    source: PluginPackageCreateSource
    name: str | Unset = UNSET
    version: str | Unset = UNSET
    download_url: str | Unset = UNSET
    licence_key_ref: str | Unset = UNSET
    notes: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        slug = self.slug

        source = self.source.value

        name = self.name

        version = self.version

        download_url = self.download_url

        licence_key_ref = self.licence_key_ref

        notes = self.notes

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "slug": slug,
                "source": source,
            }
        )
        if name is not UNSET:
            field_dict["name"] = name
        if version is not UNSET:
            field_dict["version"] = version
        if download_url is not UNSET:
            field_dict["download_url"] = download_url
        if licence_key_ref is not UNSET:
            field_dict["licence_key_ref"] = licence_key_ref
        if notes is not UNSET:
            field_dict["notes"] = notes

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        slug = d.pop("slug")

        source = PluginPackageCreateSource(d.pop("source"))

        name = d.pop("name", UNSET)

        version = d.pop("version", UNSET)

        download_url = d.pop("download_url", UNSET)

        licence_key_ref = d.pop("licence_key_ref", UNSET)

        notes = d.pop("notes", UNSET)

        plugin_package_create = cls(
            slug=slug,
            source=source,
            name=name,
            version=version,
            download_url=download_url,
            licence_key_ref=licence_key_ref,
            notes=notes,
        )

        plugin_package_create.additional_properties = d
        return plugin_package_create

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
