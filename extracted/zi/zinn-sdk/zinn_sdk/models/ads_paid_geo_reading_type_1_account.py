from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsPaidGeoReadingType1Account")


@_attrs_define
class AdsPaidGeoReadingType1Account:
    """
    Attributes:
        cost_micros (int | Unset):
        sales (float | Unset):
        revenue_minor (int | Unset):
    """

    cost_micros: int | Unset = UNSET
    sales: float | Unset = UNSET
    revenue_minor: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        cost_micros = self.cost_micros

        sales = self.sales

        revenue_minor = self.revenue_minor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if cost_micros is not UNSET:
            field_dict["cost_micros"] = cost_micros
        if sales is not UNSET:
            field_dict["sales"] = sales
        if revenue_minor is not UNSET:
            field_dict["revenue_minor"] = revenue_minor

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        cost_micros = d.pop("cost_micros", UNSET)

        sales = d.pop("sales", UNSET)

        revenue_minor = d.pop("revenue_minor", UNSET)

        ads_paid_geo_reading_type_1_account = cls(
            cost_micros=cost_micros,
            sales=sales,
            revenue_minor=revenue_minor,
        )

        ads_paid_geo_reading_type_1_account.additional_properties = d
        return ads_paid_geo_reading_type_1_account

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
