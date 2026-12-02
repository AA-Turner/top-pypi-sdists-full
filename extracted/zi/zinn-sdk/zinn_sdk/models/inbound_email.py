from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="InboundEmail")


@_attrs_define
class InboundEmail:
    """One parsed inbound message, as the Email Routing Worker sends it. Deliberately small: every decision — which ticket,
    is the sender known, is this a duplicate — is made by the engine, so the Worker never needs to understand a ticket.

        Attributes:
            from_ (str): The envelope sender. Forgeable, and treated as such — it is checked against the ticket's org and
                the answer becomes a flag, never a permission.
            message_id (str): The message's own `Message-ID`. Stored, and unique, so a redelivery cannot append twice.
            to (str | Unset):
            in_reply_to (str | Unset): Carries the signed ticket token when the customer replied to one of our
                notifications.
            references (str | Unset): The full thread chain. Searched as well as `in_reply_to`, because a reply to the third
                message in a thread puts our id here and not there.
            subject (str | Unset):
            text (str | Unset): The message body. Quoted history is trimmed engine-side and the result is length-bounded.
    """

    from_: str
    message_id: str
    to: str | Unset = UNSET
    in_reply_to: str | Unset = UNSET
    references: str | Unset = UNSET
    subject: str | Unset = UNSET
    text: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from_ = self.from_

        message_id = self.message_id

        to = self.to

        in_reply_to = self.in_reply_to

        references = self.references

        subject = self.subject

        text = self.text

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "from": from_,
                "message_id": message_id,
            }
        )
        if to is not UNSET:
            field_dict["to"] = to
        if in_reply_to is not UNSET:
            field_dict["in_reply_to"] = in_reply_to
        if references is not UNSET:
            field_dict["references"] = references
        if subject is not UNSET:
            field_dict["subject"] = subject
        if text is not UNSET:
            field_dict["text"] = text

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        from_ = d.pop("from")

        message_id = d.pop("message_id")

        to = d.pop("to", UNSET)

        in_reply_to = d.pop("in_reply_to", UNSET)

        references = d.pop("references", UNSET)

        subject = d.pop("subject", UNSET)

        text = d.pop("text", UNSET)

        inbound_email = cls(
            from_=from_,
            message_id=message_id,
            to=to,
            in_reply_to=in_reply_to,
            references=references,
            subject=subject,
            text=text,
        )

        inbound_email.additional_properties = d
        return inbound_email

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
