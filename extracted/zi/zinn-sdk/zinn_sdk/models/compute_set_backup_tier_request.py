from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.compute_set_backup_tier_request_tier import ComputeSetBackupTierRequestTier

T = TypeVar("T", bound="ComputeSetBackupTierRequest")


@_attrs_define
class ComputeSetBackupTierRequest:
    """
    Attributes:
        tier (ComputeSetBackupTierRequestTier): ⛔ Ours, not the provider's. `standard` maps to their `normal` and `pro`
            to their `upgraded`; the mapping lives in the engine so a client never learns a vendor word.
    """

    tier: ComputeSetBackupTierRequestTier

    def to_dict(self) -> dict[str, Any]:
        tier = self.tier.value

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "tier": tier,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        tier = ComputeSetBackupTierRequestTier(d.pop("tier"))

        compute_set_backup_tier_request = cls(
            tier=tier,
        )

        return compute_set_backup_tier_request
