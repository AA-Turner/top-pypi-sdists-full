from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.agency_board_invitation_accepted_role import AgencyBoardInvitationAcceptedRole
from ..types import UNSET, Unset

T = TypeVar("T", bound="AgencyBoardInvitationAccepted")


@_attrs_define
class AgencyBoardInvitationAccepted:
    """
    Attributes:
        invitation_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        email (str):
        role (AgencyBoardInvitationAcceptedRole):
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        member_org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
    """

    invitation_id: UUID
    email: str
    role: AgencyBoardInvitationAcceptedRole
    board_id: UUID
    member_org_id: UUID | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        invitation_id = str(self.invitation_id)

        email = self.email

        role = self.role.value

        board_id = str(self.board_id)

        member_org_id: str | Unset = UNSET
        if not isinstance(self.member_org_id, Unset):
            member_org_id = str(self.member_org_id)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "invitation_id": invitation_id,
                "email": email,
                "role": role,
                "board_id": board_id,
            }
        )
        if member_org_id is not UNSET:
            field_dict["member_org_id"] = member_org_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        invitation_id = UUID(d.pop("invitation_id"))

        email = d.pop("email")

        role = AgencyBoardInvitationAcceptedRole(d.pop("role"))

        board_id = UUID(d.pop("board_id"))

        _member_org_id = d.pop("member_org_id", UNSET)
        member_org_id: UUID | Unset
        if isinstance(_member_org_id, Unset):
            member_org_id = UNSET
        else:
            member_org_id = UUID(_member_org_id)

        agency_board_invitation_accepted = cls(
            invitation_id=invitation_id,
            email=email,
            role=role,
            board_id=board_id,
            member_org_id=member_org_id,
        )

        agency_board_invitation_accepted.additional_properties = d
        return agency_board_invitation_accepted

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
