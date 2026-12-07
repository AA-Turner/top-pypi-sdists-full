from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.event_mode_window_booking_code import EventModeWindowBookingCode
from ..models.event_mode_window_booking_status import EventModeWindowBookingStatus

if TYPE_CHECKING:
    from ..models.event_mode_report import EventModeReport


T = TypeVar("T", bound="EventModeWindowBooking")


@_attrs_define
class EventModeWindowBooking:
    """One event mode window booked for a website.

    Attributes:
        id (UUID):
        code (EventModeWindowBookingCode):
        status (EventModeWindowBookingStatus):
        starts_at (datetime.datetime):
        ends_at (datetime.datetime):
        report (EventModeReport | None):
    """

    id: UUID
    code: EventModeWindowBookingCode
    status: EventModeWindowBookingStatus
    starts_at: datetime.datetime
    ends_at: datetime.datetime
    report: EventModeReport | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.event_mode_report import EventModeReport  # noqa: PLC0415

        id = str(self.id)

        code = self.code.value

        status = self.status.value

        starts_at = self.starts_at.isoformat()

        ends_at = self.ends_at.isoformat()

        report: dict[str, Any] | None
        if isinstance(self.report, EventModeReport):
            report = self.report.to_dict()
        else:
            report = self.report

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "code": code,
                "status": status,
                "starts_at": starts_at,
                "ends_at": ends_at,
                "report": report,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.event_mode_report import EventModeReport  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        code = EventModeWindowBookingCode(d.pop("code"))

        status = EventModeWindowBookingStatus(d.pop("status"))

        starts_at = datetime.datetime.fromisoformat(d.pop("starts_at"))

        ends_at = datetime.datetime.fromisoformat(d.pop("ends_at"))

        def _parse_report(data: object) -> EventModeReport | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                report_type_1 = EventModeReport.from_dict(data)

                return report_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(EventModeReport | None, data)

        report = _parse_report(d.pop("report"))

        event_mode_window_booking = cls(
            id=id,
            code=code,
            status=status,
            starts_at=starts_at,
            ends_at=ends_at,
            report=report,
        )

        event_mode_window_booking.additional_properties = d
        return event_mode_window_booking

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
