from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.client_report_meter import ClientReportMeter


T = TypeVar("T", bound="ClientReportAllowance")


@_attrs_define
class ClientReportAllowance:
    """
    Attributes:
        held (bool): Whether the organisation has Client Reports at all. A pack on its own holds nothing.
        unlimited (bool):
        clients (ClientReportMeter):
        reports (ClientReportMeter):
        brands (ClientReportMeter):
        share_days (int): How long a new report's share link lives.
        own_sender (bool): Whether a look may carry its own sender name and a confirmed reply-to (Pro and Agency).
    """

    held: bool
    unlimited: bool
    clients: ClientReportMeter
    reports: ClientReportMeter
    brands: ClientReportMeter
    share_days: int
    own_sender: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        held = self.held

        unlimited = self.unlimited

        clients = self.clients.to_dict()

        reports = self.reports.to_dict()

        brands = self.brands.to_dict()

        share_days = self.share_days

        own_sender = self.own_sender

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "held": held,
                "unlimited": unlimited,
                "clients": clients,
                "reports": reports,
                "brands": brands,
                "share_days": share_days,
                "own_sender": own_sender,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.client_report_meter import ClientReportMeter  # noqa: PLC0415

        d = dict(src_dict)
        held = d.pop("held")

        unlimited = d.pop("unlimited")

        clients = ClientReportMeter.from_dict(d.pop("clients"))

        reports = ClientReportMeter.from_dict(d.pop("reports"))

        brands = ClientReportMeter.from_dict(d.pop("brands"))

        share_days = d.pop("share_days")

        own_sender = d.pop("own_sender")

        client_report_allowance = cls(
            held=held,
            unlimited=unlimited,
            clients=clients,
            reports=reports,
            brands=brands,
            share_days=share_days,
            own_sender=own_sender,
        )

        client_report_allowance.additional_properties = d
        return client_report_allowance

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
