from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SeoIndexCheckResultsItem")


@_attrs_define
class SeoIndexCheckResultsItem:
    """
    Attributes:
        url (str):
        indexed (bool | None): `null` is unknown, never not-indexed.
        estimated_pages (int | None): Google's own loose estimate for the address — a trend, not a count.
    """

    url: str
    indexed: bool | None
    estimated_pages: int | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        url = self.url

        indexed: bool | None
        indexed = self.indexed

        estimated_pages: int | None
        estimated_pages = self.estimated_pages

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "url": url,
                "indexed": indexed,
                "estimated_pages": estimated_pages,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        url = d.pop("url")

        def _parse_indexed(data: object) -> bool | None:
            if data is None:
                return data
            return cast(bool | None, data)

        indexed = _parse_indexed(d.pop("indexed"))

        def _parse_estimated_pages(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        estimated_pages = _parse_estimated_pages(d.pop("estimated_pages"))

        seo_index_check_results_item = cls(
            url=url,
            indexed=indexed,
            estimated_pages=estimated_pages,
        )

        seo_index_check_results_item.additional_properties = d
        return seo_index_check_results_item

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
