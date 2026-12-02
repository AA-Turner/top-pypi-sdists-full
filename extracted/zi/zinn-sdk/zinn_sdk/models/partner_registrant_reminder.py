from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.partner_registrant_reminder_channel import PartnerRegistrantReminderChannel
from ..types import UNSET, Unset

T = TypeVar("T", bound="PartnerRegistrantReminder")


@_attrs_define
class PartnerRegistrantReminder:
    """
    Attributes:
        registrant_email (str):
        deadline_at (datetime.datetime): The `deadline_at` of the `domain.registrant_email_flagged` event.
        stage (str): Your own name for this step of your reminder ladder, e.g. `notice`, `72h`.
        sent_at (datetime.datetime):
        channel (PartnerRegistrantReminderChannel | Unset):  Default: PartnerRegistrantReminderChannel.EMAIL.
    """

    registrant_email: str
    deadline_at: datetime.datetime
    stage: str
    sent_at: datetime.datetime
    channel: PartnerRegistrantReminderChannel | Unset = PartnerRegistrantReminderChannel.EMAIL
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        registrant_email = self.registrant_email

        deadline_at = self.deadline_at.isoformat()

        stage = self.stage

        sent_at = self.sent_at.isoformat()

        channel: str | Unset = UNSET
        if not isinstance(self.channel, Unset):
            channel = self.channel.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "registrant_email": registrant_email,
                "deadline_at": deadline_at,
                "stage": stage,
                "sent_at": sent_at,
            }
        )
        if channel is not UNSET:
            field_dict["channel"] = channel

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        registrant_email = d.pop("registrant_email")

        deadline_at = datetime.datetime.fromisoformat(d.pop("deadline_at"))

        stage = d.pop("stage")

        sent_at = datetime.datetime.fromisoformat(d.pop("sent_at"))

        _channel = d.pop("channel", UNSET)
        channel: PartnerRegistrantReminderChannel | Unset
        if isinstance(_channel, Unset):
            channel = UNSET
        else:
            channel = PartnerRegistrantReminderChannel(_channel)

        partner_registrant_reminder = cls(
            registrant_email=registrant_email,
            deadline_at=deadline_at,
            stage=stage,
            sent_at=sent_at,
            channel=channel,
        )

        partner_registrant_reminder.additional_properties = d
        return partner_registrant_reminder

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
