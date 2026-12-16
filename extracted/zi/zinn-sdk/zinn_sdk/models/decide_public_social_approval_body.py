from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.decide_public_social_approval_body_action import DecidePublicSocialApprovalBodyAction
from ..types import UNSET, Unset

T = TypeVar("T", bound="DecidePublicSocialApprovalBody")


@_attrs_define
class DecidePublicSocialApprovalBody:
    """
    Attributes:
        action (DecidePublicSocialApprovalBodyAction):
        name (str):
        comment (str | Unset):
    """

    action: DecidePublicSocialApprovalBodyAction
    name: str
    comment: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        action = self.action.value

        name = self.name

        comment = self.comment

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "action": action,
                "name": name,
            }
        )
        if comment is not UNSET:
            field_dict["comment"] = comment

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        action = DecidePublicSocialApprovalBodyAction(d.pop("action"))

        name = d.pop("name")

        comment = d.pop("comment", UNSET)

        decide_public_social_approval_body = cls(
            action=action,
            name=name,
            comment=comment,
        )

        decide_public_social_approval_body.additional_properties = d
        return decide_public_social_approval_body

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
