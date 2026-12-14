from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.social_report_schedule_cadence import SocialReportScheduleCadence

T = TypeVar("T", bound="SocialReportSchedule")


@_attrs_define
class SocialReportSchedule:
    """
    Attributes:
        id (UUID):
        org_id (UUID):
        cadence (SocialReportScheduleCadence):
        window_days (int): 7 for weekly, 30 for monthly.
        recipients (list[str]):
        locale (str):
        enabled (bool):
        next_run_at (datetime.datetime | None):
        last_sent_at (datetime.datetime | None):
        last_error (str): Empty, or notInGoodStanding, mailRefused, renderFailed.
    """

    id: UUID
    org_id: UUID
    cadence: SocialReportScheduleCadence
    window_days: int
    recipients: list[str]
    locale: str
    enabled: bool
    next_run_at: datetime.datetime | None
    last_sent_at: datetime.datetime | None
    last_error: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        org_id = str(self.org_id)

        cadence = self.cadence.value

        window_days = self.window_days

        recipients = self.recipients

        locale = self.locale

        enabled = self.enabled

        next_run_at: None | str
        if isinstance(self.next_run_at, datetime.datetime):
            next_run_at = self.next_run_at.isoformat()
        else:
            next_run_at = self.next_run_at

        last_sent_at: None | str
        if isinstance(self.last_sent_at, datetime.datetime):
            last_sent_at = self.last_sent_at.isoformat()
        else:
            last_sent_at = self.last_sent_at

        last_error = self.last_error

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "cadence": cadence,
                "window_days": window_days,
                "recipients": recipients,
                "locale": locale,
                "enabled": enabled,
                "next_run_at": next_run_at,
                "last_sent_at": last_sent_at,
                "last_error": last_error,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        cadence = SocialReportScheduleCadence(d.pop("cadence"))

        window_days = d.pop("window_days")

        recipients = cast(list[str], d.pop("recipients"))

        locale = d.pop("locale")

        enabled = d.pop("enabled")

        def _parse_next_run_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                next_run_at_type_0 = datetime.datetime.fromisoformat(data)

                return next_run_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        next_run_at = _parse_next_run_at(d.pop("next_run_at"))

        def _parse_last_sent_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_sent_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_sent_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_sent_at = _parse_last_sent_at(d.pop("last_sent_at"))

        last_error = d.pop("last_error")

        social_report_schedule = cls(
            id=id,
            org_id=org_id,
            cadence=cadence,
            window_days=window_days,
            recipients=recipients,
            locale=locale,
            enabled=enabled,
            next_run_at=next_run_at,
            last_sent_at=last_sent_at,
            last_error=last_error,
        )

        social_report_schedule.additional_properties = d
        return social_report_schedule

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
