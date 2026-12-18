from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.chat_file_state import ChatFileState

T = TypeVar("T", bound="ChatFile")


@_attrs_define
class ChatFile:
    """
    Attributes:
        id (UUID):
        name (str):
        mime (str):
        size (int):
        state (ChatFileState): `ready` = scanned clean; `checking` = not scanned yet; `held` = the scanner could not
            answer (re-tried for 2 days, never served meanwhile); `refused` = infected, bytes deleted.
        url (str): Signed delivery link, present only when `state` is `ready`; else empty.
    """

    id: UUID
    name: str
    mime: str
    size: int
    state: ChatFileState
    url: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        name = self.name

        mime = self.mime

        size = self.size

        state = self.state.value

        url = self.url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "mime": mime,
                "size": size,
                "state": state,
                "url": url,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        name = d.pop("name")

        mime = d.pop("mime")

        size = d.pop("size")

        state = ChatFileState(d.pop("state"))

        url = d.pop("url")

        chat_file = cls(
            id=id,
            name=name,
            mime=mime,
            size=size,
            state=state,
            url=url,
        )

        chat_file.additional_properties = d
        return chat_file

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
