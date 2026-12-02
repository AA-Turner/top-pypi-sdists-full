from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="ComputeSpendCap")


@_attrs_define
class ComputeSpendCap:
    """
    Attributes:
        monthly_cap_minor (int | None): The organisation's monthly limit on server usage (pay-by-the-hour hours plus
            traffic over a server's allowance). `null` = no limit.
        currency (str): The organisation's billing currency.
        month_to_date_minor (int): What the organisation's servers have used so far this month, in `currency` — the
            figure the limit is compared against. Equals `metered_minor` + `bandwidth_overage_minor`.
        metered_minor (int): Pay-by-the-hour usage rated so far this month, in `currency`.
        bandwidth_overage_minor (int): Traffic over the servers' monthly allowances so far this month, in `currency`
            (accrued, whether or not a charge has been taken for it yet).
    """

    monthly_cap_minor: int | None
    currency: str
    month_to_date_minor: int
    metered_minor: int
    bandwidth_overage_minor: int

    def to_dict(self) -> dict[str, Any]:
        monthly_cap_minor: int | None
        monthly_cap_minor = self.monthly_cap_minor

        currency = self.currency

        month_to_date_minor = self.month_to_date_minor

        metered_minor = self.metered_minor

        bandwidth_overage_minor = self.bandwidth_overage_minor

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "monthly_cap_minor": monthly_cap_minor,
                "currency": currency,
                "month_to_date_minor": month_to_date_minor,
                "metered_minor": metered_minor,
                "bandwidth_overage_minor": bandwidth_overage_minor,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_monthly_cap_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        monthly_cap_minor = _parse_monthly_cap_minor(d.pop("monthly_cap_minor"))

        currency = d.pop("currency")

        month_to_date_minor = d.pop("month_to_date_minor")

        metered_minor = d.pop("metered_minor")

        bandwidth_overage_minor = d.pop("bandwidth_overage_minor")

        compute_spend_cap = cls(
            monthly_cap_minor=monthly_cap_minor,
            currency=currency,
            month_to_date_minor=month_to_date_minor,
            metered_minor=metered_minor,
            bandwidth_overage_minor=bandwidth_overage_minor,
        )

        return compute_spend_cap
