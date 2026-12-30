from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_autopilot_offer_niche import SeoAutopilotOfferNiche
from ..models.seo_autopilot_offer_plan import SeoAutopilotOfferPlan

if TYPE_CHECKING:
    from ..models.seo_autopilot_offer_includes_type_0 import SeoAutopilotOfferIncludesType0


T = TypeVar("T", bound="SeoAutopilotOffer")


@_attrs_define
class SeoAutopilotOffer:
    """
    Attributes:
        code (str): The catalogue add-on code to buy.
        plan (SeoAutopilotOfferPlan):
        niche (SeoAutopilotOfferNiche): `adult_gambling` is the plan's variant for adult and gambling sites (its own
            price and link sources, owner prices 2026-12-10).
        name (str): The row's name in the reader's language (`?locale=`, else the account's).
        named (bool): False for the five plans, their adult / gambling variants and the custom budget: label them by
            `plan`. True for every other row (a managed bundle, an AI Visibility tier): label it by `name`, since several
            rows share one `plan`.
        price_amount_minor (int): Integer minor units.
        currency (str):
        interval (str):
        custom (bool): True for the custom monthly budget: the customer picks the amount with `getSeoAutopilotEstimate`
            and buys it with `seo_budget_minor`; its price is the minimum.
        includes (None | SeoAutopilotOfferIncludesType0): What the plan includes each month, read from the tables that
            fulfil it: the same contents the public page and the partner feed show. Null for a row with no fixed contents
            (the older link plans, the custom budget).
        links_a_month (int | None): About how many links to the customer's site a managed bundle brings a month. Null
            for every other row.
        featured (bool): True for the plans we sell today. False for an older plan that keeps renewing.
    """

    code: str
    plan: SeoAutopilotOfferPlan
    niche: SeoAutopilotOfferNiche
    name: str
    named: bool
    price_amount_minor: int
    currency: str
    interval: str
    custom: bool
    includes: None | SeoAutopilotOfferIncludesType0
    links_a_month: int | None
    featured: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.seo_autopilot_offer_includes_type_0 import SeoAutopilotOfferIncludesType0  # noqa: PLC0415

        code = self.code

        plan = self.plan.value

        niche = self.niche.value

        name = self.name

        named = self.named

        price_amount_minor = self.price_amount_minor

        currency = self.currency

        interval = self.interval

        custom = self.custom

        includes: dict[str, Any] | None
        if isinstance(self.includes, SeoAutopilotOfferIncludesType0):
            includes = self.includes.to_dict()
        else:
            includes = self.includes

        links_a_month: int | None
        links_a_month = self.links_a_month

        featured = self.featured

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "plan": plan,
                "niche": niche,
                "name": name,
                "named": named,
                "price_amount_minor": price_amount_minor,
                "currency": currency,
                "interval": interval,
                "custom": custom,
                "includes": includes,
                "links_a_month": links_a_month,
                "featured": featured,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_autopilot_offer_includes_type_0 import SeoAutopilotOfferIncludesType0  # noqa: PLC0415

        d = dict(src_dict)
        code = d.pop("code")

        plan = SeoAutopilotOfferPlan(d.pop("plan"))

        niche = SeoAutopilotOfferNiche(d.pop("niche"))

        name = d.pop("name")

        named = d.pop("named")

        price_amount_minor = d.pop("price_amount_minor")

        currency = d.pop("currency")

        interval = d.pop("interval")

        custom = d.pop("custom")

        def _parse_includes(data: object) -> None | SeoAutopilotOfferIncludesType0:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                includes_type_0 = SeoAutopilotOfferIncludesType0.from_dict(data)

                return includes_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SeoAutopilotOfferIncludesType0, data)

        includes = _parse_includes(d.pop("includes"))

        def _parse_links_a_month(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        links_a_month = _parse_links_a_month(d.pop("links_a_month"))

        featured = d.pop("featured")

        seo_autopilot_offer = cls(
            code=code,
            plan=plan,
            niche=niche,
            name=name,
            named=named,
            price_amount_minor=price_amount_minor,
            currency=currency,
            interval=interval,
            custom=custom,
            includes=includes,
            links_a_month=links_a_month,
            featured=featured,
        )

        seo_autopilot_offer.additional_properties = d
        return seo_autopilot_offer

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
