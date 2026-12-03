from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.seo_bing_page_stats_rows_item import SeoBingPageStatsRowsItem


T = TypeVar("T", bound="SeoBingPageStats")


@_attrs_define
class SeoBingPageStats:
    """
    Attributes:
        site_url (str):
        rows (list[SeoBingPageStatsRowsItem]):
    """

    site_url: str
    rows: list[SeoBingPageStatsRowsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_url = self.site_url

        rows = []
        for rows_item_data in self.rows:
            rows_item = rows_item_data.to_dict()
            rows.append(rows_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_url": site_url,
                "rows": rows,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_bing_page_stats_rows_item import SeoBingPageStatsRowsItem  # noqa: PLC0415

        d = dict(src_dict)
        site_url = d.pop("site_url")

        rows = []
        _rows = d.pop("rows")
        for rows_item_data in _rows:
            rows_item = SeoBingPageStatsRowsItem.from_dict(rows_item_data)

            rows.append(rows_item)

        seo_bing_page_stats = cls(
            site_url=site_url,
            rows=rows,
        )

        seo_bing_page_stats.additional_properties = d
        return seo_bing_page_stats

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
