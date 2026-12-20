from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="UptimeMonitorDomainExpiryType0")


@_attrs_define
class UptimeMonitorDomainExpiryType0:
    """The monitored address's registrable domain and whether this organisation watches it on the domain watchlist
    (`/v1/domain-watches`), which reads the expiry date and sends the expiry reminders. Null for a heartbeat or a bare
    IP address. To start watching, `POST /v1/domain-watches` with `fqdn` = `name`.

        Attributes:
            name (str): The registrable domain, for example example.co.uk.
            watched (bool):
            watch_id (None | UUID):
            expires_at (datetime.datetime | None): Null when not watched, or watched but not read yet.
    """

    name: str
    watched: bool
    watch_id: None | UUID
    expires_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        watched = self.watched

        watch_id: None | str
        if isinstance(self.watch_id, UUID):
            watch_id = str(self.watch_id)
        else:
            watch_id = self.watch_id

        expires_at: None | str
        if isinstance(self.expires_at, datetime.datetime):
            expires_at = self.expires_at.isoformat()
        else:
            expires_at = self.expires_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "watched": watched,
                "watch_id": watch_id,
                "expires_at": expires_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        watched = d.pop("watched")

        def _parse_watch_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                watch_id_type_0 = UUID(data)

                return watch_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        watch_id = _parse_watch_id(d.pop("watch_id"))

        def _parse_expires_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                expires_at_type_0 = datetime.datetime.fromisoformat(data)

                return expires_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        expires_at = _parse_expires_at(d.pop("expires_at"))

        uptime_monitor_domain_expiry_type_0 = cls(
            name=name,
            watched=watched,
            watch_id=watch_id,
            expires_at=expires_at,
        )

        uptime_monitor_domain_expiry_type_0.additional_properties = d
        return uptime_monitor_domain_expiry_type_0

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
