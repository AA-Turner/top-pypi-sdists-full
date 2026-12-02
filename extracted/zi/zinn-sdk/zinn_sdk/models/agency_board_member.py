from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.agency_board_member_role import AgencyBoardMemberRole
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.agency_board_actor import AgencyBoardActor


T = TypeVar("T", bound="AgencyBoardMember")


@_attrs_define
class AgencyBoardMember:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        user_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        member_org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        role (AgencyBoardMemberRole):
        last_read_at (datetime.datetime | None | Unset):
        created_at (datetime.datetime | Unset):
        user (AgencyBoardActor | None | Unset): Who holds this seat, by name. ⛔ Render THIS, never `user_id` — the
            People drawer printed the id at a colleague's name until 2026-09-01 (`docs/425`).
        invited_by (AgencyBoardActor | None | Unset): Who gave the seat. A seat given by our staff from an impersonated
            session reads `{"id": null, "name": "support"}` — never the customer the session was minted for and never the
            staff member (ACTORS7); a reseller's own person signed in through the reseller's single sign-on reads `{"id":
            null, "name": "<reseller name>"}` (VERIFY-ACTORS7); the admin console reads the activity row's `acting_ref`.
    """

    id: UUID
    board_id: UUID
    user_id: UUID
    member_org_id: UUID
    role: AgencyBoardMemberRole
    last_read_at: datetime.datetime | None | Unset = UNSET
    created_at: datetime.datetime | Unset = UNSET
    user: AgencyBoardActor | None | Unset = UNSET
    invited_by: AgencyBoardActor | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.agency_board_actor import AgencyBoardActor  # noqa: PLC0415

        id = str(self.id)

        board_id = str(self.board_id)

        user_id = str(self.user_id)

        member_org_id = str(self.member_org_id)

        role = self.role.value

        last_read_at: None | str | Unset
        if isinstance(self.last_read_at, Unset):
            last_read_at = UNSET
        elif isinstance(self.last_read_at, datetime.datetime):
            last_read_at = self.last_read_at.isoformat()
        else:
            last_read_at = self.last_read_at

        created_at: str | Unset = UNSET
        if not isinstance(self.created_at, Unset):
            created_at = self.created_at.isoformat()

        user: dict[str, Any] | None | Unset
        if isinstance(self.user, Unset):
            user = UNSET
        elif isinstance(self.user, AgencyBoardActor):
            user = self.user.to_dict()
        else:
            user = self.user

        invited_by: dict[str, Any] | None | Unset
        if isinstance(self.invited_by, Unset):
            invited_by = UNSET
        elif isinstance(self.invited_by, AgencyBoardActor):
            invited_by = self.invited_by.to_dict()
        else:
            invited_by = self.invited_by

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "board_id": board_id,
                "user_id": user_id,
                "member_org_id": member_org_id,
                "role": role,
            }
        )
        if last_read_at is not UNSET:
            field_dict["last_read_at"] = last_read_at
        if created_at is not UNSET:
            field_dict["created_at"] = created_at
        if user is not UNSET:
            field_dict["user"] = user
        if invited_by is not UNSET:
            field_dict["invited_by"] = invited_by

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.agency_board_actor import AgencyBoardActor  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        board_id = UUID(d.pop("board_id"))

        user_id = UUID(d.pop("user_id"))

        member_org_id = UUID(d.pop("member_org_id"))

        role = AgencyBoardMemberRole(d.pop("role"))

        def _parse_last_read_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_read_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_read_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_read_at = _parse_last_read_at(d.pop("last_read_at", UNSET))

        _created_at = d.pop("created_at", UNSET)
        created_at: datetime.datetime | Unset
        if isinstance(_created_at, Unset):
            created_at = UNSET
        else:
            created_at = datetime.datetime.fromisoformat(_created_at)

        def _parse_user(data: object) -> AgencyBoardActor | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                user_type_1 = AgencyBoardActor.from_dict(data)

                return user_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AgencyBoardActor | None | Unset, data)

        user = _parse_user(d.pop("user", UNSET))

        def _parse_invited_by(data: object) -> AgencyBoardActor | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                invited_by_type_1 = AgencyBoardActor.from_dict(data)

                return invited_by_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AgencyBoardActor | None | Unset, data)

        invited_by = _parse_invited_by(d.pop("invited_by", UNSET))

        agency_board_member = cls(
            id=id,
            board_id=board_id,
            user_id=user_id,
            member_org_id=member_org_id,
            role=role,
            last_read_at=last_read_at,
            created_at=created_at,
            user=user,
            invited_by=invited_by,
        )

        agency_board_member.additional_properties = d
        return agency_board_member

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
