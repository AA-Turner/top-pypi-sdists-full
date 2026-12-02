from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="PublicChatTicketCreate")


@_attrs_define
class PublicChatTicketCreate:
    """
    Attributes:
        email (str):
        message (str):
        name (str | Unset):
        subject (str | Unset):
        turnstile_token (str | Unset):
        deflection_id (None | Unset | UUID): The AI answer shown first (`answerPublicChatTicket`), counted in the
            support stats.
        website (str | Unset): A honeypot. Leave empty; a filled one is accepted and discarded.
    """

    email: str
    message: str
    name: str | Unset = UNSET
    subject: str | Unset = UNSET
    turnstile_token: str | Unset = UNSET
    deflection_id: None | Unset | UUID = UNSET
    website: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        email = self.email

        message = self.message

        name = self.name

        subject = self.subject

        turnstile_token = self.turnstile_token

        deflection_id: None | str | Unset
        if isinstance(self.deflection_id, Unset):
            deflection_id = UNSET
        elif isinstance(self.deflection_id, UUID):
            deflection_id = str(self.deflection_id)
        else:
            deflection_id = self.deflection_id

        website = self.website

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "email": email,
                "message": message,
            }
        )
        if name is not UNSET:
            field_dict["name"] = name
        if subject is not UNSET:
            field_dict["subject"] = subject
        if turnstile_token is not UNSET:
            field_dict["turnstile_token"] = turnstile_token
        if deflection_id is not UNSET:
            field_dict["deflection_id"] = deflection_id
        if website is not UNSET:
            field_dict["website"] = website

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        email = d.pop("email")

        message = d.pop("message")

        name = d.pop("name", UNSET)

        subject = d.pop("subject", UNSET)

        turnstile_token = d.pop("turnstile_token", UNSET)

        def _parse_deflection_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                deflection_id_type_0 = UUID(data)

                return deflection_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        deflection_id = _parse_deflection_id(d.pop("deflection_id", UNSET))

        website = d.pop("website", UNSET)

        public_chat_ticket_create = cls(
            email=email,
            message=message,
            name=name,
            subject=subject,
            turnstile_token=turnstile_token,
            deflection_id=deflection_id,
            website=website,
        )

        public_chat_ticket_create.additional_properties = d
        return public_chat_ticket_create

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
