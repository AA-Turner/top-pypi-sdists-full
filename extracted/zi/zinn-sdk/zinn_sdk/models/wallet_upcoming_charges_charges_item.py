from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.wallet_upcoming_charges_charges_item_balance import WalletUpcomingChargesChargesItemBalance
from ..models.wallet_upcoming_charges_charges_item_kind import WalletUpcomingChargesChargesItemKind

T = TypeVar("T", bound="WalletUpcomingChargesChargesItem")


@_attrs_define
class WalletUpcomingChargesChargesItem:
    """
    Attributes:
        kind (WalletUpcomingChargesChargesItemKind):
        balance (WalletUpcomingChargesChargesItemBalance):
        subject (str): The plan name or phone number the charge is for.
        amount_minor (int):
        currency (str):
        due_at (datetime.datetime):
        estimate (bool): List price before tax and coupons, not the exact debit.
        card_fallback (bool): When the balance is short the rest is charged to a saved card.
    """

    kind: WalletUpcomingChargesChargesItemKind
    balance: WalletUpcomingChargesChargesItemBalance
    subject: str
    amount_minor: int
    currency: str
    due_at: datetime.datetime
    estimate: bool
    card_fallback: bool

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        balance = self.balance.value

        subject = self.subject

        amount_minor = self.amount_minor

        currency = self.currency

        due_at = self.due_at.isoformat()

        estimate = self.estimate

        card_fallback = self.card_fallback

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "kind": kind,
                "balance": balance,
                "subject": subject,
                "amount_minor": amount_minor,
                "currency": currency,
                "due_at": due_at,
                "estimate": estimate,
                "card_fallback": card_fallback,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = WalletUpcomingChargesChargesItemKind(d.pop("kind"))

        balance = WalletUpcomingChargesChargesItemBalance(d.pop("balance"))

        subject = d.pop("subject")

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        due_at = datetime.datetime.fromisoformat(d.pop("due_at"))

        estimate = d.pop("estimate")

        card_fallback = d.pop("card_fallback")

        wallet_upcoming_charges_charges_item = cls(
            kind=kind,
            balance=balance,
            subject=subject,
            amount_minor=amount_minor,
            currency=currency,
            due_at=due_at,
            estimate=estimate,
            card_fallback=card_fallback,
        )

        return wallet_upcoming_charges_charges_item
