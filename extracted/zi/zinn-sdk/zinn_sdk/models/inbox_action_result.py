from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="InboxActionResult")


@_attrs_define
class InboxActionResult:
    """
    Attributes:
        changed (int):
        acted_at (datetime.datetime):
        unread (int):
        capped (bool):
    """

    changed: int
    acted_at: datetime.datetime
    unread: int
    capped: bool

    def to_dict(self) -> dict[str, Any]:
        changed = self.changed

        acted_at = self.acted_at.isoformat()

        unread = self.unread

        capped = self.capped

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "changed": changed,
                "acted_at": acted_at,
                "unread": unread,
                "capped": capped,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        changed = d.pop("changed")

        acted_at = datetime.datetime.fromisoformat(d.pop("acted_at"))

        unread = d.pop("unread")

        capped = d.pop("capped")

        inbox_action_result = cls(
            changed=changed,
            acted_at=acted_at,
            unread=unread,
            capped=capped,
        )

        return inbox_action_result
