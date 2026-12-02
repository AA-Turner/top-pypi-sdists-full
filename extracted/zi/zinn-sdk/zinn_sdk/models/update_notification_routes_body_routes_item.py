from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="UpdateNotificationRoutesBodyRoutesItem")


@_attrs_define
class UpdateNotificationRoutesBodyRoutesItem:
    """
    Attributes:
        connection_id (UUID):
        topic (str): A notification TOPIC (billing, sites, domains, ...) - the unit every template declares. It used to
            be a notification type, an enum no template declares, so no cell could address a message.
        enabled (bool):
    """

    connection_id: UUID
    topic: str
    enabled: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        connection_id = str(self.connection_id)

        topic = self.topic

        enabled = self.enabled

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "connection_id": connection_id,
                "topic": topic,
                "enabled": enabled,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        connection_id = UUID(d.pop("connection_id"))

        topic = d.pop("topic")

        enabled = d.pop("enabled")

        update_notification_routes_body_routes_item = cls(
            connection_id=connection_id,
            topic=topic,
            enabled=enabled,
        )

        update_notification_routes_body_routes_item.additional_properties = d
        return update_notification_routes_body_routes_item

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
