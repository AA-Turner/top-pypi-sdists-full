from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.content_target_facet_count import ContentTargetFacetCount


T = TypeVar("T", bound="ContentTargetFacets")


@_attrs_define
class ContentTargetFacets:
    """Filter counts over the whole matching set. ⛔ The `unknown` suitability count includes every site that has never been
    probed — a facet counting only stored rows would report `unknown: 0` on an estate where nothing had been checked.

        Attributes:
            total (int):
            suitability (list[ContentTargetFacetCount]):
            product_line (list[ContentTargetFacetCount]):
            cms (list[ContentTargetFacetCount]):
            group (list[ContentTargetFacetCount]):
    """

    total: int
    suitability: list[ContentTargetFacetCount]
    product_line: list[ContentTargetFacetCount]
    cms: list[ContentTargetFacetCount]
    group: list[ContentTargetFacetCount]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        total = self.total

        suitability = []
        for suitability_item_data in self.suitability:
            suitability_item = suitability_item_data.to_dict()
            suitability.append(suitability_item)

        product_line = []
        for product_line_item_data in self.product_line:
            product_line_item = product_line_item_data.to_dict()
            product_line.append(product_line_item)

        cms = []
        for cms_item_data in self.cms:
            cms_item = cms_item_data.to_dict()
            cms.append(cms_item)

        group = []
        for group_item_data in self.group:
            group_item = group_item_data.to_dict()
            group.append(group_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "total": total,
                "suitability": suitability,
                "product_line": product_line,
                "cms": cms,
                "group": group,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.content_target_facet_count import ContentTargetFacetCount  # noqa: PLC0415

        d = dict(src_dict)
        total = d.pop("total")

        suitability = []
        _suitability = d.pop("suitability")
        for suitability_item_data in _suitability:
            suitability_item = ContentTargetFacetCount.from_dict(suitability_item_data)

            suitability.append(suitability_item)

        product_line = []
        _product_line = d.pop("product_line")
        for product_line_item_data in _product_line:
            product_line_item = ContentTargetFacetCount.from_dict(product_line_item_data)

            product_line.append(product_line_item)

        cms = []
        _cms = d.pop("cms")
        for cms_item_data in _cms:
            cms_item = ContentTargetFacetCount.from_dict(cms_item_data)

            cms.append(cms_item)

        group = []
        _group = d.pop("group")
        for group_item_data in _group:
            group_item = ContentTargetFacetCount.from_dict(group_item_data)

            group.append(group_item)

        content_target_facets = cls(
            total=total,
            suitability=suitability,
            product_line=product_line,
            cms=cms,
            group=group,
        )

        content_target_facets.additional_properties = d
        return content_target_facets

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
