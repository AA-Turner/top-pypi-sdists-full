from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.social_approval_post_history_item_action import SocialApprovalPostHistoryItemAction
from ..types import UNSET, Unset

T = TypeVar("T", bound="SocialApprovalPostHistoryItem")


@_attrs_define
class SocialApprovalPostHistoryItem:
    """
    Attributes:
        action (SocialApprovalPostHistoryItemAction):
        by (str): user, apikey, system (an edit) or client; on the client page team or client.
        at (datetime.datetime):
        name (str | Unset):
        comment (str | Unset):
    """

    action: SocialApprovalPostHistoryItemAction
    by: str
    at: datetime.datetime
    name: str | Unset = UNSET
    comment: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        action = self.action.value

        by = self.by

        at = self.at.isoformat()

        name = self.name

        comment = self.comment

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "action": action,
                "by": by,
                "at": at,
            }
        )
        if name is not UNSET:
            field_dict["name"] = name
        if comment is not UNSET:
            field_dict["comment"] = comment

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        action = SocialApprovalPostHistoryItemAction(d.pop("action"))

        by = d.pop("by")

        at = datetime.datetime.fromisoformat(d.pop("at"))

        name = d.pop("name", UNSET)

        comment = d.pop("comment", UNSET)

        social_approval_post_history_item = cls(
            action=action,
            by=by,
            at=at,
            name=name,
            comment=comment,
        )

        social_approval_post_history_item.additional_properties = d
        return social_approval_post_history_item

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
