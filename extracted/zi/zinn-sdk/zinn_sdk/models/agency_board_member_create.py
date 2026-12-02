from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.agency_board_member_create_role import AgencyBoardMemberCreateRole
from ..types import UNSET, Unset

T = TypeVar("T", bound="AgencyBoardMemberCreate")


@_attrs_define
class AgencyBoardMemberCreate:
    """
    Attributes:
        role (AgencyBoardMemberCreateRole):
        user_id (UUID | Unset): Somebody who already has an account. Give this **or** `email`, not both.
        email (str | Unset): Invite somebody who does not have an account yet.
        member_org_id (UUID | Unset): Which organisation this seat belongs to. Ignored for a `client` seat, which is
            always the board's own client organisation.
    """

    role: AgencyBoardMemberCreateRole
    user_id: UUID | Unset = UNSET
    email: str | Unset = UNSET
    member_org_id: UUID | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        role = self.role.value

        user_id: str | Unset = UNSET
        if not isinstance(self.user_id, Unset):
            user_id = str(self.user_id)

        email = self.email

        member_org_id: str | Unset = UNSET
        if not isinstance(self.member_org_id, Unset):
            member_org_id = str(self.member_org_id)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "role": role,
            }
        )
        if user_id is not UNSET:
            field_dict["user_id"] = user_id
        if email is not UNSET:
            field_dict["email"] = email
        if member_org_id is not UNSET:
            field_dict["member_org_id"] = member_org_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        role = AgencyBoardMemberCreateRole(d.pop("role"))

        _user_id = d.pop("user_id", UNSET)
        user_id: UUID | Unset
        if isinstance(_user_id, Unset):
            user_id = UNSET
        else:
            user_id = UUID(_user_id)

        email = d.pop("email", UNSET)

        _member_org_id = d.pop("member_org_id", UNSET)
        member_org_id: UUID | Unset
        if isinstance(_member_org_id, Unset):
            member_org_id = UNSET
        else:
            member_org_id = UUID(_member_org_id)

        agency_board_member_create = cls(
            role=role,
            user_id=user_id,
            email=email,
            member_org_id=member_org_id,
        )

        agency_board_member_create.additional_properties = d
        return agency_board_member_create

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
