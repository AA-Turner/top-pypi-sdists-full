from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.push_device_platform import PushDevicePlatform
from ..types import UNSET, Unset

T = TypeVar("T", bound="PushDevice")


@_attrs_define
class PushDevice:
    """A phone registered for alerts by the phone app (ADR 0042). The push token itself is never returned.

    Attributes:
        id (UUID):
        connection_id (UUID):
        installation_id (str):
        platform (PushDevicePlatform):
        quiet_enabled (bool):
        quiet_start (int):
        quiet_end (int):
        health (str):
        last_seen_at (datetime.datetime):
        created_at (datetime.datetime):
        device_name (str | Unset):
        os_version (str | Unset):
        app_version (str | Unset):
        locale (str | Unset):
        time_zone (str | Unset):
        last_delivery_at (datetime.datetime | None | Unset):
    """

    id: UUID
    connection_id: UUID
    installation_id: str
    platform: PushDevicePlatform
    quiet_enabled: bool
    quiet_start: int
    quiet_end: int
    health: str
    last_seen_at: datetime.datetime
    created_at: datetime.datetime
    device_name: str | Unset = UNSET
    os_version: str | Unset = UNSET
    app_version: str | Unset = UNSET
    locale: str | Unset = UNSET
    time_zone: str | Unset = UNSET
    last_delivery_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        connection_id = str(self.connection_id)

        installation_id = self.installation_id

        platform = self.platform.value

        quiet_enabled = self.quiet_enabled

        quiet_start = self.quiet_start

        quiet_end = self.quiet_end

        health = self.health

        last_seen_at = self.last_seen_at.isoformat()

        created_at = self.created_at.isoformat()

        device_name = self.device_name

        os_version = self.os_version

        app_version = self.app_version

        locale = self.locale

        time_zone = self.time_zone

        last_delivery_at: None | str | Unset
        if isinstance(self.last_delivery_at, Unset):
            last_delivery_at = UNSET
        elif isinstance(self.last_delivery_at, datetime.datetime):
            last_delivery_at = self.last_delivery_at.isoformat()
        else:
            last_delivery_at = self.last_delivery_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "connection_id": connection_id,
                "installation_id": installation_id,
                "platform": platform,
                "quiet_enabled": quiet_enabled,
                "quiet_start": quiet_start,
                "quiet_end": quiet_end,
                "health": health,
                "last_seen_at": last_seen_at,
                "created_at": created_at,
            }
        )
        if device_name is not UNSET:
            field_dict["device_name"] = device_name
        if os_version is not UNSET:
            field_dict["os_version"] = os_version
        if app_version is not UNSET:
            field_dict["app_version"] = app_version
        if locale is not UNSET:
            field_dict["locale"] = locale
        if time_zone is not UNSET:
            field_dict["time_zone"] = time_zone
        if last_delivery_at is not UNSET:
            field_dict["last_delivery_at"] = last_delivery_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        connection_id = UUID(d.pop("connection_id"))

        installation_id = d.pop("installation_id")

        platform = PushDevicePlatform(d.pop("platform"))

        quiet_enabled = d.pop("quiet_enabled")

        quiet_start = d.pop("quiet_start")

        quiet_end = d.pop("quiet_end")

        health = d.pop("health")

        last_seen_at = datetime.datetime.fromisoformat(d.pop("last_seen_at"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        device_name = d.pop("device_name", UNSET)

        os_version = d.pop("os_version", UNSET)

        app_version = d.pop("app_version", UNSET)

        locale = d.pop("locale", UNSET)

        time_zone = d.pop("time_zone", UNSET)

        def _parse_last_delivery_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_delivery_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_delivery_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_delivery_at = _parse_last_delivery_at(d.pop("last_delivery_at", UNSET))

        push_device = cls(
            id=id,
            connection_id=connection_id,
            installation_id=installation_id,
            platform=platform,
            quiet_enabled=quiet_enabled,
            quiet_start=quiet_start,
            quiet_end=quiet_end,
            health=health,
            last_seen_at=last_seen_at,
            created_at=created_at,
            device_name=device_name,
            os_version=os_version,
            app_version=app_version,
            locale=locale,
            time_zone=time_zone,
            last_delivery_at=last_delivery_at,
        )

        push_device.additional_properties = d
        return push_device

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
