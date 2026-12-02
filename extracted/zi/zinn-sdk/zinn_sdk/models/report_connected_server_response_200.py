from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.report_connected_server_response_200_data import ReportConnectedServerResponse200Data


T = TypeVar("T", bound="ReportConnectedServerResponse200")


@_attrs_define
class ReportConnectedServerResponse200:
    """
    Attributes:
        data (ReportConnectedServerResponse200Data):
    """

    data: ReportConnectedServerResponse200Data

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
        from ..models.report_connected_server_response_200_data import ReportConnectedServerResponse200Data  # noqa: PLC0415

        d = dict(src_dict)
        data = ReportConnectedServerResponse200Data.from_dict(d.pop("data"))

        report_connected_server_response_200 = cls(
            data=data,
        )

        return report_connected_server_response_200
