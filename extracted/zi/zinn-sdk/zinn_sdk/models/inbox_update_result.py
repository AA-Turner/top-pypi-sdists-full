from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="InboxUpdateResult")


@_attrs_define
class InboxUpdateResult:
    """
    Attributes:
        marked_read (int | Unset):
        archived (int | Unset):
        unread (int | Unset):
        capped (bool | Unset):
    """

    marked_read: int | Unset = UNSET
    archived: int | Unset = UNSET
    unread: int | Unset = UNSET
    capped: bool | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        marked_read = self.marked_read

        archived = self.archived

        unread = self.unread

        capped = self.capped

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if marked_read is not UNSET:
            field_dict["marked_read"] = marked_read
        if archived is not UNSET:
            field_dict["archived"] = archived
        if unread is not UNSET:
            field_dict["unread"] = unread
        if capped is not UNSET:
            field_dict["capped"] = capped

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        marked_read = d.pop("marked_read", UNSET)

        archived = d.pop("archived", UNSET)

        unread = d.pop("unread", UNSET)

        capped = d.pop("capped", UNSET)

        inbox_update_result = cls(
            marked_read=marked_read,
            archived=archived,
            unread=unread,
            capped=capped,
        )

        return inbox_update_result
