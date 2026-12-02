from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_reseller_vendor_cost_seo_data_mode import AdminResellerVendorCostSeoDataMode

T = TypeVar("T", bound="AdminResellerVendorCost")


@_attrs_define
class AdminResellerVendorCost:
    """
    Attributes:
        pool_enforced (bool): Read first. `false` means no pool has been set for this reseller, which is unbounded — not
            a large remaining allowance.
        seo_data_mode (AdminResellerVendorCostSeoDataMode):
        pool_micros (int | None):
        month_spent_micros (int):
        month_remaining_micros (int | None):
        month_is_floor (bool):
        month_unpriced_calls (int):
        should_warn (bool):
        ceiling_micros (int): The most this reseller's client base could draw in a month if every client used every
            allowance their plan grants. The number a wholesale rate has to be checked against, because it does not depend
            on how busy the month was.
        ceiling_is_floor (bool):
        org_count (int):
    """

    pool_enforced: bool
    seo_data_mode: AdminResellerVendorCostSeoDataMode
    pool_micros: int | None
    month_spent_micros: int
    month_remaining_micros: int | None
    month_is_floor: bool
    month_unpriced_calls: int
    should_warn: bool
    ceiling_micros: int
    ceiling_is_floor: bool
    org_count: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        pool_enforced = self.pool_enforced

        seo_data_mode = self.seo_data_mode.value

        pool_micros: int | None
        pool_micros = self.pool_micros

        month_spent_micros = self.month_spent_micros

        month_remaining_micros: int | None
        month_remaining_micros = self.month_remaining_micros

        month_is_floor = self.month_is_floor

        month_unpriced_calls = self.month_unpriced_calls

        should_warn = self.should_warn

        ceiling_micros = self.ceiling_micros

        ceiling_is_floor = self.ceiling_is_floor

        org_count = self.org_count

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "pool_enforced": pool_enforced,
                "seo_data_mode": seo_data_mode,
                "pool_micros": pool_micros,
                "month_spent_micros": month_spent_micros,
                "month_remaining_micros": month_remaining_micros,
                "month_is_floor": month_is_floor,
                "month_unpriced_calls": month_unpriced_calls,
                "should_warn": should_warn,
                "ceiling_micros": ceiling_micros,
                "ceiling_is_floor": ceiling_is_floor,
                "org_count": org_count,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        pool_enforced = d.pop("pool_enforced")

        seo_data_mode = AdminResellerVendorCostSeoDataMode(d.pop("seo_data_mode"))

        def _parse_pool_micros(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        pool_micros = _parse_pool_micros(d.pop("pool_micros"))

        month_spent_micros = d.pop("month_spent_micros")

        def _parse_month_remaining_micros(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        month_remaining_micros = _parse_month_remaining_micros(d.pop("month_remaining_micros"))

        month_is_floor = d.pop("month_is_floor")

        month_unpriced_calls = d.pop("month_unpriced_calls")

        should_warn = d.pop("should_warn")

        ceiling_micros = d.pop("ceiling_micros")

        ceiling_is_floor = d.pop("ceiling_is_floor")

        org_count = d.pop("org_count")

        admin_reseller_vendor_cost = cls(
            pool_enforced=pool_enforced,
            seo_data_mode=seo_data_mode,
            pool_micros=pool_micros,
            month_spent_micros=month_spent_micros,
            month_remaining_micros=month_remaining_micros,
            month_is_floor=month_is_floor,
            month_unpriced_calls=month_unpriced_calls,
            should_warn=should_warn,
            ceiling_micros=ceiling_micros,
            ceiling_is_floor=ceiling_is_floor,
            org_count=org_count,
        )

        admin_reseller_vendor_cost.additional_properties = d
        return admin_reseller_vendor_cost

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
