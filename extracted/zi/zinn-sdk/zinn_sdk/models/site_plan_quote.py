from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="SitePlanQuote")


@_attrs_define
class SitePlanQuote:
    """What a plan change costs, to the minor unit. ⛔ Every field is an integer in minor units (§2.8) — never a float,
    never a formatted string. `total_minor` is what will be taken and `credit_minor` is what will be returned as account
    balance; **at most one of them is ever non-zero**. They are reported separately rather than as one signed number
    because a screen that renders a negative total as a charge is a screen that took money for a refund.

        Attributes:
            currency (str): ISO 4217 currency code (money is minor units + this code — CLAUDE.md §2.8). Example: USD.
            current_price_minor (int): What the site's current plan costs for a whole period.
            new_price_minor (int): What the target plan costs for a whole period.
            unused_credit_minor (int): The unused remainder of the period already paid for, rounded in the customer's
                favour.
            new_period_minor (int): The target plan's charge for the remainder of the current period.
            net_minor (int): The difference before tax.
            tax_minor (int): Tax on the difference, computed for the organisation's own place of supply.
            total_minor (int): What will actually be taken. Zero when the change results in a credit.
            credit_minor (int): What will be returned as account balance. Zero when the change results in a charge.
            seconds_remaining (int): How much of the current period is left, which is what the proration divides.
            period_end (datetime.datetime | None): When the current period ends. Null when the subscription has no bounded
                period, in which case there is nothing to prorate against.
    """

    currency: str
    current_price_minor: int
    new_price_minor: int
    unused_credit_minor: int
    new_period_minor: int
    net_minor: int
    tax_minor: int
    total_minor: int
    credit_minor: int
    seconds_remaining: int
    period_end: datetime.datetime | None

    def to_dict(self) -> dict[str, Any]:
        currency = self.currency

        current_price_minor = self.current_price_minor

        new_price_minor = self.new_price_minor

        unused_credit_minor = self.unused_credit_minor

        new_period_minor = self.new_period_minor

        net_minor = self.net_minor

        tax_minor = self.tax_minor

        total_minor = self.total_minor

        credit_minor = self.credit_minor

        seconds_remaining = self.seconds_remaining

        period_end: None | str
        if isinstance(self.period_end, datetime.datetime):
            period_end = self.period_end.isoformat()
        else:
            period_end = self.period_end

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "currency": currency,
                "current_price_minor": current_price_minor,
                "new_price_minor": new_price_minor,
                "unused_credit_minor": unused_credit_minor,
                "new_period_minor": new_period_minor,
                "net_minor": net_minor,
                "tax_minor": tax_minor,
                "total_minor": total_minor,
                "credit_minor": credit_minor,
                "seconds_remaining": seconds_remaining,
                "period_end": period_end,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        currency = d.pop("currency")

        current_price_minor = d.pop("current_price_minor")

        new_price_minor = d.pop("new_price_minor")

        unused_credit_minor = d.pop("unused_credit_minor")

        new_period_minor = d.pop("new_period_minor")

        net_minor = d.pop("net_minor")

        tax_minor = d.pop("tax_minor")

        total_minor = d.pop("total_minor")

        credit_minor = d.pop("credit_minor")

        seconds_remaining = d.pop("seconds_remaining")

        def _parse_period_end(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                period_end_type_0 = datetime.datetime.fromisoformat(data)

                return period_end_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        period_end = _parse_period_end(d.pop("period_end"))

        site_plan_quote = cls(
            currency=currency,
            current_price_minor=current_price_minor,
            new_price_minor=new_price_minor,
            unused_credit_minor=unused_credit_minor,
            new_period_minor=new_period_minor,
            net_minor=net_minor,
            tax_minor=tax_minor,
            total_minor=total_minor,
            credit_minor=credit_minor,
            seconds_remaining=seconds_remaining,
            period_end=period_end,
        )

        return site_plan_quote
