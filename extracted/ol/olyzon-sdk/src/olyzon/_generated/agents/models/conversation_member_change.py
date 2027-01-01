from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.conversation_member_level import ConversationMemberLevel
from ..types import UNSET, Unset

T = TypeVar("T", bound="ConversationMemberChange")


@_attrs_define
class ConversationMemberChange:
    """A membership to create or change.

    Attributes:
        level (ConversationMemberLevel): What a member may do in a conversation: `read`, the only level today.
    """

    level: ConversationMemberLevel
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        level = self.level.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "level": level,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        level = ConversationMemberLevel(d.pop("level"))

        conversation_member_change = cls(
            level=level,
        )

        conversation_member_change.additional_properties = d
        return conversation_member_change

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
