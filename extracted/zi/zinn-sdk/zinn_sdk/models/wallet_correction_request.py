from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.wallet_correction_request_purpose import WalletCorrectionRequestPurpose
from ..types import UNSET, Unset

T = TypeVar("T", bound="WalletCorrectionRequest")


@_attrs_define
class WalletCorrectionRequest:
    """A staff correction of a credit grant (⚖️ owner ruling 2026-09-08).

    Attributes:
        amount_minor (int): The amount to REMOVE, in minor units, and it is **positive**. ⛔ Deliberately not a signed
            field shared with the grant endpoint: a sign is one character, invisible in a request log and in a review diff,
            and the two directions are "give this customer money" and "take money off this customer".
        currency (str): ISO 4217 currency code (money is minor units + this code — CLAUDE.md §2.8). Example: USD.
        reason (str): Why. ⛔ Required, and it has two readers rather than one — the audit row, and the **customer**, who
            receives it in the e-mail this movement sends.
        purpose (WalletCorrectionRequestPurpose | Unset): Which purse. ⛔ Only the ledger-backed purses are correctable
            here; `ai` is delegated to its own meter in micros and correcting it here would compute against a balance this
            ledger does not hold. Default: WalletCorrectionRequestPurpose.GENERAL.
    """

    amount_minor: int
    currency: str
    reason: str
    purpose: WalletCorrectionRequestPurpose | Unset = WalletCorrectionRequestPurpose.GENERAL

    def to_dict(self) -> dict[str, Any]:
        amount_minor = self.amount_minor

        currency = self.currency

        reason = self.reason

        purpose: str | Unset = UNSET
        if not isinstance(self.purpose, Unset):
            purpose = self.purpose.value

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "amount_minor": amount_minor,
                "currency": currency,
                "reason": reason,
            }
        )
        if purpose is not UNSET:
            field_dict["purpose"] = purpose

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        reason = d.pop("reason")

        _purpose = d.pop("purpose", UNSET)
        purpose: WalletCorrectionRequestPurpose | Unset
        if isinstance(_purpose, Unset):
            purpose = UNSET
        else:
            purpose = WalletCorrectionRequestPurpose(_purpose)

        wallet_correction_request = cls(
            amount_minor=amount_minor,
            currency=currency,
            reason=reason,
            purpose=purpose,
        )

        return wallet_correction_request
