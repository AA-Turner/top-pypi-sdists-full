from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ListPushDeviceNotificationsResponse200DataItem")


@_attrs_define
class ListPushDeviceNotificationsResponse200DataItem:
    """
    Attributes:
        id (UUID):
        event_type (str):
        subject (str):
        link (str):
        at (datetime.datetime):
    """

    id: UUID
    event_type: str
    subject: str
    link: str
    at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        event_type = self.event_type

        subject = self.subject

        link = self.link

        at = self.at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "event_type": event_type,
                "subject": subject,
                "link": link,
                "at": at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        event_type = d.pop("event_type")

        subject = d.pop("subject")

        link = d.pop("link")

        at = datetime.datetime.fromisoformat(d.pop("at"))

        list_push_device_notifications_response_200_data_item = cls(
            id=id,
            event_type=event_type,
            subject=subject,
            link=link,
            at=at,
        )

        list_push_device_notifications_response_200_data_item.additional_properties = d
        return list_push_device_notifications_response_200_data_item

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
