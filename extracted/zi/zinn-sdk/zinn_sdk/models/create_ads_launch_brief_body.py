from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.create_ads_launch_brief_body_objective import CreateAdsLaunchBriefBodyObjective
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.create_ads_launch_brief_body_markets_item import CreateAdsLaunchBriefBodyMarketsItem


T = TypeVar("T", bound="CreateAdsLaunchBriefBody")


@_attrs_define
class CreateAdsLaunchBriefBody:
    """Either `build_id` (adopt a Simple-mode build), or `monthly_budget_minor` and `currency` with `url` or `offering_id`.

    Attributes:
        org_id (UUID | Unset):
        offering_id (UUID | Unset):
        build_id (UUID | Unset): Adopt an existing Simple-mode build as the brief (its budget, currency and markets);
            one brief per build, returned as it is when it exists. A build already launched through its own door is refused
            `offeringCeiling` when its budget does not fit what the offering's monthly ceiling has left, and
            `offeringCurrency` when its currency is not the offering's.
        url (str | Unset):
        name (str | Unset):
        monthly_budget_minor (int | Unset):
        currency (str | Unset):
        markets (list[CreateAdsLaunchBriefBodyMarketsItem] | Unset):
        offer (str | Unset):
        offers_free (bool | Unset):
        objective (CreateAdsLaunchBriefBodyObjective | Unset):
    """

    org_id: UUID | Unset = UNSET
    offering_id: UUID | Unset = UNSET
    build_id: UUID | Unset = UNSET
    url: str | Unset = UNSET
    name: str | Unset = UNSET
    monthly_budget_minor: int | Unset = UNSET
    currency: str | Unset = UNSET
    markets: list[CreateAdsLaunchBriefBodyMarketsItem] | Unset = UNSET
    offer: str | Unset = UNSET
    offers_free: bool | Unset = UNSET
    objective: CreateAdsLaunchBriefBodyObjective | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        offering_id: str | Unset = UNSET
        if not isinstance(self.offering_id, Unset):
            offering_id = str(self.offering_id)

        build_id: str | Unset = UNSET
        if not isinstance(self.build_id, Unset):
            build_id = str(self.build_id)

        url = self.url

        name = self.name

        monthly_budget_minor = self.monthly_budget_minor

        currency = self.currency

        markets: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.markets, Unset):
            markets = []
            for markets_item_data in self.markets:
                markets_item = markets_item_data.to_dict()
                markets.append(markets_item)

        offer = self.offer

        offers_free = self.offers_free

        objective: str | Unset = UNSET
        if not isinstance(self.objective, Unset):
            objective = self.objective.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if offering_id is not UNSET:
            field_dict["offering_id"] = offering_id
        if build_id is not UNSET:
            field_dict["build_id"] = build_id
        if url is not UNSET:
            field_dict["url"] = url
        if name is not UNSET:
            field_dict["name"] = name
        if monthly_budget_minor is not UNSET:
            field_dict["monthly_budget_minor"] = monthly_budget_minor
        if currency is not UNSET:
            field_dict["currency"] = currency
        if markets is not UNSET:
            field_dict["markets"] = markets
        if offer is not UNSET:
            field_dict["offer"] = offer
        if offers_free is not UNSET:
            field_dict["offers_free"] = offers_free
        if objective is not UNSET:
            field_dict["objective"] = objective

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.create_ads_launch_brief_body_markets_item import CreateAdsLaunchBriefBodyMarketsItem  # noqa: PLC0415

        d = dict(src_dict)
        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        _offering_id = d.pop("offering_id", UNSET)
        offering_id: UUID | Unset
        if isinstance(_offering_id, Unset):
            offering_id = UNSET
        else:
            offering_id = UUID(_offering_id)

        _build_id = d.pop("build_id", UNSET)
        build_id: UUID | Unset
        if isinstance(_build_id, Unset):
            build_id = UNSET
        else:
            build_id = UUID(_build_id)

        url = d.pop("url", UNSET)

        name = d.pop("name", UNSET)

        monthly_budget_minor = d.pop("monthly_budget_minor", UNSET)

        currency = d.pop("currency", UNSET)

        _markets = d.pop("markets", UNSET)
        markets: list[CreateAdsLaunchBriefBodyMarketsItem] | Unset = UNSET
        if _markets is not UNSET:
            markets = []
            for markets_item_data in _markets:
                markets_item = CreateAdsLaunchBriefBodyMarketsItem.from_dict(markets_item_data)

                markets.append(markets_item)

        offer = d.pop("offer", UNSET)

        offers_free = d.pop("offers_free", UNSET)

        _objective = d.pop("objective", UNSET)
        objective: CreateAdsLaunchBriefBodyObjective | Unset
        if isinstance(_objective, Unset):
            objective = UNSET
        else:
            objective = CreateAdsLaunchBriefBodyObjective(_objective)

        create_ads_launch_brief_body = cls(
            org_id=org_id,
            offering_id=offering_id,
            build_id=build_id,
            url=url,
            name=name,
            monthly_budget_minor=monthly_budget_minor,
            currency=currency,
            markets=markets,
            offer=offer,
            offers_free=offers_free,
            objective=objective,
        )

        create_ads_launch_brief_body.additional_properties = d
        return create_ads_launch_brief_body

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
