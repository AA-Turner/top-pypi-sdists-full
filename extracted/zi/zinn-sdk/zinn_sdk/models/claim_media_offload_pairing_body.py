from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ClaimMediaOffloadPairingBody")


@_attrs_define
class ClaimMediaOffloadPairingBody:
    """
    Attributes:
        code (str):
        plugin_version (str | Unset):
        site_url (str | Unset):
    """

    code: str
    plugin_version: str | Unset = UNSET
    site_url: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        plugin_version = self.plugin_version

        site_url = self.site_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
            }
        )
        if plugin_version is not UNSET:
            field_dict["plugin_version"] = plugin_version
        if site_url is not UNSET:
            field_dict["site_url"] = site_url

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        plugin_version = d.pop("plugin_version", UNSET)

        site_url = d.pop("site_url", UNSET)

        claim_media_offload_pairing_body = cls(
            code=code,
            plugin_version=plugin_version,
            site_url=site_url,
        )

        claim_media_offload_pairing_body.additional_properties = d
        return claim_media_offload_pairing_body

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
