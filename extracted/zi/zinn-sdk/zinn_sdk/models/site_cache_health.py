from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_cache_health_problem import SiteCacheHealthProblem
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_cache_health_component_row import SiteCacheHealthComponentRow
    from ..models.site_cache_health_trend_point import SiteCacheHealthTrendPoint


T = TypeVar("T", bound="SiteCacheHealth")


@_attrs_define
class SiteCacheHealth:
    """
    Attributes:
        reported (bool):
        problems (list[SiteCacheHealthProblem]):
        received_at (datetime.datetime | Unset):
        plugin_version (str | Unset):
        licensed (bool | Unset):
        connected (bool | Unset):
        fallback (bool | Unset):
        last_error (str | Unset):
        hit_ratio_1h (float | None | Unset):
        hit_ratio_24h (float | None | Unset):
        requests_1h (int | Unset):
        avg_ms (float | None | Unset):
        server_hit_ratio (float | None | Unset):
        used_memory (int | None | Unset):
        maxmemory (int | None | Unset):
        evicted_keys (int | None | Unset):
        uncached_by (list[SiteCacheHealthComponentRow] | Unset):
        slow_queries_by (list[SiteCacheHealthComponentRow] | Unset):
        trend (list[SiteCacheHealthTrendPoint] | Unset): The site's hit ratio per UTC hour for the last 48 hours, oldest
            first (empty until the site has reported). A `null` ratio is "not measured", never 0.
    """

    reported: bool
    problems: list[SiteCacheHealthProblem]
    received_at: datetime.datetime | Unset = UNSET
    plugin_version: str | Unset = UNSET
    licensed: bool | Unset = UNSET
    connected: bool | Unset = UNSET
    fallback: bool | Unset = UNSET
    last_error: str | Unset = UNSET
    hit_ratio_1h: float | None | Unset = UNSET
    hit_ratio_24h: float | None | Unset = UNSET
    requests_1h: int | Unset = UNSET
    avg_ms: float | None | Unset = UNSET
    server_hit_ratio: float | None | Unset = UNSET
    used_memory: int | None | Unset = UNSET
    maxmemory: int | None | Unset = UNSET
    evicted_keys: int | None | Unset = UNSET
    uncached_by: list[SiteCacheHealthComponentRow] | Unset = UNSET
    slow_queries_by: list[SiteCacheHealthComponentRow] | Unset = UNSET
    trend: list[SiteCacheHealthTrendPoint] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        reported = self.reported

        problems = []
        for problems_item_data in self.problems:
            problems_item = problems_item_data.value
            problems.append(problems_item)

        received_at: str | Unset = UNSET
        if not isinstance(self.received_at, Unset):
            received_at = self.received_at.isoformat()

        plugin_version = self.plugin_version

        licensed = self.licensed

        connected = self.connected

        fallback = self.fallback

        last_error = self.last_error

        hit_ratio_1h: float | None | Unset
        if isinstance(self.hit_ratio_1h, Unset):
            hit_ratio_1h = UNSET
        else:
            hit_ratio_1h = self.hit_ratio_1h

        hit_ratio_24h: float | None | Unset
        if isinstance(self.hit_ratio_24h, Unset):
            hit_ratio_24h = UNSET
        else:
            hit_ratio_24h = self.hit_ratio_24h

        requests_1h = self.requests_1h

        avg_ms: float | None | Unset
        if isinstance(self.avg_ms, Unset):
            avg_ms = UNSET
        else:
            avg_ms = self.avg_ms

        server_hit_ratio: float | None | Unset
        if isinstance(self.server_hit_ratio, Unset):
            server_hit_ratio = UNSET
        else:
            server_hit_ratio = self.server_hit_ratio

        used_memory: int | None | Unset
        if isinstance(self.used_memory, Unset):
            used_memory = UNSET
        else:
            used_memory = self.used_memory

        maxmemory: int | None | Unset
        if isinstance(self.maxmemory, Unset):
            maxmemory = UNSET
        else:
            maxmemory = self.maxmemory

        evicted_keys: int | None | Unset
        if isinstance(self.evicted_keys, Unset):
            evicted_keys = UNSET
        else:
            evicted_keys = self.evicted_keys

        uncached_by: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.uncached_by, Unset):
            uncached_by = []
            for uncached_by_item_data in self.uncached_by:
                uncached_by_item = uncached_by_item_data.to_dict()
                uncached_by.append(uncached_by_item)

        slow_queries_by: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.slow_queries_by, Unset):
            slow_queries_by = []
            for slow_queries_by_item_data in self.slow_queries_by:
                slow_queries_by_item = slow_queries_by_item_data.to_dict()
                slow_queries_by.append(slow_queries_by_item)

        trend: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.trend, Unset):
            trend = []
            for trend_item_data in self.trend:
                trend_item = trend_item_data.to_dict()
                trend.append(trend_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "reported": reported,
                "problems": problems,
            }
        )
        if received_at is not UNSET:
            field_dict["received_at"] = received_at
        if plugin_version is not UNSET:
            field_dict["plugin_version"] = plugin_version
        if licensed is not UNSET:
            field_dict["licensed"] = licensed
        if connected is not UNSET:
            field_dict["connected"] = connected
        if fallback is not UNSET:
            field_dict["fallback"] = fallback
        if last_error is not UNSET:
            field_dict["last_error"] = last_error
        if hit_ratio_1h is not UNSET:
            field_dict["hit_ratio_1h"] = hit_ratio_1h
        if hit_ratio_24h is not UNSET:
            field_dict["hit_ratio_24h"] = hit_ratio_24h
        if requests_1h is not UNSET:
            field_dict["requests_1h"] = requests_1h
        if avg_ms is not UNSET:
            field_dict["avg_ms"] = avg_ms
        if server_hit_ratio is not UNSET:
            field_dict["server_hit_ratio"] = server_hit_ratio
        if used_memory is not UNSET:
            field_dict["used_memory"] = used_memory
        if maxmemory is not UNSET:
            field_dict["maxmemory"] = maxmemory
        if evicted_keys is not UNSET:
            field_dict["evicted_keys"] = evicted_keys
        if uncached_by is not UNSET:
            field_dict["uncached_by"] = uncached_by
        if slow_queries_by is not UNSET:
            field_dict["slow_queries_by"] = slow_queries_by
        if trend is not UNSET:
            field_dict["trend"] = trend

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_cache_health_component_row import SiteCacheHealthComponentRow  # noqa: PLC0415
        from ..models.site_cache_health_trend_point import SiteCacheHealthTrendPoint  # noqa: PLC0415

        d = dict(src_dict)
        reported = d.pop("reported")

        problems = []
        _problems = d.pop("problems")
        for problems_item_data in _problems:
            problems_item = SiteCacheHealthProblem(problems_item_data)

            problems.append(problems_item)

        _received_at = d.pop("received_at", UNSET)
        received_at: datetime.datetime | Unset
        if isinstance(_received_at, Unset):
            received_at = UNSET
        else:
            received_at = datetime.datetime.fromisoformat(_received_at)

        plugin_version = d.pop("plugin_version", UNSET)

        licensed = d.pop("licensed", UNSET)

        connected = d.pop("connected", UNSET)

        fallback = d.pop("fallback", UNSET)

        last_error = d.pop("last_error", UNSET)

        def _parse_hit_ratio_1h(data: object) -> float | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(float | None | Unset, data)

        hit_ratio_1h = _parse_hit_ratio_1h(d.pop("hit_ratio_1h", UNSET))

        def _parse_hit_ratio_24h(data: object) -> float | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(float | None | Unset, data)

        hit_ratio_24h = _parse_hit_ratio_24h(d.pop("hit_ratio_24h", UNSET))

        requests_1h = d.pop("requests_1h", UNSET)

        def _parse_avg_ms(data: object) -> float | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(float | None | Unset, data)

        avg_ms = _parse_avg_ms(d.pop("avg_ms", UNSET))

        def _parse_server_hit_ratio(data: object) -> float | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(float | None | Unset, data)

        server_hit_ratio = _parse_server_hit_ratio(d.pop("server_hit_ratio", UNSET))

        def _parse_used_memory(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        used_memory = _parse_used_memory(d.pop("used_memory", UNSET))

        def _parse_maxmemory(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        maxmemory = _parse_maxmemory(d.pop("maxmemory", UNSET))

        def _parse_evicted_keys(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        evicted_keys = _parse_evicted_keys(d.pop("evicted_keys", UNSET))

        _uncached_by = d.pop("uncached_by", UNSET)
        uncached_by: list[SiteCacheHealthComponentRow] | Unset = UNSET
        if _uncached_by is not UNSET:
            uncached_by = []
            for uncached_by_item_data in _uncached_by:
                uncached_by_item = SiteCacheHealthComponentRow.from_dict(uncached_by_item_data)

                uncached_by.append(uncached_by_item)

        _slow_queries_by = d.pop("slow_queries_by", UNSET)
        slow_queries_by: list[SiteCacheHealthComponentRow] | Unset = UNSET
        if _slow_queries_by is not UNSET:
            slow_queries_by = []
            for slow_queries_by_item_data in _slow_queries_by:
                slow_queries_by_item = SiteCacheHealthComponentRow.from_dict(slow_queries_by_item_data)

                slow_queries_by.append(slow_queries_by_item)

        _trend = d.pop("trend", UNSET)
        trend: list[SiteCacheHealthTrendPoint] | Unset = UNSET
        if _trend is not UNSET:
            trend = []
            for trend_item_data in _trend:
                trend_item = SiteCacheHealthTrendPoint.from_dict(trend_item_data)

                trend.append(trend_item)

        site_cache_health = cls(
            reported=reported,
            problems=problems,
            received_at=received_at,
            plugin_version=plugin_version,
            licensed=licensed,
            connected=connected,
            fallback=fallback,
            last_error=last_error,
            hit_ratio_1h=hit_ratio_1h,
            hit_ratio_24h=hit_ratio_24h,
            requests_1h=requests_1h,
            avg_ms=avg_ms,
            server_hit_ratio=server_hit_ratio,
            used_memory=used_memory,
            maxmemory=maxmemory,
            evicted_keys=evicted_keys,
            uncached_by=uncached_by,
            slow_queries_by=slow_queries_by,
            trend=trend,
        )

        site_cache_health.additional_properties = d
        return site_cache_health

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
