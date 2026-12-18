from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="PublicChatMessageCreate")


@_attrs_define
class PublicChatMessageCreate:
    """
    Attributes:
        message (str):
        page_url (str | Unset):
        page_title (str | Unset):
        referrer (str | Unset):
        locale (str | Unset):
        currency (str | Unset): Optional ISO-4217 code of the currency the page shows the visitor (its currency
            switcher, else the measured country). Our own sites' chat quotes prices in it; omitted or malformed, the
            locale's default currency is used. Every message may carry it, so a switch mid-chat is followed. A display hint,
            never a charge.
        name (str | Unset):
        email (str | Unset):
        relay (bool | Unset): First message only. Sent by the Zinn® Chat WordPress plugin's local mode when it opens a
            conversation only to carry a visitor's files: the message is a note for staff, so the assistant does not answer
            it and it is not translated. Omitted or false, nothing changes.
        attr (str | Unset): First message only: the `zinn_attr` cookie (`k=v&k=v`) or the page's query string. Only
            allow-listed campaign keys are kept (the utm_ keys, gclid, ...); shown to staff only.
    """

    message: str
    page_url: str | Unset = UNSET
    page_title: str | Unset = UNSET
    referrer: str | Unset = UNSET
    locale: str | Unset = UNSET
    currency: str | Unset = UNSET
    name: str | Unset = UNSET
    email: str | Unset = UNSET
    relay: bool | Unset = UNSET
    attr: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        message = self.message

        page_url = self.page_url

        page_title = self.page_title

        referrer = self.referrer

        locale = self.locale

        currency = self.currency

        name = self.name

        email = self.email

        relay = self.relay

        attr = self.attr

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "message": message,
            }
        )
        if page_url is not UNSET:
            field_dict["page_url"] = page_url
        if page_title is not UNSET:
            field_dict["page_title"] = page_title
        if referrer is not UNSET:
            field_dict["referrer"] = referrer
        if locale is not UNSET:
            field_dict["locale"] = locale
        if currency is not UNSET:
            field_dict["currency"] = currency
        if name is not UNSET:
            field_dict["name"] = name
        if email is not UNSET:
            field_dict["email"] = email
        if relay is not UNSET:
            field_dict["relay"] = relay
        if attr is not UNSET:
            field_dict["attr"] = attr

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        message = d.pop("message")

        page_url = d.pop("page_url", UNSET)

        page_title = d.pop("page_title", UNSET)

        referrer = d.pop("referrer", UNSET)

        locale = d.pop("locale", UNSET)

        currency = d.pop("currency", UNSET)

        name = d.pop("name", UNSET)

        email = d.pop("email", UNSET)

        relay = d.pop("relay", UNSET)

        attr = d.pop("attr", UNSET)

        public_chat_message_create = cls(
            message=message,
            page_url=page_url,
            page_title=page_title,
            referrer=referrer,
            locale=locale,
            currency=currency,
            name=name,
            email=email,
            relay=relay,
            attr=attr,
        )

        public_chat_message_create.additional_properties = d
        return public_chat_message_create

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
