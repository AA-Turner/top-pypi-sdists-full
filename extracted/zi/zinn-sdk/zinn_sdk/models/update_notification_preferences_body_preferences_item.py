from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="UpdateNotificationPreferencesBodyPreferencesItem")


@_attrs_define
class UpdateNotificationPreferencesBodyPreferencesItem:
    """
    Attributes:
        topic (str):
        enabled (bool):
        channel (str | Unset): Email is the only channel implemented today. Default: 'email'.
    """

    topic: str
    enabled: bool
    channel: str | Unset = "email"
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        topic = self.topic

        enabled = self.enabled

        channel = self.channel

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "topic": topic,
                "enabled": enabled,
            }
        )
        if channel is not UNSET:
            field_dict["channel"] = channel

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        topic = d.pop("topic")

        enabled = d.pop("enabled")

        channel = d.pop("channel", UNSET)

        update_notification_preferences_body_preferences_item = cls(
            topic=topic,
            enabled=enabled,
            channel=channel,
        )

        update_notification_preferences_body_preferences_item.additional_properties = d
        return update_notification_preferences_body_preferences_item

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
