from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="UptimeHeartbeat")


@_attrs_define
class UptimeHeartbeat:
    """
    Attributes:
        period_seconds (int): How often the job runs (60 to 2678400).
        grace_seconds (int): Extra time allowed before DOWN (60 to 86400).
        last_ping_at (datetime.datetime | None):
        due_at (datetime.datetime | None): When the monitor goes DOWN if no ping arrives (last ping or creation + period
            + grace).
        automatic (bool): True when we set it up for the app's own required task (A265).
        ping_url (str): The URL the job calls (GET or POST) each time it has run. It carries the monitor's secret token:
            shown only in this organisation-scoped API, never on a status page.
    """

    period_seconds: int
    grace_seconds: int
    last_ping_at: datetime.datetime | None
    due_at: datetime.datetime | None
    automatic: bool
    ping_url: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        period_seconds = self.period_seconds

        grace_seconds = self.grace_seconds

        last_ping_at: None | str
        if isinstance(self.last_ping_at, datetime.datetime):
            last_ping_at = self.last_ping_at.isoformat()
        else:
            last_ping_at = self.last_ping_at

        due_at: None | str
        if isinstance(self.due_at, datetime.datetime):
            due_at = self.due_at.isoformat()
        else:
            due_at = self.due_at

        automatic = self.automatic

        ping_url = self.ping_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "period_seconds": period_seconds,
                "grace_seconds": grace_seconds,
                "last_ping_at": last_ping_at,
                "due_at": due_at,
                "automatic": automatic,
                "ping_url": ping_url,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        period_seconds = d.pop("period_seconds")

        grace_seconds = d.pop("grace_seconds")

        def _parse_last_ping_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_ping_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_ping_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_ping_at = _parse_last_ping_at(d.pop("last_ping_at"))

        def _parse_due_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                due_at_type_0 = datetime.datetime.fromisoformat(data)

                return due_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        due_at = _parse_due_at(d.pop("due_at"))

        automatic = d.pop("automatic")

        ping_url = d.pop("ping_url")

        uptime_heartbeat = cls(
            period_seconds=period_seconds,
            grace_seconds=grace_seconds,
            last_ping_at=last_ping_at,
            due_at=due_at,
            automatic=automatic,
            ping_url=ping_url,
        )

        uptime_heartbeat.additional_properties = d
        return uptime_heartbeat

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
