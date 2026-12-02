from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminComputeEligibilityDecision")


@_attrs_define
class AdminComputeEligibilityDecision:
    """
    Attributes:
        approve (bool): ⛔ Required, never defaulted. Defaulting it either way makes the decision silently for the
            operator, on the one screen whose entire purpose is that a human made it.
        rejection_reason (str | Unset): Required when refusing. The customer is shown it **verbatim**. Default: ''.
    """

    approve: bool
    rejection_reason: str | Unset = ""

    def to_dict(self) -> dict[str, Any]:
        approve = self.approve

        rejection_reason = self.rejection_reason

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "approve": approve,
            }
        )
        if rejection_reason is not UNSET:
            field_dict["rejection_reason"] = rejection_reason

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        approve = d.pop("approve")

        rejection_reason = d.pop("rejection_reason", UNSET)

        admin_compute_eligibility_decision = cls(
            approve=approve,
            rejection_reason=rejection_reason,
        )

        return admin_compute_eligibility_decision
