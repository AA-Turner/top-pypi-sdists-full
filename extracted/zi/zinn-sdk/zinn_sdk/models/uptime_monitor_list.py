from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.uptime_allowance import UptimeAllowance
    from ..models.uptime_monitor import UptimeMonitor


T = TypeVar("T", bound="UptimeMonitorList")


@_attrs_define
class UptimeMonitorList:
    """
    Attributes:
        data (list[UptimeMonitor]):
        allowance (UptimeAllowance):
        check_from_countries (list[str] | Unset): The countries a monitor's `check_from` may name right now, sorted.
            Derived from our live check locations, so a country disappears from here the moment we can no longer check from
            it.
    """

    data: list[UptimeMonitor]
    allowance: UptimeAllowance
    check_from_countries: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        allowance = self.allowance.to_dict()

        check_from_countries: list[str] | Unset = UNSET
        if not isinstance(self.check_from_countries, Unset):
            check_from_countries = self.check_from_countries

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "allowance": allowance,
            }
        )
        if check_from_countries is not UNSET:
            field_dict["check_from_countries"] = check_from_countries

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.uptime_allowance import UptimeAllowance  # noqa: PLC0415
        from ..models.uptime_monitor import UptimeMonitor  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = UptimeMonitor.from_dict(data_item_data)

            data.append(data_item)

        allowance = UptimeAllowance.from_dict(d.pop("allowance"))

        check_from_countries = cast(list[str], d.pop("check_from_countries", UNSET))

        uptime_monitor_list = cls(
            data=data,
            allowance=allowance,
            check_from_countries=check_from_countries,
        )

        uptime_monitor_list.additional_properties = d
        return uptime_monitor_list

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
