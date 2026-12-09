from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="UptimeEscalation")


@_attrs_define
class UptimeEscalation:
    """ANS-123 slice 4 (owner Q115): when an outage on this monitor has lasted `after_minutes`, the listed notification
    destinations are told ONCE, on top of the ordinary down alert. Destinations are re-checked when it is sent: one
    deleted, unverified or muted for the `sites` topic since is not sent to.

        Attributes:
            after_minutes (int):
            connection_ids (list[UUID]): Ids from `GET /v1/notification-connections`.
            locale (str | Unset): The language org-level destinations are written in (a personal destination uses its
                owner's own language). The dashboard sends its current language.
    """

    after_minutes: int
    connection_ids: list[UUID]
    locale: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        after_minutes = self.after_minutes

        connection_ids = []
        for connection_ids_item_data in self.connection_ids:
            connection_ids_item = str(connection_ids_item_data)
            connection_ids.append(connection_ids_item)

        locale = self.locale

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "after_minutes": after_minutes,
                "connection_ids": connection_ids,
            }
        )
        if locale is not UNSET:
            field_dict["locale"] = locale

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        after_minutes = d.pop("after_minutes")

        connection_ids = []
        _connection_ids = d.pop("connection_ids")
        for connection_ids_item_data in _connection_ids:
            connection_ids_item = UUID(connection_ids_item_data)

            connection_ids.append(connection_ids_item)

        locale = d.pop("locale", UNSET)

        uptime_escalation = cls(
            after_minutes=after_minutes,
            connection_ids=connection_ids,
            locale=locale,
        )

        uptime_escalation.additional_properties = d
        return uptime_escalation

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
