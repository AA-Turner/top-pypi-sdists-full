from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="UptimeMonitorUpdate")


@_attrs_define
class UptimeMonitorUpdate:
    """⛔ The URL is deliberately absent — see `updateUptimeMonitor`.

    Attributes:
        enabled (bool | Unset): Pause or resume. Pausing closes any open incident.
        name (str | Unset):
        check_from (None | str | Unset): ISO 3166-1 alpha-2 country the second-opinion check runs from, for a site that
            answers only visitors in one country. Empty or null checks from any of our locations. ⛔ A country we cannot
            check from is refused with 422 naming the countries we can (`check_from_countries` on the list) — never a silent
            fallback to another country, which would read a geofenced site as down.
    """

    enabled: bool | Unset = UNSET
    name: str | Unset = UNSET
    check_from: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        name = self.name

        check_from: None | str | Unset
        if isinstance(self.check_from, Unset):
            check_from = UNSET
        else:
            check_from = self.check_from

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if enabled is not UNSET:
            field_dict["enabled"] = enabled
        if name is not UNSET:
            field_dict["name"] = name
        if check_from is not UNSET:
            field_dict["check_from"] = check_from

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        enabled = d.pop("enabled", UNSET)

        name = d.pop("name", UNSET)

        def _parse_check_from(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        check_from = _parse_check_from(d.pop("check_from", UNSET))

        uptime_monitor_update = cls(
            enabled=enabled,
            name=name,
            check_from=check_from,
        )

        uptime_monitor_update.additional_properties = d
        return uptime_monitor_update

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
