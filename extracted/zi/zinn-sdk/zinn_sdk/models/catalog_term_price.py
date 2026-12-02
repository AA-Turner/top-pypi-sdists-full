from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.catalog_term_price_term_months import CatalogTermPriceTermMonths

T = TypeVar("T", bound="CatalogTermPrice")


@_attrs_define
class CatalogTermPrice:
    """
    Attributes:
        term_months (CatalogTermPriceTermMonths):
        interval (str): The billing interval the subscription this term buys runs on — `monthly` for a prepaid term,
            `annual` where the plan publishes an annual price that is cheaper.
        periods (int): How many whole periods of `interval` the term pays for.
        amount_minor (int): The total charged for the term, in integer minor units — the number an order of this term is
            charged, to the unit.
        currency (str):
        discount_bps (int): The multi-month discount applied, in basis points off the total (500 = 5%). `0` where a
            published price decided it. Stated so a saving can be shown — never so a client can recompute the total, which
            is `amount_minor`.
    """

    term_months: CatalogTermPriceTermMonths
    interval: str
    periods: int
    amount_minor: int
    currency: str
    discount_bps: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        term_months = self.term_months.value

        interval = self.interval

        periods = self.periods

        amount_minor = self.amount_minor

        currency = self.currency

        discount_bps = self.discount_bps

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "term_months": term_months,
                "interval": interval,
                "periods": periods,
                "amount_minor": amount_minor,
                "currency": currency,
                "discount_bps": discount_bps,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        term_months = CatalogTermPriceTermMonths(d.pop("term_months"))

        interval = d.pop("interval")

        periods = d.pop("periods")

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        discount_bps = d.pop("discount_bps")

        catalog_term_price = cls(
            term_months=term_months,
            interval=interval,
            periods=periods,
            amount_minor=amount_minor,
            currency=currency,
            discount_bps=discount_bps,
        )

        catalog_term_price.additional_properties = d
        return catalog_term_price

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
