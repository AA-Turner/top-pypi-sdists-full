from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="EmailMarketingConnectSendMailBody")


@_attrs_define
class EmailMarketingConnectSendMailBody:
    """
    Attributes:
        to (str):
        subject (str):
        unsubscribe_url (str): Your app's https preferences or unsubscribe page (sent as List-Unsubscribe).
        postal_address (str): The sender's postal address.
        html (str | Unset): HTML body; html or text (or both) is required.
        text (str | Unset):
        idempotency_key (str | Unset): Required unless the Idempotency-Key header is sent.
        reply_to (str | Unset):
        from_name (str | Unset):
        sender_id (UUID | Unset): A verified sending connection of yours; the newest verified one when absent.
    """

    to: str
    subject: str
    unsubscribe_url: str
    postal_address: str
    html: str | Unset = UNSET
    text: str | Unset = UNSET
    idempotency_key: str | Unset = UNSET
    reply_to: str | Unset = UNSET
    from_name: str | Unset = UNSET
    sender_id: UUID | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        to = self.to

        subject = self.subject

        unsubscribe_url = self.unsubscribe_url

        postal_address = self.postal_address

        html = self.html

        text = self.text

        idempotency_key = self.idempotency_key

        reply_to = self.reply_to

        from_name = self.from_name

        sender_id: str | Unset = UNSET
        if not isinstance(self.sender_id, Unset):
            sender_id = str(self.sender_id)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "to": to,
                "subject": subject,
                "unsubscribe_url": unsubscribe_url,
                "postal_address": postal_address,
            }
        )
        if html is not UNSET:
            field_dict["html"] = html
        if text is not UNSET:
            field_dict["text"] = text
        if idempotency_key is not UNSET:
            field_dict["idempotency_key"] = idempotency_key
        if reply_to is not UNSET:
            field_dict["reply_to"] = reply_to
        if from_name is not UNSET:
            field_dict["from_name"] = from_name
        if sender_id is not UNSET:
            field_dict["sender_id"] = sender_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        to = d.pop("to")

        subject = d.pop("subject")

        unsubscribe_url = d.pop("unsubscribe_url")

        postal_address = d.pop("postal_address")

        html = d.pop("html", UNSET)

        text = d.pop("text", UNSET)

        idempotency_key = d.pop("idempotency_key", UNSET)

        reply_to = d.pop("reply_to", UNSET)

        from_name = d.pop("from_name", UNSET)

        _sender_id = d.pop("sender_id", UNSET)
        sender_id: UUID | Unset
        if isinstance(_sender_id, Unset):
            sender_id = UNSET
        else:
            sender_id = UUID(_sender_id)

        email_marketing_connect_send_mail_body = cls(
            to=to,
            subject=subject,
            unsubscribe_url=unsubscribe_url,
            postal_address=postal_address,
            html=html,
            text=text,
            idempotency_key=idempotency_key,
            reply_to=reply_to,
            from_name=from_name,
            sender_id=sender_id,
        )

        email_marketing_connect_send_mail_body.additional_properties = d
        return email_marketing_connect_send_mail_body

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
