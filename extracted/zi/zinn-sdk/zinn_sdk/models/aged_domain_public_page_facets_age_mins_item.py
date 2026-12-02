from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AgedDomainPublicPageFacetsAgeMinsItem")


@_attrs_define
class AgedDomainPublicPageFacetsAgeMinsItem:
    """
    Attributes:
        years (int):
        max_added_year (int):
        count (int):
    """

    years: int
    max_added_year: int
    count: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        years = self.years

        max_added_year = self.max_added_year

        count = self.count

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "years": years,
                "max_added_year": max_added_year,
                "count": count,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        years = d.pop("years")

        max_added_year = d.pop("max_added_year")

        count = d.pop("count")

        aged_domain_public_page_facets_age_mins_item = cls(
            years=years,
            max_added_year=max_added_year,
            count=count,
        )

        aged_domain_public_page_facets_age_mins_item.additional_properties = d
        return aged_domain_public_page_facets_age_mins_item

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
