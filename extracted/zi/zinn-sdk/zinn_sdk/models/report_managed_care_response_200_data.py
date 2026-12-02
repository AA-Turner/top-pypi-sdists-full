from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ReportManagedCareResponse200Data")


@_attrs_define
class ReportManagedCareResponse200Data:
    """
    Attributes:
        next_report_seconds (int):
    """

    next_report_seconds: int

    def to_dict(self) -> dict[str, Any]:
        next_report_seconds = self.next_report_seconds

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "next_report_seconds": next_report_seconds,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        next_report_seconds = d.pop("next_report_seconds")

        report_managed_care_response_200_data = cls(
            next_report_seconds=next_report_seconds,
        )

        return report_managed_care_response_200_data
