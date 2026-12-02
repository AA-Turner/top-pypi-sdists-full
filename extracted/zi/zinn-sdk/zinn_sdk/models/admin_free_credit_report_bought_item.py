from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.admin_free_credit_report_bought_item_periods import AdminFreeCreditReportBoughtItemPeriods


T = TypeVar("T", bound="AdminFreeCreditReportBoughtItem")


@_attrs_define
class AdminFreeCreditReportBoughtItem:
    """
    Attributes:
        size (str):
        location (str):
        currency (str):
        cost_known (bool):
        periods (AdminFreeCreditReportBoughtItemPeriods):
    """

    size: str
    location: str
    currency: str
    cost_known: bool
    periods: AdminFreeCreditReportBoughtItemPeriods
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        size = self.size

        location = self.location

        currency = self.currency

        cost_known = self.cost_known

        periods = self.periods.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "size": size,
                "location": location,
                "currency": currency,
                "cost_known": cost_known,
                "periods": periods,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_free_credit_report_bought_item_periods import AdminFreeCreditReportBoughtItemPeriods  # noqa: PLC0415

        d = dict(src_dict)
        size = d.pop("size")

        location = d.pop("location")

        currency = d.pop("currency")

        cost_known = d.pop("cost_known")

        periods = AdminFreeCreditReportBoughtItemPeriods.from_dict(d.pop("periods"))

        admin_free_credit_report_bought_item = cls(
            size=size,
            location=location,
            currency=currency,
            cost_known=cost_known,
            periods=periods,
        )

        admin_free_credit_report_bought_item.additional_properties = d
        return admin_free_credit_report_bought_item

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
