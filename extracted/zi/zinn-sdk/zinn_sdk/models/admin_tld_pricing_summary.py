from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.admin_tld_category import AdminTldCategory
    from ..models.admin_tld_sold import AdminTldSold


T = TypeVar("T", bound="AdminTldPricingSummary")


@_attrs_define
class AdminTldPricingSummary:
    """Counted server-side, never derived from the rows in hand. The tiles above this table used to be `.filter()` calls
    over page one rendered as facts about the catalogue, which is the defect `docs/45` §3.8 documents on the fleet
    screens.

        Attributes:
            default_margin_bps (int): The platform markup a row with no override and no category rule is priced at.
            orders_counted (int): Earned orders the ledger drew on — the denominator a reader needs to tell "clean data"
                from "an empty table", which otherwise look identical.
            matched (int): Offers matching the current `q`/`category` filter.
            catalogue (int): Offers in the whole catalogue, filter or no filter. Both counts are carried because "42 TLDs"
                while filtering and "1,482 TLDs" while browsing answer different questions, and one number cannot honestly serve
                both.
            active (int): Offers that are actually sellable — listed by the registrar and fully priced.
            lines_without_cost (int | Unset): Sales across the whole ledger whose wholesale was never captured. Every margin
                figure on this screen is computed over the complement of this number, so a reader who cannot see it is reading
                amounts that mean something else.
            categories (list[AdminTldCategory] | Unset): Each registry family's markup and how many extensions it governs.
            other_currency_sales (list[AdminTldSold] | Unset): Trade recorded in a currency other than the authored one.
                Reported separately rather than added in: 10 EUR + 10 USD is not 20 of anything.
    """

    default_margin_bps: int
    orders_counted: int
    matched: int
    catalogue: int
    active: int
    lines_without_cost: int | Unset = UNSET
    categories: list[AdminTldCategory] | Unset = UNSET
    other_currency_sales: list[AdminTldSold] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        default_margin_bps = self.default_margin_bps

        orders_counted = self.orders_counted

        matched = self.matched

        catalogue = self.catalogue

        active = self.active

        lines_without_cost = self.lines_without_cost

        categories: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.categories, Unset):
            categories = []
            for categories_item_data in self.categories:
                categories_item = categories_item_data.to_dict()
                categories.append(categories_item)

        other_currency_sales: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.other_currency_sales, Unset):
            other_currency_sales = []
            for other_currency_sales_item_data in self.other_currency_sales:
                other_currency_sales_item = other_currency_sales_item_data.to_dict()
                other_currency_sales.append(other_currency_sales_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "default_margin_bps": default_margin_bps,
                "orders_counted": orders_counted,
                "matched": matched,
                "catalogue": catalogue,
                "active": active,
            }
        )
        if lines_without_cost is not UNSET:
            field_dict["lines_without_cost"] = lines_without_cost
        if categories is not UNSET:
            field_dict["categories"] = categories
        if other_currency_sales is not UNSET:
            field_dict["other_currency_sales"] = other_currency_sales

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_tld_category import AdminTldCategory  # noqa: PLC0415
        from ..models.admin_tld_sold import AdminTldSold  # noqa: PLC0415

        d = dict(src_dict)
        default_margin_bps = d.pop("default_margin_bps")

        orders_counted = d.pop("orders_counted")

        matched = d.pop("matched")

        catalogue = d.pop("catalogue")

        active = d.pop("active")

        lines_without_cost = d.pop("lines_without_cost", UNSET)

        _categories = d.pop("categories", UNSET)
        categories: list[AdminTldCategory] | Unset = UNSET
        if _categories is not UNSET:
            categories = []
            for categories_item_data in _categories:
                categories_item = AdminTldCategory.from_dict(categories_item_data)

                categories.append(categories_item)

        _other_currency_sales = d.pop("other_currency_sales", UNSET)
        other_currency_sales: list[AdminTldSold] | Unset = UNSET
        if _other_currency_sales is not UNSET:
            other_currency_sales = []
            for other_currency_sales_item_data in _other_currency_sales:
                other_currency_sales_item = AdminTldSold.from_dict(other_currency_sales_item_data)

                other_currency_sales.append(other_currency_sales_item)

        admin_tld_pricing_summary = cls(
            default_margin_bps=default_margin_bps,
            orders_counted=orders_counted,
            matched=matched,
            catalogue=catalogue,
            active=active,
            lines_without_cost=lines_without_cost,
            categories=categories,
            other_currency_sales=other_currency_sales,
        )

        admin_tld_pricing_summary.additional_properties = d
        return admin_tld_pricing_summary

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
