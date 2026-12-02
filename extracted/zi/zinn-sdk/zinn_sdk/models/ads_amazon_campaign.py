from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsAmazonCampaign")


@_attrs_define
class AdsAmazonCampaign:
    """One Amazon Ads Sponsored Products campaign and its daily budget (AMZBIDS). Money is micros of the profile currency
    (§2.8).

        Attributes:
            id (str):
            name (str):
            state (str): Amazon's state (ENABLED, PAUSED).
            daily_budget_micros (int | None):
    """

    id: str
    name: str
    state: str
    daily_budget_micros: int | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        name = self.name

        state = self.state

        daily_budget_micros: int | None
        daily_budget_micros = self.daily_budget_micros

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "state": state,
                "daily_budget_micros": daily_budget_micros,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        name = d.pop("name")

        state = d.pop("state")

        def _parse_daily_budget_micros(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        daily_budget_micros = _parse_daily_budget_micros(d.pop("daily_budget_micros"))

        ads_amazon_campaign = cls(
            id=id,
            name=name,
            state=state,
            daily_budget_micros=daily_budget_micros,
        )

        ads_amazon_campaign.additional_properties = d
        return ads_amazon_campaign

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
