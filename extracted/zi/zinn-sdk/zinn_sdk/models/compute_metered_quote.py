from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="ComputeMeteredQuote")


@_attrs_define
class ComputeMeteredQuote:
    """
    Attributes:
        monthly_price_minor (int): The machine alone, for a whole month.
        care_monthly_price_minor (int | None): Managed care for a whole month; null when it was not asked for.
        monthly_cap_minor (int): The machine plus managed care: the most a calendar month can cost. A started hour costs
            this divided by 730, rounded up.
        currency (str): The account's billing currency.
        required_minor (int): The balance needed before the machine is built.
    """

    monthly_price_minor: int
    care_monthly_price_minor: int | None
    monthly_cap_minor: int
    currency: str
    required_minor: int

    def to_dict(self) -> dict[str, Any]:
        monthly_price_minor = self.monthly_price_minor

        care_monthly_price_minor: int | None
        care_monthly_price_minor = self.care_monthly_price_minor

        monthly_cap_minor = self.monthly_cap_minor

        currency = self.currency

        required_minor = self.required_minor

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "monthly_price_minor": monthly_price_minor,
                "care_monthly_price_minor": care_monthly_price_minor,
                "monthly_cap_minor": monthly_cap_minor,
                "currency": currency,
                "required_minor": required_minor,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        monthly_price_minor = d.pop("monthly_price_minor")

        def _parse_care_monthly_price_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        care_monthly_price_minor = _parse_care_monthly_price_minor(d.pop("care_monthly_price_minor"))

        monthly_cap_minor = d.pop("monthly_cap_minor")

        currency = d.pop("currency")

        required_minor = d.pop("required_minor")

        compute_metered_quote = cls(
            monthly_price_minor=monthly_price_minor,
            care_monthly_price_minor=care_monthly_price_minor,
            monthly_cap_minor=monthly_cap_minor,
            currency=currency,
            required_minor=required_minor,
        )

        return compute_metered_quote
