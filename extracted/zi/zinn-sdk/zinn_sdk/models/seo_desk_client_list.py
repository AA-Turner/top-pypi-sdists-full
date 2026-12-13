from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.seo_client_summary import SeoClientSummary
    from ..models.seo_desk_price import SeoDeskPrice


T = TypeVar("T", bound="SeoDeskClientList")


@_attrs_define
class SeoDeskClientList:
    """
    Attributes:
        org_id (UUID):
        results (list[SeoClientSummary]):
        price (SeoDeskPrice): What rank checks cost you, in micros of USD Zinn® credit, from the `rank_check` price row.
            `null` when no price is set (no report is started then). `included_with_plan` is true when your active hosting
            plan (hosting, agency or reseller/white-label, in good standing) includes the desk: a report's rank checks then
            cost 0 (`report_rank_checks_micros` is 0) and `rank_check_micros` shows the list price.
    """

    org_id: UUID
    results: list[SeoClientSummary]
    price: SeoDeskPrice
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        org_id = str(self.org_id)

        results = []
        for results_item_data in self.results:
            results_item = results_item_data.to_dict()
            results.append(results_item)

        price = self.price.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "org_id": org_id,
                "results": results,
                "price": price,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_client_summary import SeoClientSummary  # noqa: PLC0415
        from ..models.seo_desk_price import SeoDeskPrice  # noqa: PLC0415

        d = dict(src_dict)
        org_id = UUID(d.pop("org_id"))

        results = []
        _results = d.pop("results")
        for results_item_data in _results:
            results_item = SeoClientSummary.from_dict(results_item_data)

            results.append(results_item)

        price = SeoDeskPrice.from_dict(d.pop("price"))

        seo_desk_client_list = cls(
            org_id=org_id,
            results=results,
            price=price,
        )

        seo_desk_client_list.additional_properties = d
        return seo_desk_client_list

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
