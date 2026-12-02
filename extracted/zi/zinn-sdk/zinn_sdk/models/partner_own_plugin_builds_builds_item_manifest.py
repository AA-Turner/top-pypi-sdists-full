from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="PartnerOwnPluginBuildsBuildsItemManifest")


@_attrs_define
class PartnerOwnPluginBuildsBuildsItemManifest:
    """Every file of the build: `f` path -> size, `h` path -> sha256, `d` the directories. The per-file rule exempts a file
    inside one of our plugin folders only when its path is a released file and its size is within min(2 KB, 10%) of the
    released size; the sha256 is the integrity check and the malware-scan allowlist (a file of ours is known by its
    hash, never by its path).

    """

    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        partner_own_plugin_builds_builds_item_manifest = cls()

        partner_own_plugin_builds_builds_item_manifest.additional_properties = d
        return partner_own_plugin_builds_builds_item_manifest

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
