from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="AssistantConversationsDeleted")


@_attrs_define
class AssistantConversationsDeleted:
    """
    Attributes:
        deleted (int): How many of your conversations were deleted.
    """

    deleted: int

    def to_dict(self) -> dict[str, Any]:
        deleted = self.deleted

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "deleted": deleted,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        deleted = d.pop("deleted")

        assistant_conversations_deleted = cls(
            deleted=deleted,
        )

        return assistant_conversations_deleted
