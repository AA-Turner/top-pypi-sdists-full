from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsXCampaign")


@_attrs_define
class AdsXCampaign:
    """One X Ads campaign and its budgets (za-43). Money is micros of `currency` (§2.8).

    Attributes:
        id (str):
        name (str):
        status (str): X's entity_status (ACTIVE, PAUSED, DRAFT, …).
        currency (str): ISO 4217 code.
        daily_budget_micros (int | None):
        total_budget_micros (int | None):
        spend_micros (int): Spend over the response's `days`.
    """

    id: str
    name: str
    status: str
    currency: str
    daily_budget_micros: int | None
    total_budget_micros: int | None
    spend_micros: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        name = self.name

        status = self.status

        currency = self.currency

        daily_budget_micros: int | None
        daily_budget_micros = self.daily_budget_micros

        total_budget_micros: int | None
        total_budget_micros = self.total_budget_micros

        spend_micros = self.spend_micros

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "status": status,
                "currency": currency,
                "daily_budget_micros": daily_budget_micros,
                "total_budget_micros": total_budget_micros,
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

        spend_micros = d.pop("spend_micros")

        ads_x_campaign = cls(
            id=id,
            name=name,
            status=status,
            currency=currency,
            daily_budget_micros=daily_budget_micros,
            total_budget_micros=total_budget_micros,
            spend_micros=spend_micros,
        )

        ads_x_campaign.additional_properties = d
        return ads_x_campaign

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
