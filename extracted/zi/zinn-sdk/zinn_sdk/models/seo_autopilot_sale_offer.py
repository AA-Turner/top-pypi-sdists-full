from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_autopilot_sale_offer_interval import SeoAutopilotSaleOfferInterval
from ..models.seo_autopilot_sale_offer_kind import SeoAutopilotSaleOfferKind
from ..models.seo_autopilot_sale_offer_niche import SeoAutopilotSaleOfferNiche
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.seo_autopilot_sale_offer_guest_post_schedule_type_0 import SeoAutopilotSaleOfferGuestPostScheduleType0
    from ..models.seo_autopilot_sale_offer_includes_type_0 import SeoAutopilotSaleOfferIncludesType0
    from ..models.seo_autopilot_sale_offer_links_a_month_type_0 import SeoAutopilotSaleOfferLinksAMonthType0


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
        includes (None | SeoAutopilotSaleOfferIncludesType0 | Unset): What the plan includes each month, read from the
            tables that fulfil it (`engine/seo_autopilot/plan_includes.py`): item -> units a month (e.g. `directory`,
            `ai_listing`, `keywords`, `guest_post`, `premium_guest_post`, `niche_edit`, `pbn_homepage_10`, `pbn_tf30_pack`,
            `pbn_dr30_70` (high-authority DA/DR network links), `web2_tier2_*`, `web2_contextual_tier2_*` (tier 2, pointing
            at our guest posts only), `press_release_quarterly`, `web2_articles` (robot web 2.0 articles a month from month
            1: 6/10/15/20 for Boost/Growth/Pro/Authority, owner Option 2), `web2_articles_after_ramp` (a month after
            `web2_ramp_months` months), `web2_ramp_months`, `new_listings`, `launch_sites` (our own Launch network sites a
            month) and `launch_directories` (third-party launch directories a month), both inside `new_listings`; AI tiers:
            `ai_questions_weekly`, `ai_engines`, `competitors`, `press_release_every_months`, `brands`) or `true` for a
            service in the plan (`ai_mention_tracking`, `rank_tracking`, `monthly_report`, `anchor_safety`,
            `competitor_gap`, `indexnow`, `redo_90_days`, `listings_mailbox`, `action_list`). Null for a row with no fixed
            monthly contents (an add-on, an older plan). Readers show the items they know and skip the rest.
        featured (bool | Unset): True for the main ladder (the 4 managed bundles in every niche and term, the 4 AI
            Visibility tiers and Monitor). An older plan is false - still sold and renewed, not listed as a headline plan.
        guest_post_schedule (None | SeoAutopilotSaleOfferGuestPostScheduleType0 | Unset): The guest-post ramp of a
            managed bundle (blaze packs front-load the first months; `engine/seo_autopilot/plan_includes.py`
            `guest_post_ramp`), premium guest posts excluded (they have their own include). Read as "Every month: {then}
            guest posts on real sites" plus "Intro boost in your first {months} months: +{extra} extra guest posts ({total}
            in total)" (owner Option 2, 2026-12-16: after the ramp part of the standard posts are vetted Zinn Hub® sites at
            $10 or less, about 2 for 1, so `then` is 2/5/8/13 for Boost/Growth/Pro/Authority). Null when there is no ramp
            (not a bundle, an adult bundle's flat schedule, or a one-month `_once` order): show `includes.guest_post`
            instead.
        links_a_month (None | SeoAutopilotSaleOfferLinksAMonthType0 | Unset): About how many links point at the
            customer's site a month (guest posts, niche edits, homepage links, robot web 2.0 articles and new listings;
            `plan_includes.links_a_month`). Read as "about {ramp} links to your site a month, then about {then} after month
            {months}". Null for a row that is not a managed bundle.
        local_listings_included (int | Unset): Local directory listings (BrightLocal citations: same name, address and
            phone on local business directories) the plan includes ONCE per site, read from
            `engine/seo_autopilot/local_listings.py` `included_directories` (10/25/50 for the Growth/Pro/Authority managed
            bundles in every niche and term; 0 for every other row). Read as "{n} local directory listings, set up once".
            More are sold as the one-off add-ons `seo_addon_local_25` / `seo_addon_local_50`.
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
    includes: None | SeoAutopilotSaleOfferIncludesType0 | Unset = UNSET
    featured: bool | Unset = UNSET
    guest_post_schedule: None | SeoAutopilotSaleOfferGuestPostScheduleType0 | Unset = UNSET
    links_a_month: None | SeoAutopilotSaleOfferLinksAMonthType0 | Unset = UNSET
    local_listings_included: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.seo_autopilot_sale_offer_guest_post_schedule_type_0 import (
            SeoAutopilotSaleOfferGuestPostScheduleType0,  # noqa: PLC0415
        )
        from ..models.seo_autopilot_sale_offer_includes_type_0 import SeoAutopilotSaleOfferIncludesType0  # noqa: PLC0415
        from ..models.seo_autopilot_sale_offer_links_a_month_type_0 import SeoAutopilotSaleOfferLinksAMonthType0  # noqa: PLC0415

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

        includes: dict[str, Any] | None | Unset
        if isinstance(self.includes, Unset):
            includes = UNSET
        elif isinstance(self.includes, SeoAutopilotSaleOfferIncludesType0):
            includes = self.includes.to_dict()
        else:
            includes = self.includes

        featured = self.featured

        guest_post_schedule: dict[str, Any] | None | Unset
        if isinstance(self.guest_post_schedule, Unset):
            guest_post_schedule = UNSET
        elif isinstance(self.guest_post_schedule, SeoAutopilotSaleOfferGuestPostScheduleType0):
            guest_post_schedule = self.guest_post_schedule.to_dict()
        else:
            guest_post_schedule = self.guest_post_schedule

        links_a_month: dict[str, Any] | None | Unset
        if isinstance(self.links_a_month, Unset):
            links_a_month = UNSET
        elif isinstance(self.links_a_month, SeoAutopilotSaleOfferLinksAMonthType0):
            links_a_month = self.links_a_month.to_dict()
        else:
            links_a_month = self.links_a_month

        local_listings_included = self.local_listings_included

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
        if includes is not UNSET:
            field_dict["includes"] = includes
        if featured is not UNSET:
            field_dict["featured"] = featured
        if guest_post_schedule is not UNSET:
            field_dict["guest_post_schedule"] = guest_post_schedule
        if links_a_month is not UNSET:
            field_dict["links_a_month"] = links_a_month
        if local_listings_included is not UNSET:
            field_dict["local_listings_included"] = local_listings_included

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_autopilot_sale_offer_guest_post_schedule_type_0 import (
            SeoAutopilotSaleOfferGuestPostScheduleType0,  # noqa: PLC0415
        )
        from ..models.seo_autopilot_sale_offer_includes_type_0 import SeoAutopilotSaleOfferIncludesType0  # noqa: PLC0415
        from ..models.seo_autopilot_sale_offer_links_a_month_type_0 import SeoAutopilotSaleOfferLinksAMonthType0  # noqa: PLC0415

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

        def _parse_includes(data: object) -> None | SeoAutopilotSaleOfferIncludesType0 | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                includes_type_0 = SeoAutopilotSaleOfferIncludesType0.from_dict(data)

                return includes_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SeoAutopilotSaleOfferIncludesType0 | Unset, data)

        includes = _parse_includes(d.pop("includes", UNSET))

        featured = d.pop("featured", UNSET)

        def _parse_guest_post_schedule(data: object) -> None | SeoAutopilotSaleOfferGuestPostScheduleType0 | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                guest_post_schedule_type_0 = SeoAutopilotSaleOfferGuestPostScheduleType0.from_dict(data)

                return guest_post_schedule_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SeoAutopilotSaleOfferGuestPostScheduleType0 | Unset, data)

        guest_post_schedule = _parse_guest_post_schedule(d.pop("guest_post_schedule", UNSET))

        def _parse_links_a_month(data: object) -> None | SeoAutopilotSaleOfferLinksAMonthType0 | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                links_a_month_type_0 = SeoAutopilotSaleOfferLinksAMonthType0.from_dict(data)

                return links_a_month_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SeoAutopilotSaleOfferLinksAMonthType0 | Unset, data)

        links_a_month = _parse_links_a_month(d.pop("links_a_month", UNSET))

        local_listings_included = d.pop("local_listings_included", UNSET)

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
            includes=includes,
            featured=featured,
            guest_post_schedule=guest_post_schedule,
            links_a_month=links_a_month,
            local_listings_included=local_listings_included,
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
