from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_notification_channel import SiteNotificationChannel


T = TypeVar("T", bound="SiteNotificationChannelsUpdate")


@_attrs_define
class SiteNotificationChannelsUpdate:
    """
    Attributes:
        channels (list[SiteNotificationChannel]): The COMPLETE set. Anything absent is removed.
        email_muted (bool | Unset): Ask for e-mail to be switched off. Refused `422` unless at least one listed
            destination is a non-e-mail channel that is verified and delivering.
    """

    channels: list[SiteNotificationChannel]
    email_muted: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        channels = []
        for channels_item_data in self.channels:
            channels_item = channels_item_data.to_dict()
            channels.append(channels_item)

        email_muted = self.email_muted

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "channels": channels,
            }
        )
        if email_muted is not UNSET:
            field_dict["email_muted"] = email_muted

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_notification_channel import SiteNotificationChannel  # noqa: PLC0415

        d = dict(src_dict)
        channels = []
        _channels = d.pop("channels")
        for channels_item_data in _channels:
            channels_item = SiteNotificationChannel.from_dict(channels_item_data)

            channels.append(channels_item)

        email_muted = d.pop("email_muted", UNSET)

        site_notification_channels_update = cls(
            channels=channels,
            email_muted=email_muted,
        )

        site_notification_channels_update.additional_properties = d
        return site_notification_channels_update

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
