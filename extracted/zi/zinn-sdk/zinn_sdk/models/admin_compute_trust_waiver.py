from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.admin_compute_trust_waiver_requirement import AdminComputeTrustWaiverRequirement
from ..models.admin_compute_trust_waiver_scope import AdminComputeTrustWaiverScope

T = TypeVar("T", bound="AdminComputeTrustWaiver")


@_attrs_define
class AdminComputeTrustWaiver:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        requirement (AdminComputeTrustWaiverRequirement):
        scope (AdminComputeTrustWaiverScope):
        reason (str):
        granted_by (str): The staff actor who granted it.
        granted_at (datetime.datetime):
        revoked_at (datetime.datetime | None):
        revoked_by (str):
        revoke_reason (str):
    """

    id: UUID
    org_id: UUID
    requirement: AdminComputeTrustWaiverRequirement
    scope: AdminComputeTrustWaiverScope
    reason: str
    granted_by: str
    granted_at: datetime.datetime
    revoked_at: datetime.datetime | None
    revoked_by: str
    revoke_reason: str

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        org_id = str(self.org_id)

        requirement = self.requirement.value

        scope = self.scope.value

        reason = self.reason

        granted_by = self.granted_by

        granted_at = self.granted_at.isoformat()

        revoked_at: None | str
        if isinstance(self.revoked_at, datetime.datetime):
            revoked_at = self.revoked_at.isoformat()
        else:
            revoked_at = self.revoked_at

        revoked_by = self.revoked_by

        revoke_reason = self.revoke_reason

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "requirement": requirement,
                "scope": scope,
                "reason": reason,
                "granted_by": granted_by,
                "granted_at": granted_at,
                "revoked_at": revoked_at,
                "revoked_by": revoked_by,
                "revoke_reason": revoke_reason,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        requirement = AdminComputeTrustWaiverRequirement(d.pop("requirement"))

        scope = AdminComputeTrustWaiverScope(d.pop("scope"))

        reason = d.pop("reason")

        granted_by = d.pop("granted_by")

        granted_at = datetime.datetime.fromisoformat(d.pop("granted_at"))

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

        admin_compute_trust_waiver = cls(
            id=id,
            org_id=org_id,
            requirement=requirement,
            scope=scope,
            reason=reason,
            granted_by=granted_by,
            granted_at=granted_at,
            revoked_at=revoked_at,
            revoked_by=revoked_by,
            revoke_reason=revoke_reason,
        )

        return admin_compute_trust_waiver
