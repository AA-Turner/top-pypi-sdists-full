from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ChatAgentAsk")


@_attrs_define
class ChatAgentAsk:
    """
    Attributes:
        message (str):
        conversation_id (UUID | Unset): Continue an existing thread. Omit to start one.
        locale (str | Unset): The visitor's language. The agent answers in this, not in the site owner's language.
        page_url (str | Unset):
    """

    message: str
    conversation_id: UUID | Unset = UNSET
    locale: str | Unset = UNSET
    page_url: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        message = self.message

        conversation_id: str | Unset = UNSET
        if not isinstance(self.conversation_id, Unset):
            conversation_id = str(self.conversation_id)

        locale = self.locale

        page_url = self.page_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "message": message,
            }
        )
        if conversation_id is not UNSET:
            field_dict["conversation_id"] = conversation_id
        if locale is not UNSET:
            field_dict["locale"] = locale
        if page_url is not UNSET:
            field_dict["page_url"] = page_url

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        message = d.pop("message")

        _conversation_id = d.pop("conversation_id", UNSET)
        conversation_id: UUID | Unset
        if isinstance(_conversation_id, Unset):
            conversation_id = UNSET
        else:
            conversation_id = UUID(_conversation_id)

        locale = d.pop("locale", UNSET)

        page_url = d.pop("page_url", UNSET)

        chat_agent_ask = cls(
            message=message,
            conversation_id=conversation_id,
            locale=locale,
            page_url=page_url,
        )

        chat_agent_ask.additional_properties = d
        return chat_agent_ask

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
