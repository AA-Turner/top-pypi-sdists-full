from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.report_schedule_cadence import ReportScheduleCadence

T = TypeVar("T", bound="ReportSchedule")


@_attrs_define
class ReportSchedule:
    """
    Attributes:
        id (UUID):
        email (str):
        cadence (ReportScheduleCadence):
        locale (str):
        active (bool):
        next_send_on (datetime.date):
        last_sent_on (datetime.date | None):
        sends_count (int):
    """

    id: UUID
    email: str
    cadence: ReportScheduleCadence
    locale: str
    active: bool
    next_send_on: datetime.date
    last_sent_on: datetime.date | None
    sends_count: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        email = self.email

        cadence = self.cadence.value

        locale = self.locale

        active = self.active

        next_send_on = self.next_send_on.isoformat()

        last_sent_on: None | str
        if isinstance(self.last_sent_on, datetime.date):
            last_sent_on = self.last_sent_on.isoformat()
        else:
            last_sent_on = self.last_sent_on

        sends_count = self.sends_count

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "email": email,
                "cadence": cadence,
                "locale": locale,
                "active": active,
                "next_send_on": next_send_on,
                "last_sent_on": last_sent_on,
                "sends_count": sends_count,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        email = d.pop("email")

        cadence = ReportScheduleCadence(d.pop("cadence"))

        locale = d.pop("locale")

        active = d.pop("active")

        next_send_on = datetime.date.fromisoformat(d.pop("next_send_on"))

        def _parse_last_sent_on(data: object) -> datetime.date | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_sent_on_type_0 = datetime.date.fromisoformat(data)

                return last_sent_on_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None, data)

        last_sent_on = _parse_last_sent_on(d.pop("last_sent_on"))

        sends_count = d.pop("sends_count")

        report_schedule = cls(
            id=id,
            email=email,
            cadence=cadence,
            locale=locale,
            active=active,
            next_send_on=next_send_on,
            last_sent_on=last_sent_on,
            sends_count=sends_count,
        )

        report_schedule.additional_properties = d
        return report_schedule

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
