from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdminResellerOffering")


@_attrs_define
class AdminResellerOffering:
    """
    Attributes:
        currencies (list[str]): What this reseller's clients are actually quoted in. Never empty.
        default_currency (str):
        sell_in_currency (str): What the reseller is settled in, resolved. Staff-only — it never appears on
            `/v1/branding`, which their clients read.
        currencies_restricted (bool):
        currency_switcher (bool):
        locales (list[str]):
        default_locale (str):
        locales_restricted (bool):
        language_switcher (bool):
        stored_currencies (list[str]): The reseller's own choice. **Empty means they offer everything** — not that they
            offer nothing.
        stored_locales (list[str]): The reseller's own choice. Empty means they offer every language.
        total_currencies (int): How many currencies the platform can charge in at all — the denominator, so a console
            can render "2 of 59". It is served rather than computed in the browser because the universe is a registry join a
            frontend cannot make: chargeable is (every gateway's presentment list) minus the policy-blocked ones. A console
            that reused `currencies.length` as its own denominator rendered "2 of 2" for every narrowed reseller, which is
            what "offers everything" looks like.
        total_locales (int): How many languages the platform ships — the denominator for `locales`.
        stored_default_currency (str): The reseller's own choice, which may be `""` meaning **automatic** — quote each
            client in whatever their location suggests. `default_currency` above is the RESOLVED value and is never empty,
            so an editor seeded from it writes an explicit currency for a reseller who was on automatic.
        stored_sell_in_currency (str): The reseller's own choice; `""` means the platform base currency.
    """

    currencies: list[str]
    default_currency: str
    sell_in_currency: str
    currencies_restricted: bool
    currency_switcher: bool
    locales: list[str]
    default_locale: str
    locales_restricted: bool
    language_switcher: bool
    stored_currencies: list[str]
    stored_locales: list[str]
    total_currencies: int
    total_locales: int
    stored_default_currency: str
    stored_sell_in_currency: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        currencies = self.currencies

        default_currency = self.default_currency

        sell_in_currency = self.sell_in_currency

        currencies_restricted = self.currencies_restricted

        currency_switcher = self.currency_switcher

        locales = self.locales

        default_locale = self.default_locale

        locales_restricted = self.locales_restricted

        language_switcher = self.language_switcher

        stored_currencies = self.stored_currencies

        stored_locales = self.stored_locales

        total_currencies = self.total_currencies

        total_locales = self.total_locales

        stored_default_currency = self.stored_default_currency

        stored_sell_in_currency = self.stored_sell_in_currency

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "currencies": currencies,
                "default_currency": default_currency,
                "sell_in_currency": sell_in_currency,
                "currencies_restricted": currencies_restricted,
                "currency_switcher": currency_switcher,
                "locales": locales,
                "default_locale": default_locale,
                "locales_restricted": locales_restricted,
                "language_switcher": language_switcher,
                "stored_currencies": stored_currencies,
                "stored_locales": stored_locales,
                "total_currencies": total_currencies,
                "total_locales": total_locales,
                "stored_default_currency": stored_default_currency,
                "stored_sell_in_currency": stored_sell_in_currency,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        currencies = cast(list[str], d.pop("currencies"))

        default_currency = d.pop("default_currency")

        sell_in_currency = d.pop("sell_in_currency")

        currencies_restricted = d.pop("currencies_restricted")

        currency_switcher = d.pop("currency_switcher")

        locales = cast(list[str], d.pop("locales"))

        default_locale = d.pop("default_locale")

        locales_restricted = d.pop("locales_restricted")

        language_switcher = d.pop("language_switcher")

        stored_currencies = cast(list[str], d.pop("stored_currencies"))

        stored_locales = cast(list[str], d.pop("stored_locales"))

        total_currencies = d.pop("total_currencies")

        total_locales = d.pop("total_locales")

        stored_default_currency = d.pop("stored_default_currency")

        stored_sell_in_currency = d.pop("stored_sell_in_currency")

        admin_reseller_offering = cls(
            currencies=currencies,
            default_currency=default_currency,
            sell_in_currency=sell_in_currency,
            currencies_restricted=currencies_restricted,
            currency_switcher=currency_switcher,
            locales=locales,
            default_locale=default_locale,
            locales_restricted=locales_restricted,
            language_switcher=language_switcher,
            stored_currencies=stored_currencies,
            stored_locales=stored_locales,
            total_currencies=total_currencies,
            total_locales=total_locales,
            stored_default_currency=stored_default_currency,
            stored_sell_in_currency=stored_sell_in_currency,
        )

        admin_reseller_offering.additional_properties = d
        return admin_reseller_offering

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
