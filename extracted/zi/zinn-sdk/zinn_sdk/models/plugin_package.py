from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.plugin_package_source import PluginPackageSource
from ..types import UNSET, Unset

T = TypeVar("T", bound="PluginPackage")


@_attrs_define
class PluginPackage:
    """One installable plugin. ⛔ A licence key is never returned, only whether one is configured; the value lives in Vault.

    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        slug (str):
        name (str):
        source (PluginPackageSource):
        version (str | Unset):
        download_url (str | Unset):
        has_archive (bool | Unset):
        size_bytes (int | Unset):
        has_licence_key (bool | Unset):
        notes (str | Unset):
        created_at (datetime.datetime | Unset):
    """

    id: UUID
    slug: str
    name: str
    source: PluginPackageSource
    version: str | Unset = UNSET
    download_url: str | Unset = UNSET
    has_archive: bool | Unset = UNSET
    size_bytes: int | Unset = UNSET
    has_licence_key: bool | Unset = UNSET
    notes: str | Unset = UNSET
    created_at: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        slug = self.slug

        name = self.name

        source = self.source.value

        version = self.version

        download_url = self.download_url

        has_archive = self.has_archive

        size_bytes = self.size_bytes

        has_licence_key = self.has_licence_key

        notes = self.notes

        created_at: str | Unset = UNSET
        if not isinstance(self.created_at, Unset):
            created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "slug": slug,
                "name": name,
                "source": source,
            }
        )
        if version is not UNSET:
            field_dict["version"] = version
        if download_url is not UNSET:
            field_dict["download_url"] = download_url
        if has_archive is not UNSET:
            field_dict["has_archive"] = has_archive
        if size_bytes is not UNSET:
            field_dict["size_bytes"] = size_bytes
        if has_licence_key is not UNSET:
            field_dict["has_licence_key"] = has_licence_key
        if notes is not UNSET:
            field_dict["notes"] = notes
        if created_at is not UNSET:
            field_dict["created_at"] = created_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        slug = d.pop("slug")

        name = d.pop("name")

        source = PluginPackageSource(d.pop("source"))

        version = d.pop("version", UNSET)

        download_url = d.pop("download_url", UNSET)

        has_archive = d.pop("has_archive", UNSET)

        size_bytes = d.pop("size_bytes", UNSET)

        has_licence_key = d.pop("has_licence_key", UNSET)

        notes = d.pop("notes", UNSET)

        _created_at = d.pop("created_at", UNSET)
        created_at: datetime.datetime | Unset
        if isinstance(_created_at, Unset):
            created_at = UNSET
        else:
            created_at = datetime.datetime.fromisoformat(_created_at)

        plugin_package = cls(
            id=id,
            slug=slug,
            name=name,
            source=source,
            version=version,
            download_url=download_url,
            has_archive=has_archive,
            size_bytes=size_bytes,
            has_licence_key=has_licence_key,
            notes=notes,
            created_at=created_at,
        )

        plugin_package.additional_properties = d
        return plugin_package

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
