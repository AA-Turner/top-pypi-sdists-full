from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.admin_mrr_breakdown_customers_results_item import AdminMrrBreakdownCustomersResultsItem


T = TypeVar("T", bound="AdminMrrBreakdownCustomers")


@_attrs_define
class AdminMrrBreakdownCustomers:
    """
    Attributes:
        count (int):
        offset (int):
        limit (int):
        results (list[AdminMrrBreakdownCustomersResultsItem]):
    """

    count: int
    offset: int
    limit: int
    results: list[AdminMrrBreakdownCustomersResultsItem]

    def to_dict(self) -> dict[str, Any]:
        count = self.count

        offset = self.offset

        limit = self.limit

        results = []
        for results_item_data in self.results:
            results_item = results_item_data.to_dict()
            results.append(results_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "count": count,
                "offset": offset,
                "limit": limit,
                "results": results,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_mrr_breakdown_customers_results_item import AdminMrrBreakdownCustomersResultsItem  # noqa: PLC0415

        d = dict(src_dict)
        count = d.pop("count")

        offset = d.pop("offset")

        limit = d.pop("limit")

        results = []
        _results = d.pop("results")
        for results_item_data in _results:
            results_item = AdminMrrBreakdownCustomersResultsItem.from_dict(results_item_data)

            results.append(results_item)

        admin_mrr_breakdown_customers = cls(
            count=count,
            offset=offset,
            limit=limit,
            results=results,
        )

        return admin_mrr_breakdown_customers
