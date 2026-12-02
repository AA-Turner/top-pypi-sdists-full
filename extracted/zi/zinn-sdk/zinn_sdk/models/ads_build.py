from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_build_status import AdsBuildStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_build_error import AdsBuildError
    from ..models.ads_build_market import AdsBuildMarket
    from ..models.ads_build_plan import AdsBuildPlan
    from ..models.ads_build_prefill import AdsBuildPrefill
    from ..models.ads_build_site import AdsBuildSite
    from ..models.ads_market_language import AdsMarketLanguage
    from ..models.ads_site_language import AdsSiteLanguage


T = TypeVar("T", bound="AdsBuild")


@_attrs_define
class AdsBuild:
    """
    Attributes:
        id (UUID):
        org_id (UUID):
        url (str):
        domain (str):
        monthly_budget_minor (int):
        currency (str):
        markets (list[AdsBuildMarket]):
        languages (list[AdsSiteLanguage]): za-106: the site languages the customer confirmed or overrode; empty = the
            plan uses what the scan detected (`site.languages`).
        offer (str):
        offers_free (bool): za-251 (NEGPLAN): the customer's "This product has a free plan / free listing" tick (default
            false: "free" searches are blocked from the start).
        status (AdsBuildStatus):
        error (AdsBuildError): Empty, or `code` (and for an AI failure `message`, `failure`, `can_buy`).
        created_at (datetime.datetime):
        updated_at (datetime.datetime | None):
        connection_id (None | UUID):
        change_ids (list[UUID]):
        launched_at (datetime.datetime | None):
        market_languages (list[AdsMarketLanguage] | Unset): Full reads only. Per market, before any research is paid
            for: can it run (a language the site has and Google serves), where its ads land, and why not —
            `languageNotOnSite` (with the Tranzly offer, za-108) or `languageNotTargetable` (with `reach_via`, za-113).
        site (AdsBuildSite | Unset): What the scan read (pages, sentence count, brand, language) and, za-106, every
            language the site declares (`languages`, each with its address and where it was found) and the translation
            plugin serving them (`language_plugin`). Full reads only.
        prefill (AdsBuildPrefill | Unset): The AI's pre-fill (offer, brand, products, sitelinks, callouts). Full reads
            only. za-328: `offer_seeded` is true when the pre-fill's `offer` seeded an empty brief; a clause of it the
            customer leaves unchanged backs no offer line unless the page states it.
        plan (AdsBuildPlan | Unset): The plan (full reads only): campaigns, ads, dropped_lines, policy, competitors,
            forecast, assumptions, tracking, extensions, unallocated_minor. NEGPLAN: each campaign's `negatives` are the
            negatives it starts with, every one replayed against the plan's own keywords; `starter_negatives` lists them as
            `{text, class, narrowed_from}` (`narrowed_from` names the broad word a narrow phrase replaced because the word
            would have blocked one of the campaign's keywords). za-251: `free` is `{offers_free, free_searches:
            allowed|blocked}`, the review's "Free searches" line. za-26: `ai` is `{model, funding}` — who paid for the
            writing (`byo` the organisation's own key, `credits` Zinn® AI credits, `included` the free allowance). za-328:
            each ad (`ads[lang][set]`) carries `offer` `{kinds, line, refused}` — the offer the page or brief makes (`trial`
            · `noCard` · `moneyBack`), the ONE unpinned headline that leads with it, and `refused` = `""` | offerMissing |
            offerRepeated | offerTooLong (a refused ad is not `launchable`; its campaign is `skipped` offerMissing).
    """

    id: UUID
    org_id: UUID
    url: str
    domain: str
    monthly_budget_minor: int
    currency: str
    markets: list[AdsBuildMarket]
    languages: list[AdsSiteLanguage]
    offer: str
    offers_free: bool
    status: AdsBuildStatus
    error: AdsBuildError
    created_at: datetime.datetime
    updated_at: datetime.datetime | None
    connection_id: None | UUID
    change_ids: list[UUID]
    launched_at: datetime.datetime | None
    market_languages: list[AdsMarketLanguage] | Unset = UNSET
    site: AdsBuildSite | Unset = UNSET
    prefill: AdsBuildPrefill | Unset = UNSET
    plan: AdsBuildPlan | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        org_id = str(self.org_id)

        url = self.url

        domain = self.domain

        monthly_budget_minor = self.monthly_budget_minor

        currency = self.currency

        markets = []
        for markets_item_data in self.markets:
            markets_item = markets_item_data.to_dict()
            markets.append(markets_item)

        languages = []
        for languages_item_data in self.languages:
            languages_item = languages_item_data.to_dict()
            languages.append(languages_item)

        offer = self.offer

        offers_free = self.offers_free

        status = self.status.value

        error = self.error.to_dict()

        created_at = self.created_at.isoformat()

        updated_at: None | str
        if isinstance(self.updated_at, datetime.datetime):
            updated_at = self.updated_at.isoformat()
        else:
            updated_at = self.updated_at

        connection_id: None | str
        if isinstance(self.connection_id, UUID):
            connection_id = str(self.connection_id)
        else:
            connection_id = self.connection_id

        change_ids = []
        for change_ids_item_data in self.change_ids:
            change_ids_item = str(change_ids_item_data)
            change_ids.append(change_ids_item)

        launched_at: None | str
        if isinstance(self.launched_at, datetime.datetime):
            launched_at = self.launched_at.isoformat()
        else:
            launched_at = self.launched_at

        market_languages: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.market_languages, Unset):
            market_languages = []
            for market_languages_item_data in self.market_languages:
                market_languages_item = market_languages_item_data.to_dict()
                market_languages.append(market_languages_item)

        site: dict[str, Any] | Unset = UNSET
        if not isinstance(self.site, Unset):
            site = self.site.to_dict()

        prefill: dict[str, Any] | Unset = UNSET
        if not isinstance(self.prefill, Unset):
            prefill = self.prefill.to_dict()

        plan: dict[str, Any] | Unset = UNSET
        if not isinstance(self.plan, Unset):
            plan = self.plan.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "url": url,
                "domain": domain,
                "monthly_budget_minor": monthly_budget_minor,
                "currency": currency,
                "markets": markets,
                "languages": languages,
                "offer": offer,
                "offers_free": offers_free,
                "status": status,
                "error": error,
                "created_at": created_at,
                "updated_at": updated_at,
                "connection_id": connection_id,
                "change_ids": change_ids,
                "launched_at": launched_at,
            }
        )
        if market_languages is not UNSET:
            field_dict["market_languages"] = market_languages
        if site is not UNSET:
            field_dict["site"] = site
        if prefill is not UNSET:
            field_dict["prefill"] = prefill
        if plan is not UNSET:
            field_dict["plan"] = plan

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_build_error import AdsBuildError  # noqa: PLC0415
        from ..models.ads_build_market import AdsBuildMarket  # noqa: PLC0415
        from ..models.ads_build_plan import AdsBuildPlan  # noqa: PLC0415
        from ..models.ads_build_prefill import AdsBuildPrefill  # noqa: PLC0415
        from ..models.ads_build_site import AdsBuildSite  # noqa: PLC0415
        from ..models.ads_market_language import AdsMarketLanguage  # noqa: PLC0415
        from ..models.ads_site_language import AdsSiteLanguage  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        url = d.pop("url")

        domain = d.pop("domain")

        monthly_budget_minor = d.pop("monthly_budget_minor")

        currency = d.pop("currency")

        markets = []
        _markets = d.pop("markets")
        for markets_item_data in _markets:
            markets_item = AdsBuildMarket.from_dict(markets_item_data)

            markets.append(markets_item)

        languages = []
        _languages = d.pop("languages")
        for languages_item_data in _languages:
            languages_item = AdsSiteLanguage.from_dict(languages_item_data)

            languages.append(languages_item)

        offer = d.pop("offer")

        offers_free = d.pop("offers_free")

        status = AdsBuildStatus(d.pop("status"))

        error = AdsBuildError.from_dict(d.pop("error"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_updated_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                updated_at_type_0 = datetime.datetime.fromisoformat(data)

                return updated_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        updated_at = _parse_updated_at(d.pop("updated_at"))

        def _parse_connection_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                connection_id_type_0 = UUID(data)

                return connection_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        connection_id = _parse_connection_id(d.pop("connection_id"))

        change_ids = []
        _change_ids = d.pop("change_ids")
        for change_ids_item_data in _change_ids:
            change_ids_item = UUID(change_ids_item_data)

            change_ids.append(change_ids_item)

        def _parse_launched_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                launched_at_type_0 = datetime.datetime.fromisoformat(data)

                return launched_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        launched_at = _parse_launched_at(d.pop("launched_at"))

        _market_languages = d.pop("market_languages", UNSET)
        market_languages: list[AdsMarketLanguage] | Unset = UNSET
        if _market_languages is not UNSET:
            market_languages = []
            for market_languages_item_data in _market_languages:
                market_languages_item = AdsMarketLanguage.from_dict(market_languages_item_data)

                market_languages.append(market_languages_item)

        _site = d.pop("site", UNSET)
        site: AdsBuildSite | Unset
        if isinstance(_site, Unset):
            site = UNSET
        else:
            site = AdsBuildSite.from_dict(_site)

        _prefill = d.pop("prefill", UNSET)
        prefill: AdsBuildPrefill | Unset
        if isinstance(_prefill, Unset):
            prefill = UNSET
        else:
            prefill = AdsBuildPrefill.from_dict(_prefill)

        _plan = d.pop("plan", UNSET)
        plan: AdsBuildPlan | Unset
        if isinstance(_plan, Unset):
            plan = UNSET
        else:
            plan = AdsBuildPlan.from_dict(_plan)

        ads_build = cls(
            id=id,
            org_id=org_id,
            url=url,
            domain=domain,
            monthly_budget_minor=monthly_budget_minor,
            currency=currency,
            markets=markets,
            languages=languages,
            offer=offer,
            offers_free=offers_free,
            status=status,
            error=error,
            created_at=created_at,
            updated_at=updated_at,
            connection_id=connection_id,
            change_ids=change_ids,
            launched_at=launched_at,
            market_languages=market_languages,
            site=site,
            prefill=prefill,
            plan=plan,
        )

        ads_build.additional_properties = d
        return ads_build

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
