from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_autopilot_sale_offer_interval import SeoAutopilotSaleOfferInterval
from ..models.seo_autopilot_sale_offer_kind import SeoAutopilotSaleOfferKind
from ..models.seo_autopilot_sale_offer_niche import SeoAutopilotSaleOfferNiche

T = TypeVar("T", bound="SeoAutopilotSaleOffer")


@_attrs_define
class SeoAutopilotSaleOffer:
    """
    Attributes:
        code (str):
        name (str):
        description (str):
        price_minor (int): The price in minor units (the minimum, when `custom_amount` is true).
        currency (str):
        interval (SeoAutopilotSaleOfferInterval):
        niche (SeoAutopilotSaleOfferNiche): `adult_gambling` rows are the adult / gambling variants (+30%).
        kind (SeoAutopilotSaleOfferKind): `plan` is a base SEO Autopilot plan, `package` a link package, `bundle` a
            managed SEO bundle (Boost/Growth/Pro/Authority, monthly or one month), `addon` a one-off add-on bought on top of
            a plan (`seo_addon_*`: extra guest posts, citations and the like; also the one-off site audit `seo_site_audit`
            and the fix packs `seo_fix_pack_small` / `seo_fix_pack_full`). Readers must show an `addon` as an add-on, never
            as a plan, and must skip a kind they do not know.
        custom_amount (bool): True for the custom budget row, whose amount the customer chooses at checkout.
        on_sale (bool): Always true; a row that is not on sale is not listed.
        checkout_url (str): The Zinn Digital® checkout for this row, with `source=zinnhub`.
    """

    code: str
    name: str
    description: str
    price_minor: int
    currency: str
    interval: SeoAutopilotSaleOfferInterval
    niche: SeoAutopilotSaleOfferNiche
    kind: SeoAutopilotSaleOfferKind
    custom_amount: bool
    on_sale: bool
    checkout_url: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        name = self.name

        description = self.description

        price_minor = self.price_minor

        currency = self.currency

        interval = self.interval.value

        niche = self.niche.value

        kind = self.kind.value

        custom_amount = self.custom_amount

        on_sale = self.on_sale

        checkout_url = self.checkout_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "name": name,
                "description": description,
                "price_minor": price_minor,
                "currency": currency,
                "interval": interval,
                "niche": niche,
                "kind": kind,
                "custom_amount": custom_amount,
                "on_sale": on_sale,
                "checkout_url": checkout_url,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        name = d.pop("name")

        description = d.pop("description")

        price_minor = d.pop("price_minor")

        currency = d.pop("currency")

        interval = SeoAutopilotSaleOfferInterval(d.pop("interval"))

        niche = SeoAutopilotSaleOfferNiche(d.pop("niche"))

        kind = SeoAutopilotSaleOfferKind(d.pop("kind"))

        custom_amount = d.pop("custom_amount")

        on_sale = d.pop("on_sale")

        checkout_url = d.pop("checkout_url")

        seo_autopilot_sale_offer = cls(
            code=code,
            name=name,
            description=description,
            price_minor=price_minor,
            currency=currency,
            interval=interval,
            niche=niche,
            kind=kind,
            custom_amount=custom_amount,
            on_sale=on_sale,
            checkout_url=checkout_url,
        )

        seo_autopilot_sale_offer.additional_properties = d
        return seo_autopilot_sale_offer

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
