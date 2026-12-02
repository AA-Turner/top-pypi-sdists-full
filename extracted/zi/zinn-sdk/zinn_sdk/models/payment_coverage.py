from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.money_amount import MoneyAmount


T = TypeVar("T", bound="PaymentCoverage")


@_attrs_define
class PaymentCoverage:
    """What one payment covers on a subscription, computed from the live paid-through date (a payment always applies to
    wherever the period is now).

        Attributes:
            debt_paid (MoneyAmount): A money value — integer minor units + an ISO 4217 code (CLAUDE.md §2.8).
            subscription_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            covers_from (datetime.datetime):
            covers_to (datetime.datetime):
            periods (int):
            periods_owed_before (int):
            periods_owed_after (int):
            amount_owed_after (MoneyAmount): A money value — integer minor units + an ISO 4217 code (CLAUDE.md §2.8).
            services_resume (bool): Whether the services come back once this payment lands.
            owed_until (datetime.datetime): The date the subscription is paid through once everything owed is paid.
    """

    debt_paid: MoneyAmount
    subscription_id: UUID
    covers_from: datetime.datetime
    covers_to: datetime.datetime
    periods: int
    periods_owed_before: int
    periods_owed_after: int
    amount_owed_after: MoneyAmount
    services_resume: bool
    owed_until: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        debt_paid = self.debt_paid.to_dict()

        subscription_id = str(self.subscription_id)

        covers_from = self.covers_from.isoformat()

        covers_to = self.covers_to.isoformat()

        periods = self.periods

        periods_owed_before = self.periods_owed_before

        periods_owed_after = self.periods_owed_after

        amount_owed_after = self.amount_owed_after.to_dict()

        services_resume = self.services_resume

        owed_until = self.owed_until.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "debt_paid": debt_paid,
                "subscription_id": subscription_id,
                "covers_from": covers_from,
                "covers_to": covers_to,
                "periods": periods,
                "periods_owed_before": periods_owed_before,
                "periods_owed_after": periods_owed_after,
                "amount_owed_after": amount_owed_after,
                "services_resume": services_resume,
                "owed_until": owed_until,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.money_amount import MoneyAmount  # noqa: PLC0415

        d = dict(src_dict)
        debt_paid = MoneyAmount.from_dict(d.pop("debt_paid"))

        subscription_id = UUID(d.pop("subscription_id"))

        covers_from = datetime.datetime.fromisoformat(d.pop("covers_from"))

        covers_to = datetime.datetime.fromisoformat(d.pop("covers_to"))

        periods = d.pop("periods")

        periods_owed_before = d.pop("periods_owed_before")

        periods_owed_after = d.pop("periods_owed_after")

        amount_owed_after = MoneyAmount.from_dict(d.pop("amount_owed_after"))

        services_resume = d.pop("services_resume")

        owed_until = datetime.datetime.fromisoformat(d.pop("owed_until"))

        payment_coverage = cls(
            debt_paid=debt_paid,
            subscription_id=subscription_id,
            covers_from=covers_from,
            covers_to=covers_to,
            periods=periods,
            periods_owed_before=periods_owed_before,
            periods_owed_after=periods_owed_after,
            amount_owed_after=amount_owed_after,
            services_resume=services_resume,
            owed_until=owed_until,
        )

        payment_coverage.additional_properties = d
        return payment_coverage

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
