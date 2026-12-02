from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.admin_staff_delegation_status import AdminStaffDelegationStatus

T = TypeVar("T", bound="AdminStaffDelegation")


@_attrs_define
class AdminStaffDelegation:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        staff_org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        permissions (list[str]): The keys granted (a snapshot of the fixed move set).
        status (AdminStaffDelegationStatus): `ended` = the account gained its first member.
        reason (str):
        granted_by (str): Audit actor, e.g. `user:<id>`.
        granted_at (datetime.datetime):
        expires_at (datetime.datetime):
        renewed_at (datetime.datetime | None):
        renewed_by (str):
        revoked_at (datetime.datetime | None):
        revoked_by (str):
        revoke_reason (str):
        ended_at (datetime.datetime | None):
    """

    id: UUID
    org_id: UUID
    staff_org_id: UUID
    permissions: list[str]
    status: AdminStaffDelegationStatus
    reason: str
    granted_by: str
    granted_at: datetime.datetime
    expires_at: datetime.datetime
    renewed_at: datetime.datetime | None
    renewed_by: str
    revoked_at: datetime.datetime | None
    revoked_by: str
    revoke_reason: str
    ended_at: datetime.datetime | None

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        org_id = str(self.org_id)

        staff_org_id = str(self.staff_org_id)

        permissions = self.permissions

        status = self.status.value

        reason = self.reason

        granted_by = self.granted_by

        granted_at = self.granted_at.isoformat()

        expires_at = self.expires_at.isoformat()

        renewed_at: None | str
        if isinstance(self.renewed_at, datetime.datetime):
            renewed_at = self.renewed_at.isoformat()
        else:
            renewed_at = self.renewed_at

        renewed_by = self.renewed_by

        revoked_at: None | str
        if isinstance(self.revoked_at, datetime.datetime):
            revoked_at = self.revoked_at.isoformat()
        else:
            revoked_at = self.revoked_at

        revoked_by = self.revoked_by

        revoke_reason = self.revoke_reason

        ended_at: None | str
        if isinstance(self.ended_at, datetime.datetime):
            ended_at = self.ended_at.isoformat()
        else:
            ended_at = self.ended_at

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "staff_org_id": staff_org_id,
                "permissions": permissions,
                "status": status,
                "reason": reason,
                "granted_by": granted_by,
                "granted_at": granted_at,
                "expires_at": expires_at,
                "renewed_at": renewed_at,
                "renewed_by": renewed_by,
                "revoked_at": revoked_at,
                "revoked_by": revoked_by,
                "revoke_reason": revoke_reason,
                "ended_at": ended_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        staff_org_id = UUID(d.pop("staff_org_id"))

        permissions = cast(list[str], d.pop("permissions"))

        status = AdminStaffDelegationStatus(d.pop("status"))

        reason = d.pop("reason")

        granted_by = d.pop("granted_by")

        granted_at = datetime.datetime.fromisoformat(d.pop("granted_at"))

        expires_at = datetime.datetime.fromisoformat(d.pop("expires_at"))

        def _parse_renewed_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                renewed_at_type_0 = datetime.datetime.fromisoformat(data)

                return renewed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        renewed_at = _parse_renewed_at(d.pop("renewed_at"))

        renewed_by = d.pop("renewed_by")

        def _parse_revoked_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                revoked_at_type_0 = datetime.datetime.fromisoformat(data)

                return revoked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        revoked_at = _parse_revoked_at(d.pop("revoked_at"))

        revoked_by = d.pop("revoked_by")

        revoke_reason = d.pop("revoke_reason")

        def _parse_ended_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ended_at_type_0 = datetime.datetime.fromisoformat(data)

                return ended_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        ended_at = _parse_ended_at(d.pop("ended_at"))

        admin_staff_delegation = cls(
            id=id,
            org_id=org_id,
            staff_org_id=staff_org_id,
            permissions=permissions,
            status=status,
            reason=reason,
            granted_by=granted_by,
            granted_at=granted_at,
            expires_at=expires_at,
            renewed_at=renewed_at,
            renewed_by=renewed_by,
            revoked_at=revoked_at,
            revoked_by=revoked_by,
            revoke_reason=revoke_reason,
            ended_at=ended_at,
        )

        return admin_staff_delegation
