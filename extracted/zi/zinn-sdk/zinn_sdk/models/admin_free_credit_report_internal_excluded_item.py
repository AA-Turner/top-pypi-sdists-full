from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.admin_free_credit_periods import AdminFreeCreditPeriods


T = TypeVar("T", bound="AdminFreeCreditReportInternalExcludedItem")


@_attrs_define
class AdminFreeCreditReportInternalExcludedItem:
    """
    Attributes:
        currency (str):
        periods (AdminFreeCreditPeriods):
    """

    currency: str
    periods: AdminFreeCreditPeriods
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        currency = self.currency

        periods = self.periods.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "currency": currency,
                "periods": periods,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_free_credit_periods import AdminFreeCreditPeriods  # noqa: PLC0415

        d = dict(src_dict)
        currency = d.pop("currency")

        periods = AdminFreeCreditPeriods.from_dict(d.pop("periods"))

        admin_free_credit_report_internal_excluded_item = cls(
            currency=currency,
            periods=periods,
        )

        admin_free_credit_report_internal_excluded_item.additional_properties = d
        return admin_free_credit_report_internal_excluded_item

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
