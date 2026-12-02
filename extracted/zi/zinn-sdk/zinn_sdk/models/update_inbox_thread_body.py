from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.update_inbox_thread_body_action import UpdateInboxThreadBodyAction

T = TypeVar("T", bound="UpdateInboxThreadBody")


@_attrs_define
class UpdateInboxThreadBody:
    """
    Attributes:
        action (UpdateInboxThreadBodyAction):
    """

    action: UpdateInboxThreadBodyAction

    def to_dict(self) -> dict[str, Any]:
        action = self.action.value

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "action": action,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        action = UpdateInboxThreadBodyAction(d.pop("action"))

        update_inbox_thread_body = cls(
            action=action,
        )

        return update_inbox_thread_body
