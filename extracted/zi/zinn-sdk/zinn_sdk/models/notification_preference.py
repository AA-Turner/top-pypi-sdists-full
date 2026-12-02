from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="NotificationPreference")


@_attrs_define
class NotificationPreference:
    """One topic's delivery answer for the calling user in one organization.

    Attributes:
        topic (str): A customer-meaningful group, not an event category and not an event type. Thirty-six templates is
            not a settings screen, and `payment.failed` and `payment_method.added` share a category while being completely
            different to a person.

            A stable key, deliberately: the engine sends no display strings for it, because it has no way to localise them
            and the client already has 37 catalogues.
        channel (str):
        enabled (bool): Your effective answer. Always `true` when `can_opt_out` is false, whatever is stored - so a row
            written before a message became mandatory can never render as "off".
        organization_default (bool): What the organization set for members who have not chosen. Shown so a member can
            see they are overriding it.
        can_opt_out (bool): False when every message in the topic is one we are obliged to send.
        always_sent_count (int): How many messages in this topic are sent whatever the customer chooses. Unlike
            `can_opt_out` this is meaningful for EVERY topic - four of the five carry unavoidable mail - so a screen can
            always say what switching the topic off does not stop.
        always_sent (list[str] | Unset): Those messages by stable id, so a screen can name them rather than only count
            them. The difference between a disclaimer and an answer.
    """

    topic: str
    channel: str
    enabled: bool
    organization_default: bool
    can_opt_out: bool
    always_sent_count: int
    always_sent: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        topic = self.topic

        channel = self.channel

        enabled = self.enabled

        organization_default = self.organization_default

        can_opt_out = self.can_opt_out

        always_sent_count = self.always_sent_count

        always_sent: list[str] | Unset = UNSET
        if not isinstance(self.always_sent, Unset):
            always_sent = self.always_sent

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "topic": topic,
                "channel": channel,
                "enabled": enabled,
                "organization_default": organization_default,
                "can_opt_out": can_opt_out,
                "always_sent_count": always_sent_count,
            }
        )
        if always_sent is not UNSET:
            field_dict["always_sent"] = always_sent

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        topic = d.pop("topic")

        channel = d.pop("channel")

        enabled = d.pop("enabled")

        organization_default = d.pop("organization_default")

        can_opt_out = d.pop("can_opt_out")

        always_sent_count = d.pop("always_sent_count")

        always_sent = cast(list[str], d.pop("always_sent", UNSET))

        notification_preference = cls(
            topic=topic,
            channel=channel,
            enabled=enabled,
            organization_default=organization_default,
            can_opt_out=can_opt_out,
            always_sent_count=always_sent_count,
            always_sent=always_sent,
        )

        notification_preference.additional_properties = d
        return notification_preference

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
