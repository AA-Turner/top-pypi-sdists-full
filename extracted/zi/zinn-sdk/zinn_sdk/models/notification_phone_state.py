from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.notification_phone_state_availability import NotificationPhoneStateAvailability
    from ..models.notification_phone_state_channels_item import NotificationPhoneStateChannelsItem
    from ..models.notification_phone_state_event_groups import NotificationPhoneStateEventGroups
    from ..models.notification_phone_state_events_by_topic import NotificationPhoneStateEventsByTopic


T = TypeVar("T", bound="NotificationPhoneState")


@_attrs_define
class NotificationPhoneState:
    """
    Attributes:
        availability (NotificationPhoneStateAvailability):
        channels (list[NotificationPhoneStateChannelsItem]):
        consent_text_version (str):
        events_by_topic (NotificationPhoneStateEventsByTopic):
        event_groups (NotificationPhoneStateEventGroups):
    """

    availability: NotificationPhoneStateAvailability
    channels: list[NotificationPhoneStateChannelsItem]
    consent_text_version: str
    events_by_topic: NotificationPhoneStateEventsByTopic
    event_groups: NotificationPhoneStateEventGroups
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        availability = self.availability.to_dict()

        channels = []
        for channels_item_data in self.channels:
            channels_item = channels_item_data.to_dict()
            channels.append(channels_item)

        consent_text_version = self.consent_text_version

        events_by_topic = self.events_by_topic.to_dict()

        event_groups = self.event_groups.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "availability": availability,
                "channels": channels,
                "consent_text_version": consent_text_version,
                "events_by_topic": events_by_topic,
                "event_groups": event_groups,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.notification_phone_state_availability import NotificationPhoneStateAvailability  # noqa: PLC0415
        from ..models.notification_phone_state_channels_item import NotificationPhoneStateChannelsItem  # noqa: PLC0415
        from ..models.notification_phone_state_event_groups import NotificationPhoneStateEventGroups  # noqa: PLC0415
        from ..models.notification_phone_state_events_by_topic import NotificationPhoneStateEventsByTopic  # noqa: PLC0415

        d = dict(src_dict)
        availability = NotificationPhoneStateAvailability.from_dict(d.pop("availability"))

        channels = []
        _channels = d.pop("channels")
        for channels_item_data in _channels:
            channels_item = NotificationPhoneStateChannelsItem.from_dict(channels_item_data)

            channels.append(channels_item)

        consent_text_version = d.pop("consent_text_version")

        events_by_topic = NotificationPhoneStateEventsByTopic.from_dict(d.pop("events_by_topic"))

        event_groups = NotificationPhoneStateEventGroups.from_dict(d.pop("event_groups"))

        notification_phone_state = cls(
            availability=availability,
            channels=channels,
            consent_text_version=consent_text_version,
            events_by_topic=events_by_topic,
            event_groups=event_groups,
        )

        notification_phone_state.additional_properties = d
        return notification_phone_state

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
