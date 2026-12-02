from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

T = TypeVar("T", bound="WalletCorrection")


@_attrs_define
class WalletCorrection:
    """
    Attributes:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        currency (str): ISO 4217 currency code (money is minor units + this code — CLAUDE.md §2.8). Example: USD.
        purpose (str):
        amount_minor (int): What moved, **negative** — the direction, on the way out. The request names a positive
            amount to remove; the response and the audit row both carry the sign, because an auditor reading grants and
            corrections in one list needs two numbers that mean opposite things to look different.
        balance_after_minor (int):
        reason (str):
    """

    org_id: UUID
    currency: str
    purpose: str
    amount_minor: int
    balance_after_minor: int
    reason: str

    def to_dict(self) -> dict[str, Any]:
        org_id = str(self.org_id)

        currency = self.currency

        purpose = self.purpose

        amount_minor = self.amount_minor

        balance_after_minor = self.balance_after_minor

        reason = self.reason

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "org_id": org_id,
                "currency": currency,
                "purpose": purpose,
                "amount_minor": amount_minor,
                "balance_after_minor": balance_after_minor,
                "reason": reason,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        org_id = UUID(d.pop("org_id"))

        currency = d.pop("currency")

        purpose = d.pop("purpose")

        amount_minor = d.pop("amount_minor")

        balance_after_minor = d.pop("balance_after_minor")

        reason = d.pop("reason")

        wallet_correction = cls(
            org_id=org_id,
            currency=currency,
            purpose=purpose,
            amount_minor=amount_minor,
            balance_after_minor=balance_after_minor,
            reason=reason,
        )

        return wallet_correction
