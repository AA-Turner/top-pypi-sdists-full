from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="SetSiteWordPressNetworkPluginBody")


@_attrs_define
class SetSiteWordPressNetworkPluginBody:
    """
    Attributes:
        active (bool): Whether the plugin should be network-active after this call. Example: True.
    """

    active: bool

    def to_dict(self) -> dict[str, Any]:
        active = self.active

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "active": active,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        active = d.pop("active")

        set_site_word_press_network_plugin_body = cls(
            active=active,
        )

        return set_site_word_press_network_plugin_body
