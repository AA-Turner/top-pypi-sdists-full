from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.overage_charge_attempt_outcome import OverageChargeAttemptOutcome

T = TypeVar("T", bound="OverageChargeAttempt")


@_attrs_define
class OverageChargeAttempt:
    """One threshold charge raised against a machine for one metering period.

    Attributes:
        threshold_minor (int): The rung this settles — the accrued total the ladder fired at.
        amount_minor (int): What was charged: the accrued total minus everything already settled, so a machine that
            crosses two rungs between polls pays each rung's share exactly once.
        currency (str):
        outcome (OverageChargeAttemptOutcome): ⛔ Only `declined` stops a machine. `action_required` is an authentication
            challenge the customer has been asked to complete and `no_mandate` is an account with no chargeable card by
            construction — neither is a customer who has refused to pay, and stopping either would be stopping somebody who
            has done nothing wrong.
        detail (str): Why, in a sentence, or `""`.
        created_at (datetime.datetime):
    """

    threshold_minor: int
    amount_minor: int
    currency: str
    outcome: OverageChargeAttemptOutcome
    detail: str
    created_at: datetime.datetime

    def to_dict(self) -> dict[str, Any]:
        threshold_minor = self.threshold_minor

        amount_minor = self.amount_minor

        currency = self.currency

        outcome = self.outcome.value

        detail = self.detail

        created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "threshold_minor": threshold_minor,
                "amount_minor": amount_minor,
                "currency": currency,
                "outcome": outcome,
                "detail": detail,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        threshold_minor = d.pop("threshold_minor")

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        outcome = OverageChargeAttemptOutcome(d.pop("outcome"))

        detail = d.pop("detail")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        overage_charge_attempt = cls(
            threshold_minor=threshold_minor,
            amount_minor=amount_minor,
            currency=currency,
            outcome=outcome,
            detail=detail,
            created_at=created_at,
        )

        return overage_charge_attempt
