from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.reseller_currency import ResellerCurrency


T = TypeVar("T", bound="ResellerCurrencyPolicy")


@_attrs_define
class ResellerCurrencyPolicy:
    """
    Attributes:
        currencies (list[ResellerCurrency]):
        offers_all (bool): You have made no choice, so your clients get every currency.
        offered_count (int):
        total_count (int):
        default_currency (str): What a client is quoted in before they choose. Empty means the platform answer — their
            own inference, then USD.
        sell_in_currency (str): What **you** are priced and settled in, resolved — never empty, and never disclosed to
            your clients.
        switcher (bool): Whether the currency control renders in your clients' panel at all. `false` quotes every client
            in `default_currency`.
    """

    currencies: list[ResellerCurrency]
    offers_all: bool
    offered_count: int
    total_count: int
    default_currency: str
    sell_in_currency: str
    switcher: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        currencies = []
        for currencies_item_data in self.currencies:
            currencies_item = currencies_item_data.to_dict()
            currencies.append(currencies_item)

        offers_all = self.offers_all

        offered_count = self.offered_count

        total_count = self.total_count

        default_currency = self.default_currency

        sell_in_currency = self.sell_in_currency

        switcher = self.switcher

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "currencies": currencies,
                "offers_all": offers_all,
                "offered_count": offered_count,
                "total_count": total_count,
                "default_currency": default_currency,
                "sell_in_currency": sell_in_currency,
                "switcher": switcher,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.reseller_currency import ResellerCurrency  # noqa: PLC0415

        d = dict(src_dict)
        currencies = []
        _currencies = d.pop("currencies")
        for currencies_item_data in _currencies:
            currencies_item = ResellerCurrency.from_dict(currencies_item_data)

            currencies.append(currencies_item)

        offers_all = d.pop("offers_all")

        offered_count = d.pop("offered_count")

        total_count = d.pop("total_count")

        default_currency = d.pop("default_currency")

        sell_in_currency = d.pop("sell_in_currency")

        switcher = d.pop("switcher")

        reseller_currency_policy = cls(
            currencies=currencies,
            offers_all=offers_all,
            offered_count=offered_count,
            total_count=total_count,
            default_currency=default_currency,
            sell_in_currency=sell_in_currency,
            switcher=switcher,
        )

        reseller_currency_policy.additional_properties = d
        return reseller_currency_policy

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
