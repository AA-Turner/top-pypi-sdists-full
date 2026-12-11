from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.content_run_schedule_quote_basis import ContentRunScheduleQuoteBasis
from ..models.content_run_schedule_quote_funding import ContentRunScheduleQuoteFunding

T = TypeVar("T", bound="ContentRunScheduleQuote")


@_attrs_define
class ContentRunScheduleQuote:
    """What one posting schedule costs, before it is saved. One firing writes one article and gives it to every site, so
    `per_run_micros` does not grow with the site count; `per_month_micros` is `per_run_micros * runs_per_month`. USD
    micros (1 USD = 1,000,000), never a float.

        Attributes:
            per_run_micros (int):
            per_month_micros (int):
            runs_per_month (int):
            interval_hours (int):
            basis (ContentRunScheduleQuoteBasis): `history` is the median of this organisation's last charged articles;
                `price_list` is an estimate from the cheapest verified model for an org with no history yet; `own_key` means
                every provider runs on the customer's own key.
            funding (ContentRunScheduleQuoteFunding):
            currency (str):
            in_good_standing (bool):
    """

    per_run_micros: int
    per_month_micros: int
    runs_per_month: int
    interval_hours: int
    basis: ContentRunScheduleQuoteBasis
    funding: ContentRunScheduleQuoteFunding
    currency: str
    in_good_standing: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        per_run_micros = self.per_run_micros

        per_month_micros = self.per_month_micros

        runs_per_month = self.runs_per_month

        interval_hours = self.interval_hours

        basis = self.basis.value

        funding = self.funding.value

        currency = self.currency

        in_good_standing = self.in_good_standing

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "per_run_micros": per_run_micros,
                "per_month_micros": per_month_micros,
                "runs_per_month": runs_per_month,
                "interval_hours": interval_hours,
                "basis": basis,
                "funding": funding,
                "currency": currency,
                "in_good_standing": in_good_standing,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        per_run_micros = d.pop("per_run_micros")

        per_month_micros = d.pop("per_month_micros")

        runs_per_month = d.pop("runs_per_month")

        interval_hours = d.pop("interval_hours")

        basis = ContentRunScheduleQuoteBasis(d.pop("basis"))

        funding = ContentRunScheduleQuoteFunding(d.pop("funding"))

        currency = d.pop("currency")

        in_good_standing = d.pop("in_good_standing")

        content_run_schedule_quote = cls(
            per_run_micros=per_run_micros,
            per_month_micros=per_month_micros,
            runs_per_month=runs_per_month,
            interval_hours=interval_hours,
            basis=basis,
            funding=funding,
            currency=currency,
            in_good_standing=in_good_standing,
        )

        content_run_schedule_quote.additional_properties = d
        return content_run_schedule_quote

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
