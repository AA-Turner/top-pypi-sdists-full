from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.social_inbox_item_patch_assignee import SocialInboxItemPatchAssignee
from ..models.social_inbox_item_patch_status import SocialInboxItemPatchStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="SocialInboxItemPatch")


@_attrs_define
class SocialInboxItemPatch:
    """
    Attributes:
        status (SocialInboxItemPatchStatus | Unset):
        assignee (SocialInboxItemPatchAssignee | Unset): "me" takes the item; null unassigns it.
    """

    status: SocialInboxItemPatchStatus | Unset = UNSET
    assignee: SocialInboxItemPatchAssignee | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        status: str | Unset = UNSET
        if not isinstance(self.status, Unset):
            status = self.status.value

        assignee: str | Unset = UNSET
        if not isinstance(self.assignee, Unset):
            assignee = self.assignee.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if status is not UNSET:
            field_dict["status"] = status
        if assignee is not UNSET:
            field_dict["assignee"] = assignee

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _status = d.pop("status", UNSET)
        status: SocialInboxItemPatchStatus | Unset
        if isinstance(_status, Unset):
            status = UNSET
        else:
            status = SocialInboxItemPatchStatus(_status)

        _assignee = d.pop("assignee", UNSET)
        assignee: SocialInboxItemPatchAssignee | Unset
        if isinstance(_assignee, Unset):
            assignee = UNSET
        else:
            assignee = SocialInboxItemPatchAssignee(_assignee)

        social_inbox_item_patch = cls(
            status=status,
            assignee=assignee,
        )

        social_inbox_item_patch.additional_properties = d
        return social_inbox_item_patch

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
