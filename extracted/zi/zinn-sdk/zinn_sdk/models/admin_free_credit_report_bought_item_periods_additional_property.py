from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdminFreeCreditReportBoughtItemPeriodsAdditionalProperty")


@_attrs_define
class AdminFreeCreditReportBoughtItemPeriodsAdditionalProperty:
    """
    Attributes:
        hours (int):
        servers (int):
        free_minor (int):
        cost_usd_minor (int | None):
    """

    hours: int
    servers: int
    free_minor: int
    cost_usd_minor: int | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        hours = self.hours

        servers = self.servers

        free_minor = self.free_minor

        cost_usd_minor: int | None
        cost_usd_minor = self.cost_usd_minor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "hours": hours,
                "servers": servers,
                "free_minor": free_minor,
                "cost_usd_minor": cost_usd_minor,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        hours = d.pop("hours")

        servers = d.pop("servers")

        free_minor = d.pop("free_minor")

        def _parse_cost_usd_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        cost_usd_minor = _parse_cost_usd_minor(d.pop("cost_usd_minor"))

        admin_free_credit_report_bought_item_periods_additional_property = cls(
            hours=hours,
            servers=servers,
            free_minor=free_minor,
            cost_usd_minor=cost_usd_minor,
        )

        admin_free_credit_report_bought_item_periods_additional_property.additional_properties = d
        return admin_free_credit_report_bought_item_periods_additional_property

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
