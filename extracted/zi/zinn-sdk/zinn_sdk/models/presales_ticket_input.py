from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="PresalesTicketInput")


@_attrs_define
class PresalesTicketInput:
    """
    Attributes:
        email (str): Where the answer is sent.
        question (str):
        name (str | Unset):
        source_page (str | Unset): The site path the question was asked from (e.g. `/en/hosting`). Anything not starting
            `/` is dropped.
        locale (str | Unset): The asker's language; the answer is written in it.
        turnstile_token (str | Unset): The Cloudflare Turnstile token.
        website (str | Unset): Honeypot. Leave empty.
    """

    email: str
    question: str
    name: str | Unset = UNSET
    source_page: str | Unset = UNSET
    locale: str | Unset = UNSET
    turnstile_token: str | Unset = UNSET
    website: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        email = self.email

        question = self.question

        name = self.name

        source_page = self.source_page

        locale = self.locale

        turnstile_token = self.turnstile_token

        website = self.website

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "email": email,
                "question": question,
            }
        )
        if name is not UNSET:
            field_dict["name"] = name
        if source_page is not UNSET:
            field_dict["source_page"] = source_page
        if locale is not UNSET:
            field_dict["locale"] = locale
        if turnstile_token is not UNSET:
            field_dict["turnstile_token"] = turnstile_token
        if website is not UNSET:
            field_dict["website"] = website

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        email = d.pop("email")

        question = d.pop("question")

        name = d.pop("name", UNSET)

        source_page = d.pop("source_page", UNSET)

        locale = d.pop("locale", UNSET)

        turnstile_token = d.pop("turnstile_token", UNSET)

        website = d.pop("website", UNSET)

        presales_ticket_input = cls(
            email=email,
            question=question,
            name=name,
            source_page=source_page,
            locale=locale,
            turnstile_token=turnstile_token,
            website=website,
        )

        presales_ticket_input.additional_properties = d
        return presales_ticket_input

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
