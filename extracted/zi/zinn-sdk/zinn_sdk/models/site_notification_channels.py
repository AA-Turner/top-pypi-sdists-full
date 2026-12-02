from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_notification_channels_email_reason import SiteNotificationChannelsEmailReason
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_notification_channel import SiteNotificationChannel


T = TypeVar("T", bound="SiteNotificationChannels")


@_attrs_define
class SiteNotificationChannels:
    """A site's routing, and the LIVE e-mail decision rather than the stored wish.

    Attributes:
        site_id (UUID):
        channels (list[SiteNotificationChannel]):
        email_muted (bool): What the customer ASKED for. Not necessarily what is happening.
        email_active (bool): Whether e-mail is actually being sent right now. Computed at send time from the live health
            of the other channels, never read from a stored flag.
        email_reason (SiteNotificationChannelsEmailReason): Why. `not_muted` - the customer never turned it off. `muted`
            - off, as asked, with a healthy alternative. `alternatives_failing` - back ON because their other channels have
            stopped delivering. `no_alternative` - back ON because nothing else is connected. `unreadable` - back ON because
            we could not determine the answer, which fails open deliberately: a duplicate is an annoyance, silence is not.
        healthy_alternatives (int | Unset): How many non-e-mail destinations this site routes to are delivering.
        overriding_choice (bool | Unset): True when e-mail is being sent DESPITE the customer having muted it. This is
            the state a screen must explain, or the toggle appears broken.
    """

    site_id: UUID
    channels: list[SiteNotificationChannel]
    email_muted: bool
    email_active: bool
    email_reason: SiteNotificationChannelsEmailReason
    healthy_alternatives: int | Unset = UNSET
    overriding_choice: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        channels = []
        for channels_item_data in self.channels:
            channels_item = channels_item_data.to_dict()
            channels.append(channels_item)

        email_muted = self.email_muted

        email_active = self.email_active

        email_reason = self.email_reason.value

        healthy_alternatives = self.healthy_alternatives

        overriding_choice = self.overriding_choice

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "channels": channels,
                "email_muted": email_muted,
                "email_active": email_active,
                "email_reason": email_reason,
            }
        )
        if healthy_alternatives is not UNSET:
            field_dict["healthy_alternatives"] = healthy_alternatives
        if overriding_choice is not UNSET:
            field_dict["overriding_choice"] = overriding_choice

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_notification_channel import SiteNotificationChannel  # noqa: PLC0415

        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        channels = []
        _channels = d.pop("channels")
        for channels_item_data in _channels:
            channels_item = SiteNotificationChannel.from_dict(channels_item_data)

            channels.append(channels_item)

        email_muted = d.pop("email_muted")

        email_active = d.pop("email_active")

        email_reason = SiteNotificationChannelsEmailReason(d.pop("email_reason"))

        healthy_alternatives = d.pop("healthy_alternatives", UNSET)

        overriding_choice = d.pop("overriding_choice", UNSET)

        site_notification_channels = cls(
            site_id=site_id,
            channels=channels,
            email_muted=email_muted,
            email_active=email_active,
            email_reason=email_reason,
            healthy_alternatives=healthy_alternatives,
            overriding_choice=overriding_choice,
        )

        site_notification_channels.additional_properties = d
        return site_notification_channels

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
