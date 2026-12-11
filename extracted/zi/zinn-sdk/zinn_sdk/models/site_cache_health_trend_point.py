from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteCacheHealthTrendPoint")


@_attrs_define
class SiteCacheHealthTrendPoint:
    """
    Attributes:
        hour (datetime.datetime):
        requests (int):
        hit_ratio (float | None | Unset):
        server_hit_ratio (float | None | Unset):
    """

    hour: datetime.datetime
    requests: int
    hit_ratio: float | None | Unset = UNSET
    server_hit_ratio: float | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        hour = self.hour.isoformat()

        requests = self.requests

        hit_ratio: float | None | Unset
        if isinstance(self.hit_ratio, Unset):
            hit_ratio = UNSET
        else:
            hit_ratio = self.hit_ratio

        server_hit_ratio: float | None | Unset
        if isinstance(self.server_hit_ratio, Unset):
            server_hit_ratio = UNSET
        else:
            server_hit_ratio = self.server_hit_ratio

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "hour": hour,
                "requests": requests,
            }
        )
        if hit_ratio is not UNSET:
            field_dict["hit_ratio"] = hit_ratio
        if server_hit_ratio is not UNSET:
            field_dict["server_hit_ratio"] = server_hit_ratio

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        hour = datetime.datetime.fromisoformat(d.pop("hour"))

        requests = d.pop("requests")

        def _parse_hit_ratio(data: object) -> float | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(float | None | Unset, data)

        hit_ratio = _parse_hit_ratio(d.pop("hit_ratio", UNSET))

        def _parse_server_hit_ratio(data: object) -> float | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(float | None | Unset, data)

        server_hit_ratio = _parse_server_hit_ratio(d.pop("server_hit_ratio", UNSET))

        site_cache_health_trend_point = cls(
            hour=hour,
            requests=requests,
            hit_ratio=hit_ratio,
            server_hit_ratio=server_hit_ratio,
        )

        site_cache_health_trend_point.additional_properties = d
        return site_cache_health_trend_point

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
