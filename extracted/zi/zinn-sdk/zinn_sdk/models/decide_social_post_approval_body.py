from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.decide_social_post_approval_body_action import DecideSocialPostApprovalBodyAction
from ..types import UNSET, Unset

T = TypeVar("T", bound="DecideSocialPostApprovalBody")


@_attrs_define
class DecideSocialPostApprovalBody:
    """
    Attributes:
        action (DecideSocialPostApprovalBodyAction):
        comment (str | Unset):
    """

    action: DecideSocialPostApprovalBodyAction
    comment: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        action = self.action.value

        comment = self.comment

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "action": action,
            }
        )
        if comment is not UNSET:
            field_dict["comment"] = comment

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        action = DecideSocialPostApprovalBodyAction(d.pop("action"))

        comment = d.pop("comment", UNSET)

        decide_social_post_approval_body = cls(
            action=action,
            comment=comment,
        )

        decide_social_post_approval_body.additional_properties = d
        return decide_social_post_approval_body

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
