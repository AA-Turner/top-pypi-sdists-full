from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.compute_backup_tier_interval import ComputeBackupTierInterval
from ..types import UNSET, Unset

T = TypeVar("T", bound="ComputeBackupTier")


@_attrs_define
class ComputeBackupTier:
    """A machine's backup tier and the price of moving it.

    ⛔ `tier` is the provider's own word, verbatim (`normal` / `upgraded`), because rounding it to a boolean loses the
    difference between "which tier am I on" and "are backups on". The value a client SENDS is ours (`standard` / `pro`)
    — the provider's vocabulary is not a customer's, and "normal" reads as a judgement about the other choice.

        Attributes:
            tier (str):
            upgrade_available (bool):
            reason (str): Why not, when `upgrade_available` is false. Empty when it is true.
            amount_minor (int): Our price for the upgrade, from the provider's live quote for **this** machine — not from a
                published percentage. The two disagree and the quote is what we pay.
            currency (str):
            interval (ComputeBackupTierInterval):
            vendor_cost_minor (int | Unset): STAFF ONLY.
    """

    tier: str
    upgrade_available: bool
    reason: str
    amount_minor: int
    currency: str
    interval: ComputeBackupTierInterval
    vendor_cost_minor: int | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        tier = self.tier

        upgrade_available = self.upgrade_available

        reason = self.reason

        amount_minor = self.amount_minor

        currency = self.currency

        interval = self.interval.value

        vendor_cost_minor = self.vendor_cost_minor

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "tier": tier,
                "upgrade_available": upgrade_available,
                "reason": reason,
                "amount_minor": amount_minor,
                "currency": currency,
                "interval": interval,
            }
        )
        if vendor_cost_minor is not UNSET:
            field_dict["vendor_cost_minor"] = vendor_cost_minor

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        tier = d.pop("tier")

        upgrade_available = d.pop("upgrade_available")

        reason = d.pop("reason")

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        interval = ComputeBackupTierInterval(d.pop("interval"))

        vendor_cost_minor = d.pop("vendor_cost_minor", UNSET)

        compute_backup_tier = cls(
            tier=tier,
            upgrade_available=upgrade_available,
            reason=reason,
            amount_minor=amount_minor,
            currency=currency,
            interval=interval,
            vendor_cost_minor=vendor_cost_minor,
        )

        return compute_backup_tier
