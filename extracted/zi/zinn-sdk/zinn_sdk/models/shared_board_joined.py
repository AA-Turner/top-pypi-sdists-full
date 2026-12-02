from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.agency_board_invite_role import AgencyBoardInviteRole
from ..types import UNSET, Unset

T = TypeVar("T", bound="SharedBoardJoined")


@_attrs_define
class SharedBoardJoined:
    """
    Attributes:
        joined (bool):
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        seated (bool | Unset): Whether this call created the seat, as opposed to returning an existing one.
        role (AgencyBoardInviteRole | Unset): What a share link grants. `viewer` is **link-only**: it creates no board
            seat and no organisation membership, because it grants no identity — it is read-through-the-token, which is what
            lets somebody open a pasted link with no account. The other three seat the person on the board and therefore
            require them to sign in.
        membership_id (None | Unset | UUID):
        detail (str | Unset):
    """

    joined: bool
    board_id: UUID
    seated: bool | Unset = UNSET
    role: AgencyBoardInviteRole | Unset = UNSET
    membership_id: None | Unset | UUID = UNSET
    detail: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        joined = self.joined

        board_id = str(self.board_id)

        seated = self.seated

        role: str | Unset = UNSET
        if not isinstance(self.role, Unset):
            role = self.role.value

        membership_id: None | str | Unset
        if isinstance(self.membership_id, Unset):
            membership_id = UNSET
        elif isinstance(self.membership_id, UUID):
            membership_id = str(self.membership_id)
        else:
            membership_id = self.membership_id

        detail = self.detail

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "joined": joined,
                "board_id": board_id,
            }
        )
        if seated is not UNSET:
            field_dict["seated"] = seated
        if role is not UNSET:
            field_dict["role"] = role
        if membership_id is not UNSET:
            field_dict["membership_id"] = membership_id
        if detail is not UNSET:
            field_dict["detail"] = detail

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        joined = d.pop("joined")

        board_id = UUID(d.pop("board_id"))

        seated = d.pop("seated", UNSET)

        _role = d.pop("role", UNSET)
        role: AgencyBoardInviteRole | Unset
        if isinstance(_role, Unset):
            role = UNSET
        else:
            role = AgencyBoardInviteRole(_role)

        def _parse_membership_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                membership_id_type_0 = UUID(data)

                return membership_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        membership_id = _parse_membership_id(d.pop("membership_id", UNSET))

        detail = d.pop("detail", UNSET)

        shared_board_joined = cls(
            joined=joined,
            board_id=board_id,
            seated=seated,
            role=role,
            membership_id=membership_id,
            detail=detail,
        )

        shared_board_joined.additional_properties = d
        return shared_board_joined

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
