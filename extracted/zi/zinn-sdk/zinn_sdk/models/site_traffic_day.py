from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SiteTrafficDay")


@_attrs_define
class SiteTrafficDay:
    """One measured UTC day of a site's visitor figures, counted from the web server's own log.

    Attributes:
        day (datetime.date): The UTC day.
        visits (int): Different visitor addresses that day, automated visitors included.
        page_views (int): Pages opened by people. Automated visitors, files, redirects and errors are not counted.
        automated_page_views (int): Pages opened by search engines, AI crawlers and other automated visitors.
    """

    day: datetime.date
    visits: int
    page_views: int
    automated_page_views: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        day = self.day.isoformat()

        visits = self.visits

        page_views = self.page_views

        automated_page_views = self.automated_page_views

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "day": day,
                "visits": visits,
                "page_views": page_views,
                "automated_page_views": automated_page_views,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        day = datetime.date.fromisoformat(d.pop("day"))

        visits = d.pop("visits")

        page_views = d.pop("page_views")

        automated_page_views = d.pop("automated_page_views")

        site_traffic_day = cls(
            day=day,
            visits=visits,
            page_views=page_views,
            automated_page_views=automated_page_views,
        )

        site_traffic_day.additional_properties = d
        return site_traffic_day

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
