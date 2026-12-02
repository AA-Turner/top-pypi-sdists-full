from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_profit_value_basis import AdsProfitValueBasis

if TYPE_CHECKING:
    from ..models.ads_product_cost import AdsProductCost
    from ..models.ads_profit_source_fee import AdsProfitSourceFee
    from ..models.ads_profit_summary import AdsProfitSummary


T = TypeVar("T", bound="AdsProfit")


@_attrs_define
class AdsProfit:
    """
    Attributes:
        connection_id (UUID):
        value_basis (AdsProfitValueBasis):
        default_cost_bp (int):
        products (list[AdsProductCost]):
        sources (list[AdsProfitSourceFee]):
        summary (AdsProfitSummary):
    """

    connection_id: UUID
    value_basis: AdsProfitValueBasis
    default_cost_bp: int
    products: list[AdsProductCost]
    sources: list[AdsProfitSourceFee]
    summary: AdsProfitSummary
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        connection_id = str(self.connection_id)

        value_basis = self.value_basis.value

        default_cost_bp = self.default_cost_bp

        products = []
        for products_item_data in self.products:
            products_item = products_item_data.to_dict()
            products.append(products_item)

        sources = []
        for sources_item_data in self.sources:
            sources_item = sources_item_data.to_dict()
            sources.append(sources_item)

        summary = self.summary.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "connection_id": connection_id,
                "value_basis": value_basis,
                "default_cost_bp": default_cost_bp,
                "products": products,
                "sources": sources,
                "summary": summary,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_product_cost import AdsProductCost  # noqa: PLC0415
        from ..models.ads_profit_source_fee import AdsProfitSourceFee  # noqa: PLC0415
        from ..models.ads_profit_summary import AdsProfitSummary  # noqa: PLC0415

        d = dict(src_dict)
        connection_id = UUID(d.pop("connection_id"))

        value_basis = AdsProfitValueBasis(d.pop("value_basis"))

        default_cost_bp = d.pop("default_cost_bp")

        products = []
        _products = d.pop("products")
        for products_item_data in _products:
            products_item = AdsProductCost.from_dict(products_item_data)

            products.append(products_item)

        sources = []
        _sources = d.pop("sources")
        for sources_item_data in _sources:
            sources_item = AdsProfitSourceFee.from_dict(sources_item_data)

            sources.append(sources_item)

        summary = AdsProfitSummary.from_dict(d.pop("summary"))

        ads_profit = cls(
            connection_id=connection_id,
            value_basis=value_basis,
            default_cost_bp=default_cost_bp,
            products=products,
            sources=sources,
            summary=summary,
        )

        ads_profit.additional_properties = d
        return ads_profit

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
