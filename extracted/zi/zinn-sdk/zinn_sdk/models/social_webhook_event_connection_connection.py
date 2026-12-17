from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.social_webhook_event_connection_connection_status import SocialWebhookEventConnectionConnectionStatus

T = TypeVar("T", bound="SocialWebhookEventConnectionConnection")


@_attrs_define
class SocialWebhookEventConnectionConnection:
    """
    Attributes:
        id (UUID):
        channel (str):
        label (str):
        status (SocialWebhookEventConnectionConnectionStatus):
    """

    id: UUID
    channel: str
    label: str
    status: SocialWebhookEventConnectionConnectionStatus
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        channel = self.channel

        label = self.label

        status = self.status.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "channel": channel,
                "label": label,
                "status": status,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        channel = d.pop("channel")

        label = d.pop("label")

        status = SocialWebhookEventConnectionConnectionStatus(d.pop("status"))

        social_webhook_event_connection_connection = cls(
            id=id,
            channel=channel,
            label=label,
            status=status,
        )

        social_webhook_event_connection_connection.additional_properties = d
        return social_webhook_event_connection_connection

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
