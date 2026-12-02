from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="InboxUnread")


@_attrs_define
class InboxUnread:
    """⛔ `capped` is not decoration. A bare number that silently stops at the cap lies at exactly the moment it matters
    most; the client renders "9+" from this flag rather than inferring it from the value.

        Attributes:
            unread (int):
            capped (bool):
    """

    unread: int
    capped: bool

    def to_dict(self) -> dict[str, Any]:
        unread = self.unread

        capped = self.capped

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "unread": unread,
                "capped": capped,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        unread = d.pop("unread")

        capped = d.pop("capped")

        inbox_unread = cls(
            unread=unread,
            capped=capped,
        )

        return inbox_unread
