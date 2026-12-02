from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="ResellerCurrencyWrite")


@_attrs_define
class ResellerCurrencyWrite:
    """
    Attributes:
        currencies (list[str] | Unset): Replaces the list your clients may be quoted in. An empty array returns you to
            offering every currency we can charge.
        default_currency (str | Unset): Empty returns to the platform answer. Must be one you offer.
        sell_in_currency (str | Unset): Empty returns to the platform base currency. Deliberately not required to be one
            of `currencies`.
        switcher (bool | Unset): Whether the currency control renders in your clients' panel.
    """

    currencies: list[str] | Unset = UNSET
    default_currency: str | Unset = UNSET
    sell_in_currency: str | Unset = UNSET
    switcher: bool | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        currencies: list[str] | Unset = UNSET
        if not isinstance(self.currencies, Unset):
            currencies = self.currencies

        default_currency = self.default_currency

        sell_in_currency = self.sell_in_currency

        switcher = self.switcher

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if currencies is not UNSET:
            field_dict["currencies"] = currencies
        if default_currency is not UNSET:
            field_dict["default_currency"] = default_currency
        if sell_in_currency is not UNSET:
            field_dict["sell_in_currency"] = sell_in_currency
        if switcher is not UNSET:
            field_dict["switcher"] = switcher

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        currencies = cast(list[str], d.pop("currencies", UNSET))

        default_currency = d.pop("default_currency", UNSET)

        sell_in_currency = d.pop("sell_in_currency", UNSET)

        switcher = d.pop("switcher", UNSET)

        reseller_currency_write = cls(
            currencies=currencies,
            default_currency=default_currency,
            sell_in_currency=sell_in_currency,
            switcher=switcher,
        )

        return reseller_currency_write
