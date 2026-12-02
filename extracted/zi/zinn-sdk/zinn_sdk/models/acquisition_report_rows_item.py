from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AcquisitionReportRowsItem")


@_attrs_define
class AcquisitionReportRowsItem:
    """
    Attributes:
        signups (int):
        attributed_signups (int):
        first_payments (int):
        payments (int):
        revenue_usd_minor (int): Net of tax, USD minor units, excluding refunded invoices.
        refunded_usd_minor (int):
        key (str):
    """

    signups: int
    attributed_signups: int
    first_payments: int
    payments: int
    revenue_usd_minor: int
    refunded_usd_minor: int
    key: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        signups = self.signups

        attributed_signups = self.attributed_signups

        first_payments = self.first_payments

        payments = self.payments

        revenue_usd_minor = self.revenue_usd_minor

        refunded_usd_minor = self.refunded_usd_minor

        key = self.key

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "signups": signups,
                "attributed_signups": attributed_signups,
                "first_payments": first_payments,
                "payments": payments,
                "revenue_usd_minor": revenue_usd_minor,
                "refunded_usd_minor": refunded_usd_minor,
                "key": key,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        signups = d.pop("signups")

        attributed_signups = d.pop("attributed_signups")

        first_payments = d.pop("first_payments")

        payments = d.pop("payments")

        revenue_usd_minor = d.pop("revenue_usd_minor")

        refunded_usd_minor = d.pop("refunded_usd_minor")

        key = d.pop("key")

        acquisition_report_rows_item = cls(
            signups=signups,
            attributed_signups=attributed_signups,
            first_payments=first_payments,
            payments=payments,
            revenue_usd_minor=revenue_usd_minor,
            refunded_usd_minor=refunded_usd_minor,
            key=key,
        )

        acquisition_report_rows_item.additional_properties = d
        return acquisition_report_rows_item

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
