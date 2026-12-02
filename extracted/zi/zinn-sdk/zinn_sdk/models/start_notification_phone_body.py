from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.start_notification_phone_body_channels_item import StartNotificationPhoneBodyChannelsItem
from ..types import UNSET, Unset

T = TypeVar("T", bound="StartNotificationPhoneBody")


@_attrs_define
class StartNotificationPhoneBody:
    """
    Attributes:
        phone (str): The mobile number in international form, e.g. +447700900123.
        channels (list[StartNotificationPhoneBodyChannelsItem]):
        consent (bool): The consent tick. Must be true.
        locale (str | Unset):
    """

    phone: str
    channels: list[StartNotificationPhoneBodyChannelsItem]
    consent: bool
    locale: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        phone = self.phone

        channels = []
        for channels_item_data in self.channels:
            channels_item = channels_item_data.value
            channels.append(channels_item)

        consent = self.consent

        locale = self.locale

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "phone": phone,
                "channels": channels,
                "consent": consent,
            }
        )
        if locale is not UNSET:
            field_dict["locale"] = locale

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        phone = d.pop("phone")

        channels = []
        _channels = d.pop("channels")
        for channels_item_data in _channels:
            channels_item = StartNotificationPhoneBodyChannelsItem(channels_item_data)

            channels.append(channels_item)

        consent = d.pop("consent")

        locale = d.pop("locale", UNSET)

        start_notification_phone_body = cls(
            phone=phone,
            channels=channels,
            consent=consent,
            locale=locale,
        )

        start_notification_phone_body.additional_properties = d
        return start_notification_phone_body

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
