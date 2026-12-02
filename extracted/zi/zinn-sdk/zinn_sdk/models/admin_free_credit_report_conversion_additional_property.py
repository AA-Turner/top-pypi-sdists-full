from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.admin_free_credit_report_conversion_additional_property_revenue_item import (
        AdminFreeCreditReportConversionAdditionalPropertyRevenueItem,
    )


T = TypeVar("T", bound="AdminFreeCreditReportConversionAdditionalProperty")


@_attrs_define
class AdminFreeCreditReportConversionAdditionalProperty:
    """
    Attributes:
        orgs (int):
        paid_orgs (int):
        revenue (list[AdminFreeCreditReportConversionAdditionalPropertyRevenueItem]):
        cost_usd_minor (int):
        cost_unknown_hours (int):
        net_usd_minor (int):
        other_currency_revenue (bool):
    """

    orgs: int
    paid_orgs: int
    revenue: list[AdminFreeCreditReportConversionAdditionalPropertyRevenueItem]
    cost_usd_minor: int
    cost_unknown_hours: int
    net_usd_minor: int
    other_currency_revenue: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        orgs = self.orgs

        paid_orgs = self.paid_orgs

        revenue = []
        for revenue_item_data in self.revenue:
            revenue_item = revenue_item_data.to_dict()
            revenue.append(revenue_item)

        cost_usd_minor = self.cost_usd_minor

        cost_unknown_hours = self.cost_unknown_hours

        net_usd_minor = self.net_usd_minor

        other_currency_revenue = self.other_currency_revenue

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "orgs": orgs,
                "paid_orgs": paid_orgs,
                "revenue": revenue,
                "cost_usd_minor": cost_usd_minor,
                "cost_unknown_hours": cost_unknown_hours,
                "net_usd_minor": net_usd_minor,
                "other_currency_revenue": other_currency_revenue,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_free_credit_report_conversion_additional_property_revenue_item import (
            AdminFreeCreditReportConversionAdditionalPropertyRevenueItem,  # noqa: PLC0415
        )

        d = dict(src_dict)
        orgs = d.pop("orgs")

        paid_orgs = d.pop("paid_orgs")

        revenue = []
        _revenue = d.pop("revenue")
        for revenue_item_data in _revenue:
            revenue_item = AdminFreeCreditReportConversionAdditionalPropertyRevenueItem.from_dict(revenue_item_data)

            revenue.append(revenue_item)

        cost_usd_minor = d.pop("cost_usd_minor")

        cost_unknown_hours = d.pop("cost_unknown_hours")

        net_usd_minor = d.pop("net_usd_minor")

        other_currency_revenue = d.pop("other_currency_revenue")

        admin_free_credit_report_conversion_additional_property = cls(
            orgs=orgs,
            paid_orgs=paid_orgs,
            revenue=revenue,
            cost_usd_minor=cost_usd_minor,
            cost_unknown_hours=cost_unknown_hours,
            net_usd_minor=net_usd_minor,
            other_currency_revenue=other_currency_revenue,
        )

        admin_free_credit_report_conversion_additional_property.additional_properties = d
        return admin_free_credit_report_conversion_additional_property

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
