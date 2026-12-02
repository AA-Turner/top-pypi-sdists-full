from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

from ..models.admin_customer_owner_invitation_data_role import AdminCustomerOwnerInvitationDataRole

T = TypeVar("T", bound="AdminCustomerOwnerInvitationData")


@_attrs_define
class AdminCustomerOwnerInvitationData:
    """
    Attributes:
        invitation_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        email (str):
        role (AdminCustomerOwnerInvitationDataRole):
        expires_at (datetime.datetime):
    """

    invitation_id: UUID
    org_id: UUID
    email: str
    role: AdminCustomerOwnerInvitationDataRole
    expires_at: datetime.datetime

    def to_dict(self) -> dict[str, Any]:
        invitation_id = str(self.invitation_id)

        org_id = str(self.org_id)

        email = self.email

        role = self.role.value

        expires_at = self.expires_at.isoformat()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "invitation_id": invitation_id,
                "org_id": org_id,
                "email": email,
                "role": role,
                "expires_at": expires_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        invitation_id = UUID(d.pop("invitation_id"))

        org_id = UUID(d.pop("org_id"))

        email = d.pop("email")

        role = AdminCustomerOwnerInvitationDataRole(d.pop("role"))

        expires_at = datetime.datetime.fromisoformat(d.pop("expires_at"))

        admin_customer_owner_invitation_data = cls(
            invitation_id=invitation_id,
            org_id=org_id,
            email=email,
            role=role,
            expires_at=expires_at,
        )

        return admin_customer_owner_invitation_data
