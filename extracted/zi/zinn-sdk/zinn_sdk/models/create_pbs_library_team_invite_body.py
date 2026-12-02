from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.create_pbs_library_team_invite_body_role import CreatePbsLibraryTeamInviteBodyRole
from ..types import UNSET, Unset

T = TypeVar("T", bound="CreatePbsLibraryTeamInviteBody")


@_attrs_define
class CreatePbsLibraryTeamInviteBody:
    """
    Attributes:
        role (CreatePbsLibraryTeamInviteBodyRole | Unset):  Default: CreatePbsLibraryTeamInviteBodyRole.READ.
        days (int | Unset):  Default: 7.
        label (str | Unset):
    """

    role: CreatePbsLibraryTeamInviteBodyRole | Unset = CreatePbsLibraryTeamInviteBodyRole.READ
    days: int | Unset = 7
    label: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        role: str | Unset = UNSET
        if not isinstance(self.role, Unset):
            role = self.role.value

        days = self.days

        label = self.label

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if role is not UNSET:
            field_dict["role"] = role
        if days is not UNSET:
            field_dict["days"] = days
        if label is not UNSET:
            field_dict["label"] = label

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _role = d.pop("role", UNSET)
        role: CreatePbsLibraryTeamInviteBodyRole | Unset
        if isinstance(_role, Unset):
            role = UNSET
        else:
            role = CreatePbsLibraryTeamInviteBodyRole(_role)

        days = d.pop("days", UNSET)

        label = d.pop("label", UNSET)

        create_pbs_library_team_invite_body = cls(
            role=role,
            days=days,
            label=label,
        )

        create_pbs_library_team_invite_body.additional_properties = d
        return create_pbs_library_team_invite_body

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
