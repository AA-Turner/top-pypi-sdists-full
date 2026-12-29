from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.container_visitor_day import ContainerVisitorDay
    from ..models.container_visitor_month import ContainerVisitorMonth


T = TypeVar("T", bound="ContainerVisitors")


@_attrs_define
class ContainerVisitors:
    """
    Attributes:
        enabled (bool): Whether this app's visitors are being counted.
        days (list[ContainerVisitorDay]):
        months (list[ContainerVisitorMonth]): The months with at least one measured hour, oldest first.
    """

    enabled: bool
    days: list[ContainerVisitorDay]
    months: list[ContainerVisitorMonth]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        days = []
        for days_item_data in self.days:
            days_item = days_item_data.to_dict()
            days.append(days_item)

        months = []
        for months_item_data in self.months:
            months_item = months_item_data.to_dict()
            months.append(months_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "enabled": enabled,
                "days": days,
                "months": months,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.container_visitor_day import ContainerVisitorDay  # noqa: PLC0415
        from ..models.container_visitor_month import ContainerVisitorMonth  # noqa: PLC0415

        d = dict(src_dict)
        enabled = d.pop("enabled")

        days = []
        _days = d.pop("days")
        for days_item_data in _days:
            days_item = ContainerVisitorDay.from_dict(days_item_data)

            days.append(days_item)

        months = []
        _months = d.pop("months")
        for months_item_data in _months:
            months_item = ContainerVisitorMonth.from_dict(months_item_data)

            months.append(months_item)

        container_visitors = cls(
            enabled=enabled,
            days=days,
            months=months,
        )

        container_visitors.additional_properties = d
        return container_visitors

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
