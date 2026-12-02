from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="MailRecipientTop")


@_attrs_define
class MailRecipientTop:
    """
    Attributes:
        recipient (str):
        messages_24h (int):
        refused_24h (int):
        sites_24h (int):
        freemail (bool):
    """

    recipient: str
    messages_24h: int
    refused_24h: int
    sites_24h: int
    freemail: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        recipient = self.recipient

        messages_24h = self.messages_24h

        refused_24h = self.refused_24h

        sites_24h = self.sites_24h

        freemail = self.freemail

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "recipient": recipient,
                "messages_24h": messages_24h,
                "refused_24h": refused_24h,
                "sites_24h": sites_24h,
                "freemail": freemail,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        recipient = d.pop("recipient")

        messages_24h = d.pop("messages_24h")

        refused_24h = d.pop("refused_24h")

        sites_24h = d.pop("sites_24h")

        freemail = d.pop("freemail")

        mail_recipient_top = cls(
            recipient=recipient,
            messages_24h=messages_24h,
            refused_24h=refused_24h,
            sites_24h=sites_24h,
            freemail=freemail,
        )

        mail_recipient_top.additional_properties = d
        return mail_recipient_top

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
