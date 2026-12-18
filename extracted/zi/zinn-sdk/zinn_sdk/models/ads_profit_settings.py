from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_profit_settings_value_basis import AdsProfitSettingsValueBasis
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_product_cost import AdsProductCost
    from ..models.ads_profit_source_fee import AdsProfitSourceFee


T = TypeVar("T", bound="AdsProfitSettings")


@_attrs_define
class AdsProfitSettings:
    """
    Attributes:
        value_basis (AdsProfitSettingsValueBasis | Unset):
        default_cost_bp (int | Unset): Cost of a product with no cost row, in basis points of its price.
        products (list[AdsProductCost] | Unset):
        sources (list[AdsProfitSourceFee] | Unset):
    """

    value_basis: AdsProfitSettingsValueBasis | Unset = UNSET
    default_cost_bp: int | Unset = UNSET
    products: list[AdsProductCost] | Unset = UNSET
    sources: list[AdsProfitSourceFee] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        value_basis: str | Unset = UNSET
        if not isinstance(self.value_basis, Unset):
            value_basis = self.value_basis.value

        default_cost_bp = self.default_cost_bp

        products: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.products, Unset):
            products = []
            for products_item_data in self.products:
                products_item = products_item_data.to_dict()
                products.append(products_item)

        sources: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.sources, Unset):
            sources = []
            for sources_item_data in self.sources:
                sources_item = sources_item_data.to_dict()
                sources.append(sources_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if value_basis is not UNSET:
            field_dict["value_basis"] = value_basis
        if default_cost_bp is not UNSET:
            field_dict["default_cost_bp"] = default_cost_bp
        if products is not UNSET:
            field_dict["products"] = products
        if sources is not UNSET:
            field_dict["sources"] = sources

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_product_cost import AdsProductCost  # noqa: PLC0415
        from ..models.ads_profit_source_fee import AdsProfitSourceFee  # noqa: PLC0415

        d = dict(src_dict)
        _value_basis = d.pop("value_basis", UNSET)
        value_basis: AdsProfitSettingsValueBasis | Unset
        if isinstance(_value_basis, Unset):
            value_basis = UNSET
        else:
            value_basis = AdsProfitSettingsValueBasis(_value_basis)

        default_cost_bp = d.pop("default_cost_bp", UNSET)

        _products = d.pop("products", UNSET)
        products: list[AdsProductCost] | Unset = UNSET
        if _products is not UNSET:
            products = []
            for products_item_data in _products:
                products_item = AdsProductCost.from_dict(products_item_data)

                products.append(products_item)

        _sources = d.pop("sources", UNSET)
        sources: list[AdsProfitSourceFee] | Unset = UNSET
        if _sources is not UNSET:
            sources = []
            for sources_item_data in _sources:
                sources_item = AdsProfitSourceFee.from_dict(sources_item_data)

                sources.append(sources_item)

        ads_profit_settings = cls(
            value_basis=value_basis,
            default_cost_bp=default_cost_bp,
            products=products,
            sources=sources,
        )

        ads_profit_settings.additional_properties = d
        return ads_profit_settings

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
