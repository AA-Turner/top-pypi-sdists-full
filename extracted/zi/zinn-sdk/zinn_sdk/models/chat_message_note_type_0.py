from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.chat_message_note_type_0_key import ChatMessageNoteType0Key

if TYPE_CHECKING:
    from ..models.chat_message_note_type_0_params import ChatMessageNoteType0Params


T = TypeVar("T", bound="ChatMessageNoteType0")


@_attrs_define
class ChatMessageNoteType0:
    """For a system line written from the chat catalogue (a hand-over, an operator joining): its key and placeholder
    values, so each operator's dashboard shows it in their own language. `body` holds the same line in the
    conversation's (visitor's) language. Null on every other turn.

        Attributes:
            key (ChatMessageNoteType0Key):
            params (ChatMessageNoteType0Params):
    """

    key: ChatMessageNoteType0Key
    params: ChatMessageNoteType0Params
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key.value

        params = self.params.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "params": params,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.chat_message_note_type_0_params import ChatMessageNoteType0Params  # noqa: PLC0415

        d = dict(src_dict)
        key = ChatMessageNoteType0Key(d.pop("key"))

        params = ChatMessageNoteType0Params.from_dict(d.pop("params"))

        chat_message_note_type_0 = cls(
            key=key,
            params=params,
        )

        chat_message_note_type_0.additional_properties = d
        return chat_message_note_type_0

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
