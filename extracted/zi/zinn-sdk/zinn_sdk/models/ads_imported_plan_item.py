from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_imported_plan_item_kind import AdsImportedPlanItemKind
from ..models.ads_imported_plan_item_via import AdsImportedPlanItemVia
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_smart_bid_health_item import AdsSmartBidHealthItem


T = TypeVar("T", bound="AdsImportedPlanItem")


@_attrs_define
class AdsImportedPlanItem:
    """One plan item. `kind`: `searchNegative` (an EXACT negative for `term` on `campaigns`), `keywordPause` (`keyword`,
    `resource`), `countryExclude` (`country`, ISO 3166-1 alpha-2, with `expected_conversions` at the account's own
    rate), `bidForConversions` (`campaign_id`, `campaign`, `from`, `conversions_30d`, `need` — the bid-ladder rung),
    `sharedBudget` (`budget`, `campaigns` — a person's step) or `noConversionAction`. A write carries the pending change
    it queued (`change_id`, `change_status`). za-329: a `bidForConversions` item is never written from the plan (`via:
    ladder`): the bid ladder proposes the switch once its data gate and its conversion-health gate pass, and `health`
    lists the checks holding it.

        Attributes:
            kind (AdsImportedPlanItemKind):
            term (str | Unset):
            keyword (str | Unset):
            resource (str | Unset):
            country (str | Unset):
            campaign (str | Unset):
            campaign_id (str | Unset):
            campaigns (list[str] | Unset):
            budget (str | Unset):
            from_ (str | Unset):
            conversions_30d (int | Unset):
            need (int | Unset):
            expected_conversions (float | Unset):
            cost_micros (int | Unset):
            clicks (int | Unset):
            conversions_milli (int | Unset):
            change_id (UUID | Unset):
            change_status (str | Unset):
            via (AdsImportedPlanItemVia | Unset): za-329: the producer that proposes this step (the bid ladder, behind its
                gates).
            health (list[AdsSmartBidHealthItem] | Unset): za-329: the conversion-health checks holding the bid ladder's
                switch (empty: none, or not judged yet).
    """

    kind: AdsImportedPlanItemKind
    term: str | Unset = UNSET
    keyword: str | Unset = UNSET
    resource: str | Unset = UNSET
    country: str | Unset = UNSET
    campaign: str | Unset = UNSET
    campaign_id: str | Unset = UNSET
    campaigns: list[str] | Unset = UNSET
    budget: str | Unset = UNSET
    from_: str | Unset = UNSET
    conversions_30d: int | Unset = UNSET
    need: int | Unset = UNSET
    expected_conversions: float | Unset = UNSET
    cost_micros: int | Unset = UNSET
    clicks: int | Unset = UNSET
    conversions_milli: int | Unset = UNSET
    change_id: UUID | Unset = UNSET
    change_status: str | Unset = UNSET
    via: AdsImportedPlanItemVia | Unset = UNSET
    health: list[AdsSmartBidHealthItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        term = self.term

        keyword = self.keyword

        resource = self.resource

        country = self.country

        campaign = self.campaign

        campaign_id = self.campaign_id

        campaigns: list[str] | Unset = UNSET
        if not isinstance(self.campaigns, Unset):
            campaigns = self.campaigns

        budget = self.budget

        from_ = self.from_

        conversions_30d = self.conversions_30d

        need = self.need

        expected_conversions = self.expected_conversions

        cost_micros = self.cost_micros

        clicks = self.clicks

        conversions_milli = self.conversions_milli

        change_id: str | Unset = UNSET
        if not isinstance(self.change_id, Unset):
            change_id = str(self.change_id)

        change_status = self.change_status

        via: str | Unset = UNSET
        if not isinstance(self.via, Unset):
            via = self.via.value

        health: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.health, Unset):
            health = []
            for health_item_data in self.health:
                health_item = health_item_data.to_dict()
                health.append(health_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
            }
        )
        if term is not UNSET:
            field_dict["term"] = term
        if keyword is not UNSET:
            field_dict["keyword"] = keyword
        if resource is not UNSET:
            field_dict["resource"] = resource
        if country is not UNSET:
            field_dict["country"] = country
        if campaign is not UNSET:
            field_dict["campaign"] = campaign
        if campaign_id is not UNSET:
            field_dict["campaign_id"] = campaign_id
        if campaigns is not UNSET:
            field_dict["campaigns"] = campaigns
        if budget is not UNSET:
            field_dict["budget"] = budget
        if from_ is not UNSET:
            field_dict["from"] = from_
        if conversions_30d is not UNSET:
            field_dict["conversions_30d"] = conversions_30d
        if need is not UNSET:
            field_dict["need"] = need
        if expected_conversions is not UNSET:
            field_dict["expected_conversions"] = expected_conversions
        if cost_micros is not UNSET:
            field_dict["cost_micros"] = cost_micros
        if clicks is not UNSET:
            field_dict["clicks"] = clicks
        if conversions_milli is not UNSET:
            field_dict["conversions_milli"] = conversions_milli
        if change_id is not UNSET:
            field_dict["change_id"] = change_id
        if change_status is not UNSET:
            field_dict["change_status"] = change_status
        if via is not UNSET:
            field_dict["via"] = via
        if health is not UNSET:
            field_dict["health"] = health

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_smart_bid_health_item import AdsSmartBidHealthItem  # noqa: PLC0415

        d = dict(src_dict)
        kind = AdsImportedPlanItemKind(d.pop("kind"))

        term = d.pop("term", UNSET)

        keyword = d.pop("keyword", UNSET)

        resource = d.pop("resource", UNSET)

        country = d.pop("country", UNSET)

        campaign = d.pop("campaign", UNSET)

        campaign_id = d.pop("campaign_id", UNSET)

        campaigns = cast(list[str], d.pop("campaigns", UNSET))

        budget = d.pop("budget", UNSET)

        from_ = d.pop("from", UNSET)

        conversions_30d = d.pop("conversions_30d", UNSET)

        need = d.pop("need", UNSET)

        expected_conversions = d.pop("expected_conversions", UNSET)

        cost_micros = d.pop("cost_micros", UNSET)

        clicks = d.pop("clicks", UNSET)

        conversions_milli = d.pop("conversions_milli", UNSET)

        _change_id = d.pop("change_id", UNSET)
        change_id: UUID | Unset
        if isinstance(_change_id, Unset):
            change_id = UNSET
        else:
            change_id = UUID(_change_id)

        change_status = d.pop("change_status", UNSET)

        _via = d.pop("via", UNSET)
        via: AdsImportedPlanItemVia | Unset
        if isinstance(_via, Unset):
            via = UNSET
        else:
            via = AdsImportedPlanItemVia(_via)

        _health = d.pop("health", UNSET)
        health: list[AdsSmartBidHealthItem] | Unset = UNSET
        if _health is not UNSET:
            health = []
            for health_item_data in _health:
                health_item = AdsSmartBidHealthItem.from_dict(health_item_data)

                health.append(health_item)

        ads_imported_plan_item = cls(
            kind=kind,
            term=term,
            keyword=keyword,
            resource=resource,
            country=country,
            campaign=campaign,
            campaign_id=campaign_id,
            campaigns=campaigns,
            budget=budget,
            from_=from_,
            conversions_30d=conversions_30d,
            need=need,
            expected_conversions=expected_conversions,
            cost_micros=cost_micros,
            clicks=clicks,
            conversions_milli=conversions_milli,
            change_id=change_id,
            change_status=change_status,
            via=via,
            health=health,
        )

        ads_imported_plan_item.additional_properties = d
        return ads_imported_plan_item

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
