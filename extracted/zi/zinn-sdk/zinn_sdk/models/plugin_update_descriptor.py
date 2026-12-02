from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="PluginUpdateDescriptor")


@_attrs_define
class PluginUpdateDescriptor:
    """A newer release, in the exact shape the shipped updater's `parse_response` reads. Every field name here is read from
    that file rather than chosen: a response that is nearly right is discarded on every site, silently.

        Attributes:
            version (str):
            package (str): Where to fetch the archive. Always HTTPS on our own hostname — the updater refuses any other
                host, which is what stops a forged descriptor pointing a site at somebody else's zip.
            package_sha256 (str):
            tested (str | Unset):
            requires (str | Unset):
            requires_php (str | Unset):
            changelog (str | Unset):
            homepage (str | Unset):
    """

    version: str
    package: str
    package_sha256: str
    tested: str | Unset = UNSET
    requires: str | Unset = UNSET
    requires_php: str | Unset = UNSET
    changelog: str | Unset = UNSET
    homepage: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        version = self.version

        package = self.package

        package_sha256 = self.package_sha256

        tested = self.tested

        requires = self.requires

        requires_php = self.requires_php

        changelog = self.changelog

        homepage = self.homepage

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "version": version,
                "package": package,
                "package_sha256": package_sha256,
            }
        )
        if tested is not UNSET:
            field_dict["tested"] = tested
        if requires is not UNSET:
            field_dict["requires"] = requires
        if requires_php is not UNSET:
            field_dict["requires_php"] = requires_php
        if changelog is not UNSET:
            field_dict["changelog"] = changelog
        if homepage is not UNSET:
            field_dict["homepage"] = homepage

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        version = d.pop("version")

        package = d.pop("package")

        package_sha256 = d.pop("package_sha256")

        tested = d.pop("tested", UNSET)

        requires = d.pop("requires", UNSET)

        requires_php = d.pop("requires_php", UNSET)

        changelog = d.pop("changelog", UNSET)

        homepage = d.pop("homepage", UNSET)

        plugin_update_descriptor = cls(
            version=version,
            package=package,
            package_sha256=package_sha256,
            tested=tested,
            requires=requires,
            requires_php=requires_php,
            changelog=changelog,
            homepage=homepage,
        )

        plugin_update_descriptor.additional_properties = d
        return plugin_update_descriptor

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
