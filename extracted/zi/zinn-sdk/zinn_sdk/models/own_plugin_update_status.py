from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.own_plugin_update_status_halts_item import OwnPluginUpdateStatusHaltsItem
    from ..models.own_plugin_update_status_plugins_item import OwnPluginUpdateStatusPluginsItem


T = TypeVar("T", bound="OwnPluginUpdateStatus")


@_attrs_define
class OwnPluginUpdateStatus:
    """
    Attributes:
        customers_enabled (bool):
        paused (bool):
        updated_by (str):
        plugins (list[OwnPluginUpdateStatusPluginsItem]):
        halts (list[OwnPluginUpdateStatusHaltsItem]):
    """

    customers_enabled: bool
    paused: bool
    updated_by: str
    plugins: list[OwnPluginUpdateStatusPluginsItem]
    halts: list[OwnPluginUpdateStatusHaltsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        customers_enabled = self.customers_enabled

        paused = self.paused

        updated_by = self.updated_by

        plugins = []
        for plugins_item_data in self.plugins:
            plugins_item = plugins_item_data.to_dict()
            plugins.append(plugins_item)

        halts = []
        for halts_item_data in self.halts:
            halts_item = halts_item_data.to_dict()
            halts.append(halts_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "customers_enabled": customers_enabled,
                "paused": paused,
                "updated_by": updated_by,
                "plugins": plugins,
                "halts": halts,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.own_plugin_update_status_halts_item import OwnPluginUpdateStatusHaltsItem  # noqa: PLC0415
        from ..models.own_plugin_update_status_plugins_item import OwnPluginUpdateStatusPluginsItem  # noqa: PLC0415

        d = dict(src_dict)
        customers_enabled = d.pop("customers_enabled")

        paused = d.pop("paused")

        updated_by = d.pop("updated_by")

        plugins = []
        _plugins = d.pop("plugins")
        for plugins_item_data in _plugins:
            plugins_item = OwnPluginUpdateStatusPluginsItem.from_dict(plugins_item_data)

            plugins.append(plugins_item)

        halts = []
        _halts = d.pop("halts")
        for halts_item_data in _halts:
            halts_item = OwnPluginUpdateStatusHaltsItem.from_dict(halts_item_data)

            halts.append(halts_item)

        own_plugin_update_status = cls(
            customers_enabled=customers_enabled,
            paused=paused,
            updated_by=updated_by,
            plugins=plugins,
            halts=halts,
        )

        own_plugin_update_status.additional_properties = d
        return own_plugin_update_status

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
