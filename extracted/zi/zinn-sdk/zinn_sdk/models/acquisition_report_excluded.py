from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AcquisitionReportExcluded")


@_attrs_define
class AcquisitionReportExcluded:
    """Sign-ups and paid invoices of our own and test organisations that the figures leave out (zero when `include_tests`).

    Attributes:
        signups (int):
        payments (int):
    """

    signups: int
    payments: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        signups = self.signups

        payments = self.payments

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "signups": signups,
                "payments": payments,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        signups = d.pop("signups")

        payments = d.pop("payments")

        acquisition_report_excluded = cls(
            signups=signups,
            payments=payments,
        )

        acquisition_report_excluded.additional_properties = d
        return acquisition_report_excluded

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
