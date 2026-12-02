from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ChatCannedReply")


@_attrs_define
class ChatCannedReply:
    """
    Attributes:
        id (UUID):
        widget_id (None | UUID):
        shortcut (str):
        title (str):
        body (str):
    """

    id: UUID
    widget_id: None | UUID
    shortcut: str
    title: str
    body: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        widget_id: None | str
        if isinstance(self.widget_id, UUID):
            widget_id = str(self.widget_id)
        else:
            widget_id = self.widget_id

        shortcut = self.shortcut

        title = self.title

        body = self.body

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "widget_id": widget_id,
                "shortcut": shortcut,
                "title": title,
                "body": body,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        def _parse_widget_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                widget_id_type_0 = UUID(data)

                return widget_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        widget_id = _parse_widget_id(d.pop("widget_id"))

        shortcut = d.pop("shortcut")

        title = d.pop("title")

        body = d.pop("body")

        chat_canned_reply = cls(
            id=id,
            widget_id=widget_id,
            shortcut=shortcut,
            title=title,
            body=body,
        )

        chat_canned_reply.additional_properties = d
        return chat_canned_reply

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
