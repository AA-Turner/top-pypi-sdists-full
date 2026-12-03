from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SeoBingPageStatsRowsItem")


@_attrs_define
class SeoBingPageStatsRowsItem:
    """
    Attributes:
        date (datetime.date):
        page (str):
        clicks (int):
        impressions (int):
        avg_click_position (float | None):
        avg_impression_position (float | None):
    """

    date: datetime.date
    page: str
    clicks: int
    impressions: int
    avg_click_position: float | None
    avg_impression_position: float | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        date = self.date.isoformat()

        page = self.page

        clicks = self.clicks

        impressions = self.impressions

        avg_click_position: float | None
        avg_click_position = self.avg_click_position

        avg_impression_position: float | None
        avg_impression_position = self.avg_impression_position

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "date": date,
                "page": page,
                "clicks": clicks,
                "impressions": impressions,
                "avg_click_position": avg_click_position,
                "avg_impression_position": avg_impression_position,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        date = datetime.date.fromisoformat(d.pop("date"))

        page = d.pop("page")

        clicks = d.pop("clicks")

        impressions = d.pop("impressions")

        def _parse_avg_click_position(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        avg_click_position = _parse_avg_click_position(d.pop("avg_click_position"))

        def _parse_avg_impression_position(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        avg_impression_position = _parse_avg_impression_position(d.pop("avg_impression_position"))

        seo_bing_page_stats_rows_item = cls(
            date=date,
            page=page,
            clicks=clicks,
            impressions=impressions,
            avg_click_position=avg_click_position,
            avg_impression_position=avg_impression_position,
        )

        seo_bing_page_stats_rows_item.additional_properties = d
        return seo_bing_page_stats_rows_item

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
