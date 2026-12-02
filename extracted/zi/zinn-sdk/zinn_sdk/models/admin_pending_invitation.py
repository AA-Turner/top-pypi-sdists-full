from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdminPendingInvitation")


@_attrs_define
class AdminPendingInvitation:
    """One pending invitation on Customer 360 (ACTORS7, coordinator ruling 2026-11-02 (b)).

    Attributes:
        id (UUID):
        email (str):
        role (str):
        expires_at (datetime.datetime):
        created_at (datetime.datetime):
        invited_by_email (None | str): Who the invitation names as its sender — under impersonation the CUSTOMER the
            session was minted for. Null when that person has since been deleted.
        acting_ref (None | str): `user:<staff id>` when a member of our staff sent it from an impersonated session, else
            null. Never on a customer payload.
        acting_email (None | str): That staff member's e-mail, null when `acting_ref` is null or unresolved.
    """

    id: UUID
    email: str
    role: str
    expires_at: datetime.datetime
    created_at: datetime.datetime
    invited_by_email: None | str
    acting_ref: None | str
    acting_email: None | str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        email = self.email

        role = self.role

        expires_at = self.expires_at.isoformat()

        created_at = self.created_at.isoformat()

        invited_by_email: None | str
        invited_by_email = self.invited_by_email

        acting_ref: None | str
        acting_ref = self.acting_ref

        acting_email: None | str
        acting_email = self.acting_email

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "email": email,
                "role": role,
                "expires_at": expires_at,
                "created_at": created_at,
                "invited_by_email": invited_by_email,
                "acting_ref": acting_ref,
                "acting_email": acting_email,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        email = d.pop("email")

        role = d.pop("role")

        expires_at = datetime.datetime.fromisoformat(d.pop("expires_at"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_invited_by_email(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        invited_by_email = _parse_invited_by_email(d.pop("invited_by_email"))

        def _parse_acting_ref(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        acting_ref = _parse_acting_ref(d.pop("acting_ref"))

        def _parse_acting_email(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        acting_email = _parse_acting_email(d.pop("acting_email"))

        admin_pending_invitation = cls(
            id=id,
            email=email,
            role=role,
            expires_at=expires_at,
            created_at=created_at,
            invited_by_email=invited_by_email,
            acting_ref=acting_ref,
            acting_email=acting_email,
        )

        admin_pending_invitation.additional_properties = d
        return admin_pending_invitation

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
