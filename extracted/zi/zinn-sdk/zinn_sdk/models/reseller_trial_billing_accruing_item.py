from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ResellerTrialBillingAccruingItem")


@_attrs_define
class ResellerTrialBillingAccruingItem:
    """
    Attributes:
        currency (str):
        amount_minor (int): Integer minor units of `currency`.
        line_count (int):
    """

    currency: str
    amount_minor: int
    line_count: int

    def to_dict(self) -> dict[str, Any]:
        currency = self.currency

        amount_minor = self.amount_minor

        line_count = self.line_count

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "currency": currency,
                "amount_minor": amount_minor,
                "line_count": line_count,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        currency = d.pop("currency")

        amount_minor = d.pop("amount_minor")

        line_count = d.pop("line_count")

        reseller_trial_billing_accruing_item = cls(
            currency=currency,
            amount_minor=amount_minor,
            line_count=line_count,
        )

        return reseller_trial_billing_accruing_item
