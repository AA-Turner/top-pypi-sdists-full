from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_build_market import AdsBuildMarket


T = TypeVar("T", bound="CreateAdsBuildBody")


@_attrs_define
class CreateAdsBuildBody:
    """
    Attributes:
        url (str):
        monthly_budget_minor (int):
        currency (str):
        markets (list[AdsBuildMarket]):
        org_id (UUID | Unset):
        offer (str | Unset):
        offers_free (bool | Unset): za-251 (NEGPLAN): "This product has a free plan / free listing". `true`: the plan
            adds no "free" class negative (free, for free, gratis, freebie…) and keeps "free …" searches as keywords;
            `false` (the default): they are blocked.
    """

    url: str
    monthly_budget_minor: int
    currency: str
    markets: list[AdsBuildMarket]
    org_id: UUID | Unset = UNSET
    offer: str | Unset = UNSET
    offers_free: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        url = self.url

        monthly_budget_minor = self.monthly_budget_minor

        currency = self.currency

        markets = []
        for markets_item_data in self.markets:
            markets_item = markets_item_data.to_dict()
            markets.append(markets_item)

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        offer = self.offer

        offers_free = self.offers_free

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "url": url,
                "monthly_budget_minor": monthly_budget_minor,
                "currency": currency,
                "markets": markets,
            }
        )
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if offer is not UNSET:
            field_dict["offer"] = offer
        if offers_free is not UNSET:
            field_dict["offers_free"] = offers_free

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_build_market import AdsBuildMarket  # noqa: PLC0415

        d = dict(src_dict)
        url = d.pop("url")

        monthly_budget_minor = d.pop("monthly_budget_minor")

        currency = d.pop("currency")

        markets = []
        _markets = d.pop("markets")
        for markets_item_data in _markets:
            markets_item = AdsBuildMarket.from_dict(markets_item_data)

            markets.append(markets_item)

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        offer = d.pop("offer", UNSET)

        offers_free = d.pop("offers_free", UNSET)

        create_ads_build_body = cls(
            url=url,
            monthly_budget_minor=monthly_budget_minor,
            currency=currency,
            markets=markets,
            org_id=org_id,
            offer=offer,
            offers_free=offers_free,
        )

        create_ads_build_body.additional_properties = d
        return create_ads_build_body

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
