from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="TimeBillingRunActual")


@_attrs_define
class TimeBillingRunActual:
    """What this run actually consumed, derived from the time entries rather than read off the run's stored columns — so a
    divergence is visible on the screen.

        Attributes:
            minutes (int | Unset):
            amount_minor (int | Unset):
            entries (int | Unset):
            fixed_price_entries (int | Unset):
    """

    minutes: int | Unset = UNSET
    amount_minor: int | Unset = UNSET
    entries: int | Unset = UNSET
    fixed_price_entries: int | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        minutes = self.minutes

        amount_minor = self.amount_minor

        entries = self.entries

        fixed_price_entries = self.fixed_price_entries

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if minutes is not UNSET:
            field_dict["minutes"] = minutes
        if amount_minor is not UNSET:
            field_dict["amount_minor"] = amount_minor
        if entries is not UNSET:
            field_dict["entries"] = entries
        if fixed_price_entries is not UNSET:
            field_dict["fixed_price_entries"] = fixed_price_entries

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        minutes = d.pop("minutes", UNSET)

        amount_minor = d.pop("amount_minor", UNSET)

        entries = d.pop("entries", UNSET)

        fixed_price_entries = d.pop("fixed_price_entries", UNSET)

        time_billing_run_actual = cls(
            minutes=minutes,
            amount_minor=amount_minor,
            entries=entries,
            fixed_price_entries=fixed_price_entries,
        )

        return time_billing_run_actual
