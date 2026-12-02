from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteNotificationChannel")


@_attrs_define
class SiteNotificationChannel:
    """
    Attributes:
        connection_id (UUID): A destination from `/v1/notification-connections`. Org-level destinations are addressable
            by any member; a personal one only by the person who created it.
        id (UUID | Unset):
        topic (str | Unset): Restrict this route to one topic. Empty means every topic - one column with one meaning,
            rather than a null-versus-"all" pair a routing table can disagree about.
        enabled (bool | Unset):  Default: True.
    """

    connection_id: UUID
    id: UUID | Unset = UNSET
    topic: str | Unset = UNSET
    enabled: bool | Unset = True
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        connection_id = str(self.connection_id)

        id: str | Unset = UNSET
        if not isinstance(self.id, Unset):
            id = str(self.id)

        topic = self.topic

        enabled = self.enabled

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "connection_id": connection_id,
            }
        )
        if id is not UNSET:
            field_dict["id"] = id
        if topic is not UNSET:
            field_dict["topic"] = topic
        if enabled is not UNSET:
            field_dict["enabled"] = enabled

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        connection_id = UUID(d.pop("connection_id"))

        _id = d.pop("id", UNSET)
        id: UUID | Unset
        if isinstance(_id, Unset):
            id = UNSET
        else:
            id = UUID(_id)

        topic = d.pop("topic", UNSET)

        enabled = d.pop("enabled", UNSET)

        site_notification_channel = cls(
            connection_id=connection_id,
            id=id,
            topic=topic,
            enabled=enabled,
        )

        site_notification_channel.additional_properties = d
        return site_notification_channel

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
