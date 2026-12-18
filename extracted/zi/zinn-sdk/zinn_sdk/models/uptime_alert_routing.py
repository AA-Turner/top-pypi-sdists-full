from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="UptimeAlertRouting")


@_attrs_define
class UptimeAlertRouting:
    """Where this monitor's down and recovery alerts go. An empty `connection_ids` means every notification destination
    routed for the `sites` topic (the behaviour before the setting existed). Destinations are re-checked when an alert
    is sent: one deleted, unverified or muted since is not sent to. `email` false skips the member e-mail (never the in-
    app copy) only while at least one listed destination is healthy; if none is when the alert is sent, the e-mail goes
    out after all.

        Attributes:
            email (bool):
            connection_ids (list[UUID]): Ids from `GET /v1/notification-connections`; empty = every channel.
    """

    email: bool
    connection_ids: list[UUID]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        email = self.email

        connection_ids = []
        for connection_ids_item_data in self.connection_ids:
            connection_ids_item = str(connection_ids_item_data)
            connection_ids.append(connection_ids_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "email": email,
                "connection_ids": connection_ids,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        email = d.pop("email")

        connection_ids = []
        _connection_ids = d.pop("connection_ids")
        for connection_ids_item_data in _connection_ids:
            connection_ids_item = UUID(connection_ids_item_data)

            connection_ids.append(connection_ids_item)

        uptime_alert_routing = cls(
            email=email,
            connection_ids=connection_ids,
        )

        uptime_alert_routing.additional_properties = d
        return uptime_alert_routing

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
