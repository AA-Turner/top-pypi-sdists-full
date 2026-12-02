from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_search_analytics_query_dimension_filter_groups_item_filters_item_dimension import (
    SeoSearchAnalyticsQueryDimensionFilterGroupsItemFiltersItemDimension,
)
from ..models.seo_search_analytics_query_dimension_filter_groups_item_filters_item_operator import (
    SeoSearchAnalyticsQueryDimensionFilterGroupsItemFiltersItemOperator,
)
from ..types import UNSET, Unset

T = TypeVar("T", bound="SeoSearchAnalyticsQueryDimensionFilterGroupsItemFiltersItem")


@_attrs_define
class SeoSearchAnalyticsQueryDimensionFilterGroupsItemFiltersItem:
    """
    Attributes:
        dimension (SeoSearchAnalyticsQueryDimensionFilterGroupsItemFiltersItemDimension):
        expression (str):
        operator (SeoSearchAnalyticsQueryDimensionFilterGroupsItemFiltersItemOperator | Unset):
    """

    dimension: SeoSearchAnalyticsQueryDimensionFilterGroupsItemFiltersItemDimension
    expression: str
    operator: SeoSearchAnalyticsQueryDimensionFilterGroupsItemFiltersItemOperator | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        dimension = self.dimension.value

        expression = self.expression

        operator: str | Unset = UNSET
        if not isinstance(self.operator, Unset):
            operator = self.operator.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "dimension": dimension,
                "expression": expression,
            }
        )
        if operator is not UNSET:
            field_dict["operator"] = operator

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        dimension = SeoSearchAnalyticsQueryDimensionFilterGroupsItemFiltersItemDimension(d.pop("dimension"))

        expression = d.pop("expression")

        _operator = d.pop("operator", UNSET)
        operator: SeoSearchAnalyticsQueryDimensionFilterGroupsItemFiltersItemOperator | Unset
        if isinstance(_operator, Unset):
            operator = UNSET
        else:
            operator = SeoSearchAnalyticsQueryDimensionFilterGroupsItemFiltersItemOperator(_operator)

        seo_search_analytics_query_dimension_filter_groups_item_filters_item = cls(
            dimension=dimension,
            expression=expression,
            operator=operator,
        )

        seo_search_analytics_query_dimension_filter_groups_item_filters_item.additional_properties = d
        return seo_search_analytics_query_dimension_filter_groups_item_filters_item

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
