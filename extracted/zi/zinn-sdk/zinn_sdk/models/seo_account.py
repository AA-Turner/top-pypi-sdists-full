from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_account_currency import SeoAccountCurrency
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.seo_account_forecast import SeoAccountForecast
    from ..models.seo_account_holds import SeoAccountHolds
    from ..models.seo_account_packs_item import SeoAccountPacksItem
    from ..models.seo_account_settings import SeoAccountSettings
    from ..models.seo_account_site import SeoAccountSite
    from ..models.seo_account_unit_prices_item import SeoAccountUnitPricesItem


T = TypeVar("T", bound="SeoAccount")


@_attrs_define
class SeoAccount:
    """
    Attributes:
        org_id (UUID):
        currency (SeoAccountCurrency):
        balance_micros (int): Zinn® credit balance, USD micros.
        is_low (bool):
        is_empty (bool):
        forecast (SeoAccountForecast):
        holds (SeoAccountHolds):
        unit_prices (list[SeoAccountUnitPricesItem]):
        site (SeoAccountSite):
        settings (SeoAccountSettings): The organization's auto top-up settings (as `getAiCredits` returns them).
        packs (list[SeoAccountPacksItem]): The Zinn® credit packs on sale (as `getAiCredits` returns them).
        buy_url (str): Where "Buy credits" opens — in a new tab. It names the organisation the site spends from
            (`?org=<org_id>`), so the app opens on that account even when the person last used another one.
        related_keywords_price_micros (int | Unset): / A101: what the related-searches add-on on keyword research costs,
            USD micros, from the one price table the dashboard's quote reads.
    """

    org_id: UUID
    currency: SeoAccountCurrency
    balance_micros: int
    is_low: bool
    is_empty: bool
    forecast: SeoAccountForecast
    holds: SeoAccountHolds
    unit_prices: list[SeoAccountUnitPricesItem]
    site: SeoAccountSite
    settings: SeoAccountSettings
    packs: list[SeoAccountPacksItem]
    buy_url: str
    related_keywords_price_micros: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        org_id = str(self.org_id)

        currency = self.currency.value

        balance_micros = self.balance_micros

        is_low = self.is_low

        is_empty = self.is_empty

        forecast = self.forecast.to_dict()

        holds = self.holds.to_dict()

        unit_prices = []
        for unit_prices_item_data in self.unit_prices:
            unit_prices_item = unit_prices_item_data.to_dict()
            unit_prices.append(unit_prices_item)

        site = self.site.to_dict()

        settings = self.settings.to_dict()

        packs = []
        for packs_item_data in self.packs:
            packs_item = packs_item_data.to_dict()
            packs.append(packs_item)

        buy_url = self.buy_url

        related_keywords_price_micros = self.related_keywords_price_micros

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "org_id": org_id,
                "currency": currency,
                "balance_micros": balance_micros,
                "is_low": is_low,
                "is_empty": is_empty,
                "forecast": forecast,
                "holds": holds,
                "unit_prices": unit_prices,
                "site": site,
                "settings": settings,
                "packs": packs,
                "buy_url": buy_url,
            }
        )
        if related_keywords_price_micros is not UNSET:
            field_dict["related_keywords_price_micros"] = related_keywords_price_micros

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_account_forecast import SeoAccountForecast  # noqa: PLC0415
        from ..models.seo_account_holds import SeoAccountHolds  # noqa: PLC0415
        from ..models.seo_account_packs_item import SeoAccountPacksItem  # noqa: PLC0415
        from ..models.seo_account_settings import SeoAccountSettings  # noqa: PLC0415
        from ..models.seo_account_site import SeoAccountSite  # noqa: PLC0415
        from ..models.seo_account_unit_prices_item import SeoAccountUnitPricesItem  # noqa: PLC0415

        d = dict(src_dict)
        org_id = UUID(d.pop("org_id"))

        currency = SeoAccountCurrency(d.pop("currency"))

        balance_micros = d.pop("balance_micros")

        is_low = d.pop("is_low")

        is_empty = d.pop("is_empty")

        forecast = SeoAccountForecast.from_dict(d.pop("forecast"))

        holds = SeoAccountHolds.from_dict(d.pop("holds"))

        unit_prices = []
        _unit_prices = d.pop("unit_prices")
        for unit_prices_item_data in _unit_prices:
            unit_prices_item = SeoAccountUnitPricesItem.from_dict(unit_prices_item_data)

            unit_prices.append(unit_prices_item)

        site = SeoAccountSite.from_dict(d.pop("site"))

        settings = SeoAccountSettings.from_dict(d.pop("settings"))

        packs = []
        _packs = d.pop("packs")
        for packs_item_data in _packs:
            packs_item = SeoAccountPacksItem.from_dict(packs_item_data)

            packs.append(packs_item)

        buy_url = d.pop("buy_url")

        related_keywords_price_micros = d.pop("related_keywords_price_micros", UNSET)

        seo_account = cls(
            org_id=org_id,
            currency=currency,
            balance_micros=balance_micros,
            is_low=is_low,
            is_empty=is_empty,
            forecast=forecast,
            holds=holds,
            unit_prices=unit_prices,
            site=site,
            settings=settings,
            packs=packs,
            buy_url=buy_url,
            related_keywords_price_micros=related_keywords_price_micros,
        )

        seo_account.additional_properties = d
        return seo_account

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
