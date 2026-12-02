from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.report_trial_guest_response_200_data import ReportTrialGuestResponse200Data


T = TypeVar("T", bound="ReportTrialGuestResponse200")


@_attrs_define
class ReportTrialGuestResponse200:
    """
    Attributes:
        data (ReportTrialGuestResponse200Data):
    """

    data: ReportTrialGuestResponse200Data

    def to_dict(self) -> dict[str, Any]:
        data = self.data.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "data": data,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.report_trial_guest_response_200_data import ReportTrialGuestResponse200Data  # noqa: PLC0415

        d = dict(src_dict)
        data = ReportTrialGuestResponse200Data.from_dict(d.pop("data"))

        report_trial_guest_response_200 = cls(
            data=data,
        )

        return report_trial_guest_response_200
