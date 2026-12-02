from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsImportedPlanDecidedBy")


@_attrs_define
class AdsImportedPlanDecidedBy:
    """
    Attributes:
        days_with_data (int | Unset):
        clicks (int | Unset):
        cost_micros (int | Unset):
        conversions_milli (int | Unset):
        min_days (int | Unset):
        min_clicks (int | Unset):
        account_cpa_micros (int | Unset):
    """

    days_with_data: int | Unset = UNSET
    clicks: int | Unset = UNSET
    cost_micros: int | Unset = UNSET
    conversions_milli: int | Unset = UNSET
    min_days: int | Unset = UNSET
    min_clicks: int | Unset = UNSET
    account_cpa_micros: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        days_with_data = self.days_with_data

        clicks = self.clicks

        cost_micros = self.cost_micros

        conversions_milli = self.conversions_milli

        min_days = self.min_days

        min_clicks = self.min_clicks

        account_cpa_micros = self.account_cpa_micros

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if days_with_data is not UNSET:
            field_dict["days_with_data"] = days_with_data
        if clicks is not UNSET:
            field_dict["clicks"] = clicks
        if cost_micros is not UNSET:
            field_dict["cost_micros"] = cost_micros
        if conversions_milli is not UNSET:
            field_dict["conversions_milli"] = conversions_milli
        if min_days is not UNSET:
            field_dict["min_days"] = min_days
        if min_clicks is not UNSET:
            field_dict["min_clicks"] = min_clicks
        if account_cpa_micros is not UNSET:
            field_dict["account_cpa_micros"] = account_cpa_micros

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        days_with_data = d.pop("days_with_data", UNSET)

        clicks = d.pop("clicks", UNSET)

        cost_micros = d.pop("cost_micros", UNSET)

        conversions_milli = d.pop("conversions_milli", UNSET)

        min_days = d.pop("min_days", UNSET)

        min_clicks = d.pop("min_clicks", UNSET)

        account_cpa_micros = d.pop("account_cpa_micros", UNSET)

        ads_imported_plan_decided_by = cls(
            days_with_data=days_with_data,
            clicks=clicks,
            cost_micros=cost_micros,
            conversions_milli=conversions_milli,
            min_days=min_days,
            min_clicks=min_clicks,
            account_cpa_micros=account_cpa_micros,
        )

        ads_imported_plan_decided_by.additional_properties = d
        return ads_imported_plan_decided_by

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
