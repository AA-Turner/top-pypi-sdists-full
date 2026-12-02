from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsMetaAdset")


@_attrs_define
class AdsMetaAdset:
    """One Meta ad set (METABUILD). Money is micros of `currency` (§2.8).

    Attributes:
        id (str):
        name (str):
        campaign_id (str):
        campaign (str):
        status (str): Meta's configured status (ACTIVE, PAUSED, …).
        effective_status (str):
        daily_budget_micros (int | None):
        daily_budget_minor (int | None): The same budget in Meta's own units.
        lifetime_budget (bool):
        spend_micros (int):
        currency (str):
    """

    id: str
    name: str
    campaign_id: str
    campaign: str
    status: str
    effective_status: str
    daily_budget_micros: int | None
    daily_budget_minor: int | None
    lifetime_budget: bool
    spend_micros: int
    currency: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        name = self.name

        campaign_id = self.campaign_id

        campaign = self.campaign

        status = self.status

        effective_status = self.effective_status

        daily_budget_micros: int | None
        daily_budget_micros = self.daily_budget_micros

        daily_budget_minor: int | None
        daily_budget_minor = self.daily_budget_minor

        lifetime_budget = self.lifetime_budget

        spend_micros = self.spend_micros

        currency = self.currency

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "campaign_id": campaign_id,
                "campaign": campaign,
                "status": status,
                "effective_status": effective_status,
                "daily_budget_micros": daily_budget_micros,
                "daily_budget_minor": daily_budget_minor,
                "lifetime_budget": lifetime_budget,
                "spend_micros": spend_micros,
                "currency": currency,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        name = d.pop("name")

        campaign_id = d.pop("campaign_id")

        campaign = d.pop("campaign")

        status = d.pop("status")

        effective_status = d.pop("effective_status")

        def _parse_daily_budget_micros(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        daily_budget_micros = _parse_daily_budget_micros(d.pop("daily_budget_micros"))

        def _parse_daily_budget_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        daily_budget_minor = _parse_daily_budget_minor(d.pop("daily_budget_minor"))

        lifetime_budget = d.pop("lifetime_budget")

        spend_micros = d.pop("spend_micros")

        currency = d.pop("currency")

        ads_meta_adset = cls(
            id=id,
            name=name,
            campaign_id=campaign_id,
            campaign=campaign,
            status=status,
            effective_status=effective_status,
            daily_budget_micros=daily_budget_micros,
            daily_budget_minor=daily_budget_minor,
            lifetime_budget=lifetime_budget,
            spend_micros=spend_micros,
            currency=currency,
        )

        ads_meta_adset.additional_properties = d
        return ads_meta_adset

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
