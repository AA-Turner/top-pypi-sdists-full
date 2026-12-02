from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.reseller_vendor_usage_seo_data_mode import ResellerVendorUsageSeoDataMode

if TYPE_CHECKING:
    from ..models.reseller_vendor_service_draw import ResellerVendorServiceDraw


T = TypeVar("T", bound="ResellerVendorUsage")


@_attrs_define
class ResellerVendorUsage:
    """
    Attributes:
        pool_enforced (bool): Read this first. `false` means no pool has been set, so nothing is bounded — it does not
            mean you have a large allowance remaining.
        seo_data_mode (ResellerVendorUsageSeoDataMode):
        pool_micros (int | None):
        month_spent_micros (int): Priced spend this calendar month. A **minimum** whenever `month_is_floor` is true.
        month_remaining_micros (int | None): `null` when no pool is set, or when the month's spend is a floor — an
            unknown cannot be subtracted from a budget to give a remainder.
        month_is_floor (bool): `true` means `month_spent_micros` understates the truth because a vendor we cannot price
            per call was used. Show it beside the number.
        month_unpriced_calls (int): Billed calls this month excluded from the money total.
        should_warn (bool): You have crossed `alert_at_bps` of your pool.
        ceiling_micros (int): The most your client base could draw in a month if every client used every allowance their
            plan includes. Independent of how busy this month was.
        ceiling_is_floor (bool):
        org_count (int): Organizations counted — you plus your clients. A client of yours who is themselves a reseller
            has their own pool and is not counted beyond themselves.
        services (list[ResellerVendorServiceDraw]):
    """

    pool_enforced: bool
    seo_data_mode: ResellerVendorUsageSeoDataMode
    pool_micros: int | None
    month_spent_micros: int
    month_remaining_micros: int | None
    month_is_floor: bool
    month_unpriced_calls: int
    should_warn: bool
    ceiling_micros: int
    ceiling_is_floor: bool
    org_count: int
    services: list[ResellerVendorServiceDraw]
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

        services = []
        for services_item_data in self.services:
            services_item = services_item_data.to_dict()
            services.append(services_item)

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
                "services": services,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.reseller_vendor_service_draw import ResellerVendorServiceDraw  # noqa: PLC0415

        d = dict(src_dict)
        pool_enforced = d.pop("pool_enforced")

        seo_data_mode = ResellerVendorUsageSeoDataMode(d.pop("seo_data_mode"))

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

        services = []
        _services = d.pop("services")
        for services_item_data in _services:
            services_item = ResellerVendorServiceDraw.from_dict(services_item_data)

            services.append(services_item)

        reseller_vendor_usage = cls(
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
            services=services,
        )

        reseller_vendor_usage.additional_properties = d
        return reseller_vendor_usage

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
