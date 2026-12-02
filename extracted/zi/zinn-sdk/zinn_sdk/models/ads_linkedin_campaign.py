from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsLinkedinCampaign")


@_attrs_define
class AdsLinkedinCampaign:
    """One LinkedIn campaign (LIFULL). Money is micros of `currency` (§2.8).

    Attributes:
        id (str):
        name (str):
        status (str): LinkedIn's campaign status (ACTIVE, PAUSED, DRAFT, ARCHIVED, …).
        serving (bool): Serving now: ACTIVE, inside its run schedule and on no serving hold.
        currency (str): ISO 4217 code.
        daily_budget_micros (int | None):
        total_budget_micros (int | None):
        unit_cost_micros (int | None): The bid.
        cost_type (str): CPC, CPM, …
        spend_micros (int): Spend over the response's `days`.
    """

    id: str
    name: str
    status: str
    serving: bool
    currency: str
    daily_budget_micros: int | None
    total_budget_micros: int | None
    unit_cost_micros: int | None
    cost_type: str
    spend_micros: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        name = self.name

        status = self.status

        serving = self.serving

        currency = self.currency

        daily_budget_micros: int | None
        daily_budget_micros = self.daily_budget_micros

        total_budget_micros: int | None
        total_budget_micros = self.total_budget_micros

        unit_cost_micros: int | None
        unit_cost_micros = self.unit_cost_micros

        cost_type = self.cost_type

        spend_micros = self.spend_micros

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "status": status,
                "serving": serving,
                "currency": currency,
                "daily_budget_micros": daily_budget_micros,
                "total_budget_micros": total_budget_micros,
                "unit_cost_micros": unit_cost_micros,
                "cost_type": cost_type,
                "spend_micros": spend_micros,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        name = d.pop("name")

        status = d.pop("status")

        serving = d.pop("serving")

        currency = d.pop("currency")

        def _parse_daily_budget_micros(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        daily_budget_micros = _parse_daily_budget_micros(d.pop("daily_budget_micros"))

        def _parse_total_budget_micros(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        total_budget_micros = _parse_total_budget_micros(d.pop("total_budget_micros"))

        def _parse_unit_cost_micros(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        unit_cost_micros = _parse_unit_cost_micros(d.pop("unit_cost_micros"))

        cost_type = d.pop("cost_type")

        spend_micros = d.pop("spend_micros")

        ads_linkedin_campaign = cls(
            id=id,
            name=name,
            status=status,
            serving=serving,
            currency=currency,
            daily_budget_micros=daily_budget_micros,
            total_budget_micros=total_budget_micros,
            unit_cost_micros=unit_cost_micros,
            cost_type=cost_type,
            spend_micros=spend_micros,
        )

        ads_linkedin_campaign.additional_properties = d
        return ads_linkedin_campaign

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
