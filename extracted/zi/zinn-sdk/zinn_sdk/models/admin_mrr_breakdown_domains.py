from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.admin_mrr_breakdown_domains_by_currency_item import AdminMrrBreakdownDomainsByCurrencyItem
    from ..models.admin_mrr_breakdown_node import AdminMrrBreakdownNode


T = TypeVar("T", bound="AdminMrrBreakdownDomains")


@_attrs_define
class AdminMrrBreakdownDomains:
    """Owner 2026-11-26: domains are LEFT OUT of the MRR, in their own section: how many paid-up registered domains, their
    MRR (renewal / 12 per year of term) and annual run rate, per TLD.

        Attributes:
            count (int): Registered
            unpriced (int): Domains whose renewal could not be priced (counted in neither figure
            customers (int): Distinct organisations holding them.
            usd_minor (int | None):
            gbp_minor (int | None):
            arr_usd_minor (int | None):
            arr_gbp_minor (int | None):
            by_currency (list[AdminMrrBreakdownDomainsByCurrencyItem]):
            items (list[AdminMrrBreakdownNode]): One row per TLD.
    """

    count: int
    unpriced: int
    customers: int
    usd_minor: int | None
    gbp_minor: int | None
    arr_usd_minor: int | None
    arr_gbp_minor: int | None
    by_currency: list[AdminMrrBreakdownDomainsByCurrencyItem]
    items: list[AdminMrrBreakdownNode]

    def to_dict(self) -> dict[str, Any]:
        count = self.count

        unpriced = self.unpriced

        customers = self.customers

        usd_minor: int | None
        usd_minor = self.usd_minor

        gbp_minor: int | None
        gbp_minor = self.gbp_minor

        arr_usd_minor: int | None
        arr_usd_minor = self.arr_usd_minor

        arr_gbp_minor: int | None
        arr_gbp_minor = self.arr_gbp_minor

        by_currency = []
        for by_currency_item_data in self.by_currency:
            by_currency_item = by_currency_item_data.to_dict()
            by_currency.append(by_currency_item)

        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "count": count,
                "unpriced": unpriced,
                "customers": customers,
                "usd_minor": usd_minor,
                "gbp_minor": gbp_minor,
                "arr_usd_minor": arr_usd_minor,
                "arr_gbp_minor": arr_gbp_minor,
                "by_currency": by_currency,
                "items": items,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_mrr_breakdown_domains_by_currency_item import AdminMrrBreakdownDomainsByCurrencyItem  # noqa: PLC0415
        from ..models.admin_mrr_breakdown_node import AdminMrrBreakdownNode  # noqa: PLC0415

        d = dict(src_dict)
        count = d.pop("count")

        unpriced = d.pop("unpriced")

        customers = d.pop("customers")

        def _parse_usd_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        usd_minor = _parse_usd_minor(d.pop("usd_minor"))

        def _parse_gbp_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        gbp_minor = _parse_gbp_minor(d.pop("gbp_minor"))

        def _parse_arr_usd_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        arr_usd_minor = _parse_arr_usd_minor(d.pop("arr_usd_minor"))

        def _parse_arr_gbp_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        arr_gbp_minor = _parse_arr_gbp_minor(d.pop("arr_gbp_minor"))

        by_currency = []
        _by_currency = d.pop("by_currency")
        for by_currency_item_data in _by_currency:
            by_currency_item = AdminMrrBreakdownDomainsByCurrencyItem.from_dict(by_currency_item_data)

            by_currency.append(by_currency_item)

        items = []
        _items = d.pop("items")
        for items_item_data in _items:
            items_item = AdminMrrBreakdownNode.from_dict(items_item_data)

            items.append(items_item)

        admin_mrr_breakdown_domains = cls(
            count=count,
            unpriced=unpriced,
            customers=customers,
            usd_minor=usd_minor,
            gbp_minor=gbp_minor,
            arr_usd_minor=arr_usd_minor,
            arr_gbp_minor=arr_gbp_minor,
            by_currency=by_currency,
            items=items,
        )

        return admin_mrr_breakdown_domains
