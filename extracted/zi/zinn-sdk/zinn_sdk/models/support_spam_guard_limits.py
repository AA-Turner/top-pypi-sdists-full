from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SupportSpamGuardLimits")


@_attrs_define
class SupportSpamGuardLimits:
    """
    Attributes:
        tickets_per_hour (int):
        messages_per_hour (int):
        max_open_tickets (int):
        replies_before_answer (int):
        sender_messages_per_hour (int):
        auto_messages_per_hour (int):
    """

    tickets_per_hour: int
    messages_per_hour: int
    max_open_tickets: int
    replies_before_answer: int
    sender_messages_per_hour: int
    auto_messages_per_hour: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        tickets_per_hour = self.tickets_per_hour

        messages_per_hour = self.messages_per_hour

        max_open_tickets = self.max_open_tickets

        replies_before_answer = self.replies_before_answer

        sender_messages_per_hour = self.sender_messages_per_hour

        auto_messages_per_hour = self.auto_messages_per_hour

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "tickets_per_hour": tickets_per_hour,
                "messages_per_hour": messages_per_hour,
                "max_open_tickets": max_open_tickets,
                "replies_before_answer": replies_before_answer,
                "sender_messages_per_hour": sender_messages_per_hour,
                "auto_messages_per_hour": auto_messages_per_hour,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        tickets_per_hour = d.pop("tickets_per_hour")

        messages_per_hour = d.pop("messages_per_hour")

        max_open_tickets = d.pop("max_open_tickets")

        replies_before_answer = d.pop("replies_before_answer")

        sender_messages_per_hour = d.pop("sender_messages_per_hour")

        auto_messages_per_hour = d.pop("auto_messages_per_hour")

        support_spam_guard_limits = cls(
            tickets_per_hour=tickets_per_hour,
            messages_per_hour=messages_per_hour,
            max_open_tickets=max_open_tickets,
            replies_before_answer=replies_before_answer,
            sender_messages_per_hour=sender_messages_per_hour,
            auto_messages_per_hour=auto_messages_per_hour,
        )

        support_spam_guard_limits.additional_properties = d
        return support_spam_guard_limits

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
