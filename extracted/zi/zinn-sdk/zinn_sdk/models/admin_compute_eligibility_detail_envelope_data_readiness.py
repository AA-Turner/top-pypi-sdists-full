from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.admin_compute_eligibility_detail_envelope_data_readiness_standing import (
    AdminComputeEligibilityDetailEnvelopeDataReadinessStanding,
)
from ..models.admin_compute_eligibility_detail_envelope_data_readiness_waived_item import (
    AdminComputeEligibilityDetailEnvelopeDataReadinessWaivedItem,
)

if TYPE_CHECKING:
    from ..models.compute_limits import ComputeLimits
    from ..models.compute_usage import ComputeUsage


T = TypeVar("T", bound="AdminComputeEligibilityDetailEnvelopeDataReadiness")


@_attrs_define
class AdminComputeEligibilityDetailEnvelopeDataReadiness:
    """
    Attributes:
        may_order (bool):
        blockers (list[str]):
        email_verified (bool):
        card_verified (bool):
        has_owner (bool):
        waived (list[AdminComputeEligibilityDetailEnvelopeDataReadinessWaivedItem]): Requirements (`card`, `email`) a
            LIVE staff waiver lifts. Honoured on staff-arranged orders only; the customer's own order still blocks.
        standing (AdminComputeEligibilityDetailEnvelopeDataReadinessStanding):
        limits (ComputeLimits): What one account may run at once on our cloud.
        usage (ComputeUsage): What the account runs now, measured the way `ComputeLimits` bounds it.
    """

    may_order: bool
    blockers: list[str]
    email_verified: bool
    card_verified: bool
    has_owner: bool
    waived: list[AdminComputeEligibilityDetailEnvelopeDataReadinessWaivedItem]
    standing: AdminComputeEligibilityDetailEnvelopeDataReadinessStanding
    limits: ComputeLimits
    usage: ComputeUsage

    def to_dict(self) -> dict[str, Any]:
        may_order = self.may_order

        blockers = self.blockers

        email_verified = self.email_verified

        card_verified = self.card_verified

        has_owner = self.has_owner

        waived = []
        for waived_item_data in self.waived:
            waived_item = waived_item_data.value
            waived.append(waived_item)

        standing = self.standing.value

        limits = self.limits.to_dict()

        usage = self.usage.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "may_order": may_order,
                "blockers": blockers,
                "email_verified": email_verified,
                "card_verified": card_verified,
                "has_owner": has_owner,
                "waived": waived,
                "standing": standing,
                "limits": limits,
                "usage": usage,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.compute_limits import ComputeLimits  # noqa: PLC0415
        from ..models.compute_usage import ComputeUsage  # noqa: PLC0415

        d = dict(src_dict)
        may_order = d.pop("may_order")

        blockers = cast(list[str], d.pop("blockers"))

        email_verified = d.pop("email_verified")

        card_verified = d.pop("card_verified")

        has_owner = d.pop("has_owner")

        waived = []
        _waived = d.pop("waived")
        for waived_item_data in _waived:
            waived_item = AdminComputeEligibilityDetailEnvelopeDataReadinessWaivedItem(waived_item_data)

            waived.append(waived_item)

        standing = AdminComputeEligibilityDetailEnvelopeDataReadinessStanding(d.pop("standing"))

        limits = ComputeLimits.from_dict(d.pop("limits"))

        usage = ComputeUsage.from_dict(d.pop("usage"))

        admin_compute_eligibility_detail_envelope_data_readiness = cls(
            may_order=may_order,
            blockers=blockers,
            email_verified=email_verified,
            card_verified=card_verified,
            has_owner=has_owner,
            waived=waived,
            standing=standing,
            limits=limits,
            usage=usage,
        )

        return admin_compute_eligibility_detail_envelope_data_readiness
