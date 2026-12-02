from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.agency_board_invite_role import AgencyBoardInviteRole
from ..types import UNSET, Unset

T = TypeVar("T", bound="AgencyBoardInviteCreate")


@_attrs_define
class AgencyBoardInviteCreate:
    """
    Attributes:
        role (AgencyBoardInviteRole | Unset): What a share link grants. `viewer` is **link-only**: it creates no board
            seat and no organisation membership, because it grants no identity — it is read-through-the-token, which is what
            lets somebody open a pasted link with no account. The other three seat the person on the board and therefore
            require them to sign in. Default: AgencyBoardInviteRole.VIEWER.
        label (str | Unset):
        expires_in_days (int | Unset):  Default: 14.
        max_uses (int | Unset): Omit for an unlimited link.
    """

    role: AgencyBoardInviteRole | Unset = AgencyBoardInviteRole.VIEWER
    label: str | Unset = UNSET
    expires_in_days: int | Unset = 14
    max_uses: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        role: str | Unset = UNSET
        if not isinstance(self.role, Unset):
            role = self.role.value

        label = self.label

        expires_in_days = self.expires_in_days

        max_uses = self.max_uses

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if role is not UNSET:
            field_dict["role"] = role
        if label is not UNSET:
            field_dict["label"] = label
        if expires_in_days is not UNSET:
            field_dict["expires_in_days"] = expires_in_days
        if max_uses is not UNSET:
            field_dict["max_uses"] = max_uses

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _role = d.pop("role", UNSET)
        role: AgencyBoardInviteRole | Unset
        if isinstance(_role, Unset):
            role = UNSET
        else:
            role = AgencyBoardInviteRole(_role)

        label = d.pop("label", UNSET)

        expires_in_days = d.pop("expires_in_days", UNSET)

        max_uses = d.pop("max_uses", UNSET)

        agency_board_invite_create = cls(
            role=role,
            label=label,
            expires_in_days=expires_in_days,
            max_uses=max_uses,
        )

        agency_board_invite_create.additional_properties = d
        return agency_board_invite_create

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
