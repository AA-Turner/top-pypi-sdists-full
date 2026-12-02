from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ChatCannedReplyCreate")


@_attrs_define
class ChatCannedReplyCreate:
    """
    Attributes:
        shortcut (str):
        body (str):
        org_id (UUID | Unset):
        widget_id (UUID | Unset):
        title (str | Unset):
    """

    shortcut: str
    body: str
    org_id: UUID | Unset = UNSET
    widget_id: UUID | Unset = UNSET
    title: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        shortcut = self.shortcut

        body = self.body

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        widget_id: str | Unset = UNSET
        if not isinstance(self.widget_id, Unset):
            widget_id = str(self.widget_id)

        title = self.title

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "shortcut": shortcut,
                "body": body,
            }
        )
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if widget_id is not UNSET:
            field_dict["widget_id"] = widget_id
        if title is not UNSET:
            field_dict["title"] = title

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        shortcut = d.pop("shortcut")

        body = d.pop("body")

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        _widget_id = d.pop("widget_id", UNSET)
        widget_id: UUID | Unset
        if isinstance(_widget_id, Unset):
            widget_id = UNSET
        else:
            widget_id = UUID(_widget_id)

        title = d.pop("title", UNSET)

        chat_canned_reply_create = cls(
            shortcut=shortcut,
            body=body,
            org_id=org_id,
            widget_id=widget_id,
            title=title,
        )

        chat_canned_reply_create.additional_properties = d
        return chat_canned_reply_create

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
