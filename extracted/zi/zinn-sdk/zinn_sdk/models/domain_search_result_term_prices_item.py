from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="DomainSearchResultTermPricesItem")


@_attrs_define
class DomainSearchResultTermPricesItem:
    """
    Attributes:
        years (int):
        amount_minor (int):
        currency (str):
        included_amount_minor (int | Unset): CHKWALK r32: the same term's total when the plan's free domain year is
            spent on it (one year free, years 2..N charged, exactly what the basket charges an included line). A card that
            shows the "free for the first year" note prints this figure, never `amount_minor`, so it equals the cart line.
    """

    years: int
    amount_minor: int
    currency: str
    included_amount_minor: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        years = self.years

        amount_minor = self.amount_minor

        currency = self.currency

        included_amount_minor = self.included_amount_minor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "years": years,
                "amount_minor": amount_minor,
                "currency": currency,
            }
        )
        if included_amount_minor is not UNSET:
            field_dict["included_amount_minor"] = included_amount_minor

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        years = d.pop("years")

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        included_amount_minor = d.pop("included_amount_minor", UNSET)

        domain_search_result_term_prices_item = cls(
            years=years,
            amount_minor=amount_minor,
            currency=currency,
            included_amount_minor=included_amount_minor,
        )

        domain_search_result_term_prices_item.additional_properties = d
        return domain_search_result_term_prices_item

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
