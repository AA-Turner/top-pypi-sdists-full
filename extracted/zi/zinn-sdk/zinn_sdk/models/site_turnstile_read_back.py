from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteTurnstileReadBack")


@_attrs_define
class SiteTurnstileReadBack:
    """`check` only: what the site answered.

    Attributes:
        sitekey (str | Unset):
        plugin (bool | Unset):
    """

    sitekey: str | Unset = UNSET
    plugin: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        sitekey = self.sitekey

        plugin = self.plugin

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if sitekey is not UNSET:
            field_dict["sitekey"] = sitekey
        if plugin is not UNSET:
            field_dict["plugin"] = plugin

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        sitekey = d.pop("sitekey", UNSET)

        plugin = d.pop("plugin", UNSET)

        site_turnstile_read_back = cls(
            sitekey=sitekey,
            plugin=plugin,
        )

        site_turnstile_read_back.additional_properties = d
        return site_turnstile_read_back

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
