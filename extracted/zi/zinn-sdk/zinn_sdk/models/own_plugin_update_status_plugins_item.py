from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.own_plugin_update_status_plugins_item_source import OwnPluginUpdateStatusPluginsItemSource

T = TypeVar("T", bound="OwnPluginUpdateStatusPluginsItem")


@_attrs_define
class OwnPluginUpdateStatusPluginsItem:
    """
    Attributes:
        slug (str):
        source (OwnPluginUpdateStatusPluginsItemSource):
        current (None | str): The version sites are updated to; null when unreadable.
        canary_passes (int):
        customers_admitted (bool):
    """

    slug: str
    source: OwnPluginUpdateStatusPluginsItemSource
    current: None | str
    canary_passes: int
    customers_admitted: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        slug = self.slug

        source = self.source.value

        current: None | str
        current = self.current

        canary_passes = self.canary_passes

        customers_admitted = self.customers_admitted

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "slug": slug,
                "source": source,
                "current": current,
                "canary_passes": canary_passes,
                "customers_admitted": customers_admitted,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        slug = d.pop("slug")

        source = OwnPluginUpdateStatusPluginsItemSource(d.pop("source"))

        def _parse_current(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        current = _parse_current(d.pop("current"))

        canary_passes = d.pop("canary_passes")

        customers_admitted = d.pop("customers_admitted")

        own_plugin_update_status_plugins_item = cls(
            slug=slug,
            source=source,
            current=current,
            canary_passes=canary_passes,
            customers_admitted=customers_admitted,
        )

        own_plugin_update_status_plugins_item.additional_properties = d
        return own_plugin_update_status_plugins_item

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
