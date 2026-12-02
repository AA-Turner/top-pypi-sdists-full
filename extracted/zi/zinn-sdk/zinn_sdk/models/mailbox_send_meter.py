from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="MailboxSendMeter")


@_attrs_define
class MailboxSendMeter:
    """
    Attributes:
        mailbox_id (UUID):
        address (str):
        sent_this_hour (int):
        at_limit (bool): True at or above `mailbox_hourly_limit`; the relay defers more until the hour rolls on.
        suspended (bool): Sending was stopped by us after a spraying pattern; support lifts it once the password is
            changed.
    """

    mailbox_id: UUID
    address: str
    sent_this_hour: int
    at_limit: bool
    suspended: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        mailbox_id = str(self.mailbox_id)

        address = self.address

        sent_this_hour = self.sent_this_hour

        at_limit = self.at_limit

        suspended = self.suspended

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "mailbox_id": mailbox_id,
                "address": address,
                "sent_this_hour": sent_this_hour,
                "at_limit": at_limit,
                "suspended": suspended,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        mailbox_id = UUID(d.pop("mailbox_id"))

        address = d.pop("address")

        sent_this_hour = d.pop("sent_this_hour")

        at_limit = d.pop("at_limit")

        suspended = d.pop("suspended")

        mailbox_send_meter = cls(
            mailbox_id=mailbox_id,
            address=address,
            sent_this_hour=sent_this_hour,
            at_limit=at_limit,
            suspended=suspended,
        )

        mailbox_send_meter.additional_properties = d
        return mailbox_send_meter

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
