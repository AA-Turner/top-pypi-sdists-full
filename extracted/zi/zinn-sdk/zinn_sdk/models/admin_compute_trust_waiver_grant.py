from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.admin_compute_trust_waiver_grant_requirement import AdminComputeTrustWaiverGrantRequirement

T = TypeVar("T", bound="AdminComputeTrustWaiverGrant")


@_attrs_define
class AdminComputeTrustWaiverGrant:
    """
    Attributes:
        requirement (AdminComputeTrustWaiverGrantRequirement): `card` lifts the verified-card step; `email` lifts the
            verified-owner-email step AND the no-owner step (an invited owner who has not accepted is no owner yet).
        reason (str):
    """

    requirement: AdminComputeTrustWaiverGrantRequirement
    reason: str

    def to_dict(self) -> dict[str, Any]:
        requirement = self.requirement.value

        reason = self.reason

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "requirement": requirement,
                "reason": reason,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        requirement = AdminComputeTrustWaiverGrantRequirement(d.pop("requirement"))

        reason = d.pop("reason")

        admin_compute_trust_waiver_grant = cls(
            requirement=requirement,
            reason=reason,
        )

        return admin_compute_trust_waiver_grant
