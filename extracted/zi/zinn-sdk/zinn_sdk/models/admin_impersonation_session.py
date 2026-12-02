from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdminImpersonationSession")


@_attrs_define
class AdminImpersonationSession:
    """One live impersonation session (not ended, not yet expired), as staff see it on `#/impersonation`.

    Attributes:
        session_id (UUID):
        org_id (UUID):
        org_name (str):
        actor (str): The staff member who opened it (`user:<id>`).
        actor_email (str): That staff member's e-mail
        reason (str): The reason recorded when it was opened.
        started_at (datetime.datetime):
        expires_at (datetime.datetime):
        redeemed (bool): Whether the single-use ticket was exchanged for a session token.
    """

    session_id: UUID
    org_id: UUID
    org_name: str
    actor: str
    actor_email: str
    reason: str
    started_at: datetime.datetime
    expires_at: datetime.datetime
    redeemed: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        session_id = str(self.session_id)

        org_id = str(self.org_id)

        org_name = self.org_name

        actor = self.actor

        actor_email = self.actor_email

        reason = self.reason

        started_at = self.started_at.isoformat()

        expires_at = self.expires_at.isoformat()

        redeemed = self.redeemed

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "session_id": session_id,
                "org_id": org_id,
                "org_name": org_name,
                "actor": actor,
                "actor_email": actor_email,
                "reason": reason,
                "started_at": started_at,
                "expires_at": expires_at,
                "redeemed": redeemed,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        session_id = UUID(d.pop("session_id"))

        org_id = UUID(d.pop("org_id"))

        org_name = d.pop("org_name")

        actor = d.pop("actor")

        actor_email = d.pop("actor_email")

        reason = d.pop("reason")

        started_at = datetime.datetime.fromisoformat(d.pop("started_at"))

        expires_at = datetime.datetime.fromisoformat(d.pop("expires_at"))

        redeemed = d.pop("redeemed")

        admin_impersonation_session = cls(
            session_id=session_id,
            org_id=org_id,
            org_name=org_name,
            actor=actor,
            actor_email=actor_email,
            reason=reason,
            started_at=started_at,
            expires_at=expires_at,
            redeemed=redeemed,
        )

        admin_impersonation_session.additional_properties = d
        return admin_impersonation_session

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
