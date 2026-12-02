from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_site_guard import AdsSiteGuard
    from ..models.ads_site_guard_monitor import AdsSiteGuardMonitor
    from ..models.ads_site_guard_settings import AdsSiteGuardSettings


T = TypeVar("T", bound="ListAdsSiteGuardsResponse200")


@_attrs_define
class ListAdsSiteGuardsResponse200:
    """
    Attributes:
        data (list[AdsSiteGuard]):
        monitors (list[AdsSiteGuardMonitor]):
        settings (AdsSiteGuardSettings): za-207 (docs/1006 §64a): hosting-aware ads for one account. Every number is the
            customer's own; `recommended` holds our defaults (for "Reset to recommended") and `bounds` the accepted range.
            The guard reads the stored values.
    """

    data: list[AdsSiteGuard]
    monitors: list[AdsSiteGuardMonitor]
    settings: AdsSiteGuardSettings
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        monitors = []
        for monitors_item_data in self.monitors:
            monitors_item = monitors_item_data.to_dict()
            monitors.append(monitors_item)

        settings = self.settings.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "monitors": monitors,
                "settings": settings,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_site_guard import AdsSiteGuard  # noqa: PLC0415
        from ..models.ads_site_guard_monitor import AdsSiteGuardMonitor  # noqa: PLC0415
        from ..models.ads_site_guard_settings import AdsSiteGuardSettings  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = AdsSiteGuard.from_dict(data_item_data)

            data.append(data_item)

        monitors = []
        _monitors = d.pop("monitors")
        for monitors_item_data in _monitors:
            monitors_item = AdsSiteGuardMonitor.from_dict(monitors_item_data)

            monitors.append(monitors_item)

        settings = AdsSiteGuardSettings.from_dict(d.pop("settings"))

        list_ads_site_guards_response_200 = cls(
            data=data,
            monitors=monitors,
            settings=settings,
        )

        list_ads_site_guards_response_200.additional_properties = d
        return list_ads_site_guards_response_200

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
