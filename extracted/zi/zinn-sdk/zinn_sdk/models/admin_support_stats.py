from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.admin_support_stats_deflection import AdminSupportStatsDeflection
    from ..models.admin_support_stats_desks_item import AdminSupportStatsDesksItem
    from ..models.admin_support_stats_per_day_item import AdminSupportStatsPerDayItem
    from ..models.admin_support_stats_products_item import AdminSupportStatsProductsItem
    from ..models.admin_support_stats_surfaces_item import AdminSupportStatsSurfacesItem
    from ..models.admin_support_stats_tickets import AdminSupportStatsTickets


T = TypeVar("T", bound="AdminSupportStats")


@_attrs_define
class AdminSupportStats:
    """
    Attributes:
        days (int):
        since (datetime.datetime):
        deflection (AdminSupportStatsDeflection):
        tickets (AdminSupportStatsTickets):
        per_day (list[AdminSupportStatsPerDayItem]):
        desks (list[AdminSupportStatsDesksItem]):
        products (list[AdminSupportStatsProductsItem]):
        surfaces (list[AdminSupportStatsSurfacesItem]):
    """

    days: int
    since: datetime.datetime
    deflection: AdminSupportStatsDeflection
    tickets: AdminSupportStatsTickets
    per_day: list[AdminSupportStatsPerDayItem]
    desks: list[AdminSupportStatsDesksItem]
    products: list[AdminSupportStatsProductsItem]
    surfaces: list[AdminSupportStatsSurfacesItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        days = self.days

        since = self.since.isoformat()

        deflection = self.deflection.to_dict()

        tickets = self.tickets.to_dict()

        per_day = []
        for per_day_item_data in self.per_day:
            per_day_item = per_day_item_data.to_dict()
            per_day.append(per_day_item)

        desks = []
        for desks_item_data in self.desks:
            desks_item = desks_item_data.to_dict()
            desks.append(desks_item)

        products = []
        for products_item_data in self.products:
            products_item = products_item_data.to_dict()
            products.append(products_item)

        surfaces = []
        for surfaces_item_data in self.surfaces:
            surfaces_item = surfaces_item_data.to_dict()
            surfaces.append(surfaces_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "days": days,
                "since": since,
                "deflection": deflection,
                "tickets": tickets,
                "per_day": per_day,
                "desks": desks,
                "products": products,
                "surfaces": surfaces,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_support_stats_deflection import AdminSupportStatsDeflection  # noqa: PLC0415
        from ..models.admin_support_stats_desks_item import AdminSupportStatsDesksItem  # noqa: PLC0415
        from ..models.admin_support_stats_per_day_item import AdminSupportStatsPerDayItem  # noqa: PLC0415
        from ..models.admin_support_stats_products_item import AdminSupportStatsProductsItem  # noqa: PLC0415
        from ..models.admin_support_stats_surfaces_item import AdminSupportStatsSurfacesItem  # noqa: PLC0415
        from ..models.admin_support_stats_tickets import AdminSupportStatsTickets  # noqa: PLC0415

        d = dict(src_dict)
        days = d.pop("days")

        since = datetime.datetime.fromisoformat(d.pop("since"))

        deflection = AdminSupportStatsDeflection.from_dict(d.pop("deflection"))

        tickets = AdminSupportStatsTickets.from_dict(d.pop("tickets"))

        per_day = []
        _per_day = d.pop("per_day")
        for per_day_item_data in _per_day:
            per_day_item = AdminSupportStatsPerDayItem.from_dict(per_day_item_data)

            per_day.append(per_day_item)

        desks = []
        _desks = d.pop("desks")
        for desks_item_data in _desks:
            desks_item = AdminSupportStatsDesksItem.from_dict(desks_item_data)

            desks.append(desks_item)

        products = []
        _products = d.pop("products")
        for products_item_data in _products:
            products_item = AdminSupportStatsProductsItem.from_dict(products_item_data)

            products.append(products_item)

        surfaces = []
        _surfaces = d.pop("surfaces")
        for surfaces_item_data in _surfaces:
            surfaces_item = AdminSupportStatsSurfacesItem.from_dict(surfaces_item_data)

            surfaces.append(surfaces_item)

        admin_support_stats = cls(
            days=days,
            since=since,
            deflection=deflection,
            tickets=tickets,
            per_day=per_day,
            desks=desks,
            products=products,
            surfaces=surfaces,
        )

        admin_support_stats.additional_properties = d
        return admin_support_stats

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
