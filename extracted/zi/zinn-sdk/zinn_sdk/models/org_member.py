from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.org_member_removal_block import OrgMemberRemovalBlock

T = TypeVar("T", bound="OrgMember")


@_attrs_define
class OrgMember:
    """One person's membership of one organization. `removable` is the engine's decision, not a hint — it already accounts
    for the caller's own permissions, the privilege-inversion guard and last-owner protection.

        Attributes:
            user_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            email (str):
            name (str): Display name; may be empty for an account that never set one.
            roles (list[str]): Every role this person holds in this org, sorted. Example: ['owner'].
            joined_at (datetime.datetime): When their EARLIEST membership of this org was created.
            is_self (bool): Whether this row is the calling user.
            removable (bool):
            not_removable_reason (None | OrgMemberRemovalBlock): Why not, when `removable` is false. Null when removable —
                and also null for a caller lacking `members.remove`, because "you cannot remove anyone here" is a fact about the
                caller, not about each colleague, and reporting it per-row would hand a junior member a map of which colleagues
                outrank them.
            role_assignable (bool): Whether `PATCH` on this member would be accepted — the caller holds
                `members.role.assign` here, does not outrank themselves, and this is not the last owner. ⛔ *Which* role may then
                be conferred is `GET /v1/orgs/{orgId}/roles`; this says only whether the picker should render.
            client_limited (bool): Whether this member is limited to named client accounts (ANS-147). `GET
                /v1/orgs/{orgId}/members/{userId}/client-access` says which.
            client_access_editable (bool): Whether `PUT /v1/orgs/{orgId}/members/{userId}/client-access` would accept a
                change for this member: the caller holds `members.role.assign` here and does not outrank them, and the member is
                neither the caller nor an owner.
    """

    user_id: UUID
    email: str
    name: str
    roles: list[str]
    joined_at: datetime.datetime
    is_self: bool
    removable: bool
    not_removable_reason: None | OrgMemberRemovalBlock
    role_assignable: bool
    client_limited: bool
    client_access_editable: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        user_id = str(self.user_id)

        email = self.email

        name = self.name

        roles = self.roles

        joined_at = self.joined_at.isoformat()

        is_self = self.is_self

        removable = self.removable

        not_removable_reason: None | str
        if isinstance(self.not_removable_reason, OrgMemberRemovalBlock):
            not_removable_reason = self.not_removable_reason.value
        else:
            not_removable_reason = self.not_removable_reason

        role_assignable = self.role_assignable

        client_limited = self.client_limited

        client_access_editable = self.client_access_editable

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "user_id": user_id,
                "email": email,
                "name": name,
                "roles": roles,
                "joined_at": joined_at,
                "is_self": is_self,
                "removable": removable,
                "not_removable_reason": not_removable_reason,
                "role_assignable": role_assignable,
                "client_limited": client_limited,
                "client_access_editable": client_access_editable,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        user_id = UUID(d.pop("user_id"))

        email = d.pop("email")

        name = d.pop("name")

        roles = cast(list[str], d.pop("roles"))

        joined_at = datetime.datetime.fromisoformat(d.pop("joined_at"))

        is_self = d.pop("is_self")

        removable = d.pop("removable")

        def _parse_not_removable_reason(data: object) -> None | OrgMemberRemovalBlock:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                not_removable_reason_type_0 = OrgMemberRemovalBlock(data)

                return not_removable_reason_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | OrgMemberRemovalBlock, data)

        not_removable_reason = _parse_not_removable_reason(d.pop("not_removable_reason"))

        role_assignable = d.pop("role_assignable")

        client_limited = d.pop("client_limited")

        client_access_editable = d.pop("client_access_editable")

        org_member = cls(
            user_id=user_id,
            email=email,
            name=name,
            roles=roles,
            joined_at=joined_at,
            is_self=is_self,
            removable=removable,
            not_removable_reason=not_removable_reason,
            role_assignable=role_assignable,
            client_limited=client_limited,
            client_access_editable=client_access_editable,
        )

        org_member.additional_properties = d
        return org_member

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
