from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.cdn_traffic_day import CdnTrafficDay


T = TypeVar("T", bound="SiteCdnAnalytics")


@_attrs_define
class SiteCdnAnalytics:
    """
    Attributes:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        supported (bool):  Example: True.
        days (list[CdnTrafficDay]): Most recent first.
        total_requests (int):  Example: 14154.
        total_threats (int | None): `null` when the site's CDN does not count threats for every day in the window.
            Example: 29.
        total_bytes (int): Bytes the edge served in the window. Example: 40211988.
        cache_hit_ratio (float | None): Share of requests answered from the edge cache, 0 to 1. `null` when the CDN did
            not report cached requests for every day, or there were no requests. Example: 0.77.
    """

    site_id: UUID
    supported: bool
    days: list[CdnTrafficDay]
    total_requests: int
    total_threats: int | None
    total_bytes: int
    cache_hit_ratio: float | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        supported = self.supported

        days = []
        for days_item_data in self.days:
            days_item = days_item_data.to_dict()
            days.append(days_item)

        total_requests = self.total_requests

        total_threats: int | None
        total_threats = self.total_threats

        total_bytes = self.total_bytes

        cache_hit_ratio: float | None
        cache_hit_ratio = self.cache_hit_ratio

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "supported": supported,
                "days": days,
                "total_requests": total_requests,
                "total_threats": total_threats,
                "total_bytes": total_bytes,
                "cache_hit_ratio": cache_hit_ratio,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.cdn_traffic_day import CdnTrafficDay  # noqa: PLC0415

        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        supported = d.pop("supported")

        days = []
        _days = d.pop("days")
        for days_item_data in _days:
            days_item = CdnTrafficDay.from_dict(days_item_data)

            days.append(days_item)

        total_requests = d.pop("total_requests")

        def _parse_total_threats(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        total_threats = _parse_total_threats(d.pop("total_threats"))

        total_bytes = d.pop("total_bytes")

        def _parse_cache_hit_ratio(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        cache_hit_ratio = _parse_cache_hit_ratio(d.pop("cache_hit_ratio"))

        site_cdn_analytics = cls(
            site_id=site_id,
            supported=supported,
            days=days,
            total_requests=total_requests,
            total_threats=total_threats,
            total_bytes=total_bytes,
            cache_hit_ratio=cache_hit_ratio,
        )

        site_cdn_analytics.additional_properties = d
        return site_cdn_analytics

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
