from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="Dac7Seller")


@_attrs_define
class Dac7Seller:
    """
    Attributes:
        vendor_id (UUID):
        name (str): The seller's LEGAL name from their verification file, not their storefront name.
        currency (str):  Example: USD.
        consideration_minor (list[int]): Q1-Q4, in integer minor units. ⛔ **NET of commission** — HMRC asks for "the
            total amount paid to the seller for each quarter after all deductions", with fees reported separately. Reporting
            gross here AND the commission as fees would count our take twice and overstate every seller's income.
        fees_minor (list[int]): The commission we withheld, per quarter, in minor units.
        taxes_minor (list[int]): Tax withheld from the seller's consideration, per quarter. Zero on this platform, and
            it is a measured zero: we are merchant of record, so the VAT on a marketplace sale is our own output tax charged
            to the buyer, not a deduction from the seller.
        activities (list[int]): The number of relevant activities (accepted sales) per quarter.
        reportable (bool): Whether this seller's identity data is complete enough to file.
        total_consideration_minor (int | Unset):
        total_fees_minor (int | Unset):
        total_activities (int | Unset):
        missing (list[str] | Unset): Machine-readable tokens for the missing DAC7 data items.
        missing_labels (list[str] | Unset): The same gaps as sentences, for display.
    """

    vendor_id: UUID
    name: str
    currency: str
    consideration_minor: list[int]
    fees_minor: list[int]
    taxes_minor: list[int]
    activities: list[int]
    reportable: bool
    total_consideration_minor: int | Unset = UNSET
    total_fees_minor: int | Unset = UNSET
    total_activities: int | Unset = UNSET
    missing: list[str] | Unset = UNSET
    missing_labels: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        vendor_id = str(self.vendor_id)

        name = self.name

        currency = self.currency

        consideration_minor = self.consideration_minor

        fees_minor = self.fees_minor

        taxes_minor = self.taxes_minor

        activities = self.activities

        reportable = self.reportable

        total_consideration_minor = self.total_consideration_minor

        total_fees_minor = self.total_fees_minor

        total_activities = self.total_activities

        missing: list[str] | Unset = UNSET
        if not isinstance(self.missing, Unset):
            missing = self.missing

        missing_labels: list[str] | Unset = UNSET
        if not isinstance(self.missing_labels, Unset):
            missing_labels = self.missing_labels

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "vendor_id": vendor_id,
                "name": name,
                "currency": currency,
                "consideration_minor": consideration_minor,
                "fees_minor": fees_minor,
                "taxes_minor": taxes_minor,
                "activities": activities,
                "reportable": reportable,
            }
        )
        if total_consideration_minor is not UNSET:
            field_dict["total_consideration_minor"] = total_consideration_minor
        if total_fees_minor is not UNSET:
            field_dict["total_fees_minor"] = total_fees_minor
        if total_activities is not UNSET:
            field_dict["total_activities"] = total_activities
        if missing is not UNSET:
            field_dict["missing"] = missing
        if missing_labels is not UNSET:
            field_dict["missing_labels"] = missing_labels

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        vendor_id = UUID(d.pop("vendor_id"))

        name = d.pop("name")

        currency = d.pop("currency")

        consideration_minor = cast(list[int], d.pop("consideration_minor"))

        fees_minor = cast(list[int], d.pop("fees_minor"))

        taxes_minor = cast(list[int], d.pop("taxes_minor"))

        activities = cast(list[int], d.pop("activities"))

        reportable = d.pop("reportable")

        total_consideration_minor = d.pop("total_consideration_minor", UNSET)

        total_fees_minor = d.pop("total_fees_minor", UNSET)

        total_activities = d.pop("total_activities", UNSET)

        missing = cast(list[str], d.pop("missing", UNSET))

        missing_labels = cast(list[str], d.pop("missing_labels", UNSET))

        dac_7_seller = cls(
            vendor_id=vendor_id,
            name=name,
            currency=currency,
            consideration_minor=consideration_minor,
            fees_minor=fees_minor,
            taxes_minor=taxes_minor,
            activities=activities,
            reportable=reportable,
            total_consideration_minor=total_consideration_minor,
            total_fees_minor=total_fees_minor,
            total_activities=total_activities,
            missing=missing,
            missing_labels=missing_labels,
        )

        dac_7_seller.additional_properties = d
        return dac_7_seller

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
