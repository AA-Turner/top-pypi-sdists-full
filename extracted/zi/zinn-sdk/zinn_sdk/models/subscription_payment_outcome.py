from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.subscription_payment_outcome_outcome import SubscriptionPaymentOutcomeOutcome

T = TypeVar("T", bound="SubscriptionPaymentOutcome")


@_attrs_define
class SubscriptionPaymentOutcome:
    """
    Attributes:
        at (datetime.datetime):
        covered_from (datetime.datetime):
        covered_to (datetime.datetime):
        outcome (SubscriptionPaymentOutcomeOutcome): `extended`: paid through a future date. `still_lapsed`: the date
            moved but is still in the past (or a recorded debt keeps the services paused), so services stay paused.
            `not_moved`: the date did not move. `debt_paid` (GAP-9): the payment settled a recorded debt and the
            subscription is paid through a future date.
    """

    at: datetime.datetime
    covered_from: datetime.datetime
    covered_to: datetime.datetime
    outcome: SubscriptionPaymentOutcomeOutcome
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        at = self.at.isoformat()

        covered_from = self.covered_from.isoformat()

        covered_to = self.covered_to.isoformat()

        outcome = self.outcome.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "at": at,
                "covered_from": covered_from,
                "covered_to": covered_to,
                "outcome": outcome,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        at = datetime.datetime.fromisoformat(d.pop("at"))

        covered_from = datetime.datetime.fromisoformat(d.pop("covered_from"))

        covered_to = datetime.datetime.fromisoformat(d.pop("covered_to"))

        outcome = SubscriptionPaymentOutcomeOutcome(d.pop("outcome"))

        subscription_payment_outcome = cls(
            at=at,
            covered_from=covered_from,
            covered_to=covered_to,
            outcome=outcome,
        )

        subscription_payment_outcome.additional_properties = d
        return subscription_payment_outcome

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
