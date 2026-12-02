from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ReportConnectedServerResponse200Data")


@_attrs_define
class ReportConnectedServerResponse200Data:
    """
    Attributes:
        managed (bool):
        revoke_panel (bool): Remove our panel account, both key files and the sudo entry now.
        next_report_seconds (int):
    """

    managed: bool
    revoke_panel: bool
    next_report_seconds: int

    def to_dict(self) -> dict[str, Any]:
        managed = self.managed

        revoke_panel = self.revoke_panel

        next_report_seconds = self.next_report_seconds

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "managed": managed,
                "revoke_panel": revoke_panel,
                "next_report_seconds": next_report_seconds,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        managed = d.pop("managed")

        revoke_panel = d.pop("revoke_panel")

        next_report_seconds = d.pop("next_report_seconds")

        report_connected_server_response_200_data = cls(
            managed=managed,
            revoke_panel=revoke_panel,
            next_report_seconds=next_report_seconds,
        )

        return report_connected_server_response_200_data
