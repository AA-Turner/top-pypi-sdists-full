from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="WalletUpcomingTotal")


@_attrs_define
class WalletUpcomingTotal:
    """
    Attributes:
        currency (str):
        due_minor (int):
        balance_minor (int): The balance these charges are paid from, as the renewal itself draws it. For `wallet` that
            is the account-credit balance, or, for an account under a reseller, the balance held with that reseller. Credit
            already set aside for an unpaid renewal is not taken off, because that renewal is one of the charges listed.
        shortfall_minor (int):
        count (int):
    """

    currency: str
    due_minor: int
    balance_minor: int
    shortfall_minor: int
    count: int

    def to_dict(self) -> dict[str, Any]:
        currency = self.currency

        due_minor = self.due_minor

        balance_minor = self.balance_minor

        shortfall_minor = self.shortfall_minor

        count = self.count

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "currency": currency,
                "due_minor": due_minor,
                "balance_minor": balance_minor,
                "shortfall_minor": shortfall_minor,
                "count": count,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        currency = d.pop("currency")

        due_minor = d.pop("due_minor")

        balance_minor = d.pop("balance_minor")

        shortfall_minor = d.pop("shortfall_minor")

        count = d.pop("count")

        wallet_upcoming_total = cls(
            currency=currency,
            due_minor=due_minor,
            balance_minor=balance_minor,
            shortfall_minor=shortfall_minor,
            count=count,
        )

        return wallet_upcoming_total
