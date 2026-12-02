from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_offering_kind import AdsOfferingKind
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_offering_markets_item import AdsOfferingMarketsItem


T = TypeVar("T", bound="AdsOffering")


@_attrs_define
class AdsOffering:
    """
    Attributes:
        id (UUID):
        org_id (UUID):
        kind (AdsOfferingKind):
        name (str):
        tags (list[str]):
        urls (list[str]):
        domains (list[str]):
        markets (list[AdsOfferingMarketsItem]):
        archived (bool):
        campaigns (int):
        monthly_budget_minor (int | None | Unset):
        currency (None | str | Unset):
        objective (str | Unset):
        created_at (datetime.datetime | Unset):
    """

    id: UUID
    org_id: UUID
    kind: AdsOfferingKind
    name: str
    tags: list[str]
    urls: list[str]
    domains: list[str]
    markets: list[AdsOfferingMarketsItem]
    archived: bool
    campaigns: int
    monthly_budget_minor: int | None | Unset = UNSET
    currency: None | str | Unset = UNSET
    objective: str | Unset = UNSET
    created_at: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        org_id = str(self.org_id)

        kind = self.kind.value

        name = self.name

        tags = self.tags

        urls = self.urls

        domains = self.domains

        markets = []
        for markets_item_data in self.markets:
            markets_item = markets_item_data.to_dict()
            markets.append(markets_item)

        archived = self.archived

        campaigns = self.campaigns

        monthly_budget_minor: int | None | Unset
        if isinstance(self.monthly_budget_minor, Unset):
            monthly_budget_minor = UNSET
        else:
            monthly_budget_minor = self.monthly_budget_minor

        currency: None | str | Unset
        if isinstance(self.currency, Unset):
            currency = UNSET
        else:
            currency = self.currency

        objective = self.objective

        created_at: str | Unset = UNSET
        if not isinstance(self.created_at, Unset):
            created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "kind": kind,
                "name": name,
                "tags": tags,
                "urls": urls,
                "domains": domains,
                "markets": markets,
                "archived": archived,
                "campaigns": campaigns,
            }
        )
        if monthly_budget_minor is not UNSET:
            field_dict["monthly_budget_minor"] = monthly_budget_minor
        if currency is not UNSET:
            field_dict["currency"] = currency
        if objective is not UNSET:
            field_dict["objective"] = objective
        if created_at is not UNSET:
            field_dict["created_at"] = created_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_offering_markets_item import AdsOfferingMarketsItem  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        kind = AdsOfferingKind(d.pop("kind"))

        name = d.pop("name")

        tags = cast(list[str], d.pop("tags"))

        urls = cast(list[str], d.pop("urls"))

        domains = cast(list[str], d.pop("domains"))

        markets = []
        _markets = d.pop("markets")
        for markets_item_data in _markets:
            markets_item = AdsOfferingMarketsItem.from_dict(markets_item_data)

            markets.append(markets_item)

        archived = d.pop("archived")

        campaigns = d.pop("campaigns")

        def _parse_monthly_budget_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        monthly_budget_minor = _parse_monthly_budget_minor(d.pop("monthly_budget_minor", UNSET))

        def _parse_currency(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        currency = _parse_currency(d.pop("currency", UNSET))

        objective = d.pop("objective", UNSET)

        _created_at = d.pop("created_at", UNSET)
        created_at: datetime.datetime | Unset
        if isinstance(_created_at, Unset):
            created_at = UNSET
        else:
            created_at = datetime.datetime.fromisoformat(_created_at)

        ads_offering = cls(
            id=id,
            org_id=org_id,
            kind=kind,
            name=name,
            tags=tags,
            urls=urls,
            domains=domains,
            markets=markets,
            archived=archived,
            campaigns=campaigns,
            monthly_budget_minor=monthly_budget_minor,
            currency=currency,
            objective=objective,
            created_at=created_at,
        )

        ads_offering.additional_properties = d
        return ads_offering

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
