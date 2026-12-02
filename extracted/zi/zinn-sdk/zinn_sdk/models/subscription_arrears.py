from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.subscription_arrears_state import SubscriptionArrearsState

if TYPE_CHECKING:
    from ..models.money_amount import MoneyAmount
    from ..models.subscription_debt import SubscriptionDebt
    from ..models.subscription_payment_outcome import SubscriptionPaymentOutcome


T = TypeVar("T", bound="SubscriptionArrears")


@_attrs_define
class SubscriptionArrears:
    """What a subscription in arrears still owes, and what its last payment covered (s1014 R40, docs/747 §2a). The debt is
    derived from `current_period_end`, never stored twice.

        Attributes:
            state (SubscriptionArrearsState): `behind`: billing periods are unpaid — services pause (or are paused) until
                every one is paid. `owing` (GAP-9): paid up and online, but a recorded debt is open; the next payment pays it
                first.
            debt (None | SubscriptionDebt): A recorded debt still open (GAP-9, docs/747 §2c): service the customer already
                had, brought back by staff while owed. Every order for this subscription's time carries it and pays it first.
                `null` when none.
            periods_owed (int):
            owed_from (datetime.datetime):
            owed_until (datetime.datetime):
            amount_owed (MoneyAmount): A money value — integer minor units + an ISO 4217 code (CLAUDE.md §2.8).
            unit_amount (MoneyAmount): A money value — integer minor units + an ISO 4217 code (CLAUDE.md §2.8).
            notice (bool): Whether the billing page shows the post-payment arrears banner to this org (the arrears-notice
                switch, BRIEF 28: off / internal / on).
            last_payment (None | SubscriptionPaymentOutcome): The most recent payment applied to this subscription, or
                `null`.
    """

    state: SubscriptionArrearsState
    debt: None | SubscriptionDebt
    periods_owed: int
    owed_from: datetime.datetime
    owed_until: datetime.datetime
    amount_owed: MoneyAmount
    unit_amount: MoneyAmount
    notice: bool
    last_payment: None | SubscriptionPaymentOutcome
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.subscription_debt import SubscriptionDebt  # noqa: PLC0415
        from ..models.subscription_payment_outcome import SubscriptionPaymentOutcome  # noqa: PLC0415

        state = self.state.value

        debt: dict[str, Any] | None
        if isinstance(self.debt, SubscriptionDebt):
            debt = self.debt.to_dict()
        else:
            debt = self.debt

        periods_owed = self.periods_owed

        owed_from = self.owed_from.isoformat()

        owed_until = self.owed_until.isoformat()

        amount_owed = self.amount_owed.to_dict()

        unit_amount = self.unit_amount.to_dict()

        notice = self.notice

        last_payment: dict[str, Any] | None
        if isinstance(self.last_payment, SubscriptionPaymentOutcome):
            last_payment = self.last_payment.to_dict()
        else:
            last_payment = self.last_payment

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "state": state,
                "debt": debt,
                "periods_owed": periods_owed,
                "owed_from": owed_from,
                "owed_until": owed_until,
                "amount_owed": amount_owed,
                "unit_amount": unit_amount,
                "notice": notice,
                "last_payment": last_payment,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.money_amount import MoneyAmount  # noqa: PLC0415
        from ..models.subscription_debt import SubscriptionDebt  # noqa: PLC0415
        from ..models.subscription_payment_outcome import SubscriptionPaymentOutcome  # noqa: PLC0415

        d = dict(src_dict)
        state = SubscriptionArrearsState(d.pop("state"))

        def _parse_debt(data: object) -> None | SubscriptionDebt:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                debt_type_0 = SubscriptionDebt.from_dict(data)

                return debt_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SubscriptionDebt, data)

        debt = _parse_debt(d.pop("debt"))

        periods_owed = d.pop("periods_owed")

        owed_from = datetime.datetime.fromisoformat(d.pop("owed_from"))

        owed_until = datetime.datetime.fromisoformat(d.pop("owed_until"))

        amount_owed = MoneyAmount.from_dict(d.pop("amount_owed"))

        unit_amount = MoneyAmount.from_dict(d.pop("unit_amount"))

        notice = d.pop("notice")

        def _parse_last_payment(data: object) -> None | SubscriptionPaymentOutcome:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                last_payment_type_0 = SubscriptionPaymentOutcome.from_dict(data)

                return last_payment_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SubscriptionPaymentOutcome, data)

        last_payment = _parse_last_payment(d.pop("last_payment"))

        subscription_arrears = cls(
            state=state,
            debt=debt,
            periods_owed=periods_owed,
            owed_from=owed_from,
            owed_until=owed_until,
            amount_owed=amount_owed,
            unit_amount=unit_amount,
            notice=notice,
            last_payment=last_payment,
        )

        subscription_arrears.additional_properties = d
        return subscription_arrears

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
