from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.social_webhook_event_name import SocialWebhookEventName

T = TypeVar("T", bound="SocialWebhookEndpoint")


@_attrs_define
class SocialWebhookEndpoint:
    """
    Attributes:
        connection_id (UUID):
        label (str):
        target (str): The endpoint's https URL.
        verified (bool): Nothing is sent until a test POST was accepted.
        events (list[SocialWebhookEventName]):
    """

    connection_id: UUID
    label: str
    target: str
    verified: bool
    events: list[SocialWebhookEventName]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        connection_id = str(self.connection_id)

        label = self.label

        target = self.target

        verified = self.verified

        events = []
        for events_item_data in self.events:
            events_item = events_item_data.value
            events.append(events_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "connection_id": connection_id,
                "label": label,
                "target": target,
                "verified": verified,
                "events": events,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        connection_id = UUID(d.pop("connection_id"))

        label = d.pop("label")

        target = d.pop("target")

        verified = d.pop("verified")

        events = []
        _events = d.pop("events")
        for events_item_data in _events:
            events_item = SocialWebhookEventName(events_item_data)

            events.append(events_item)

        social_webhook_endpoint = cls(
            connection_id=connection_id,
            label=label,
            target=target,
            verified=verified,
            events=events,
        )

        social_webhook_endpoint.additional_properties = d
        return social_webhook_endpoint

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
