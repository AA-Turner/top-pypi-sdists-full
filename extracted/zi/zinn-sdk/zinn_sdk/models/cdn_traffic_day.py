from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="CdnTrafficDay")


@_attrs_define
class CdnTrafficDay:
    """
    Attributes:
        date (str):  Example: 2026-08-22.
        requests (int):  Example: 1821.
        bytes_ (int):  Example: 5642542.
        threats (int | None): Requests the edge classified as a threat and acted on. `null` when the site's CDN does not
            count threats (for example Bunny), never `0`: a zero would read as "nothing was blocked" when nothing was
            measured. Example: 8.
        uniques (int | None): Unique visitors; `null` when the site's CDN does not count them. Example: 80.
        cached_requests (int | None): Requests the edge answered from its cache; `null` when not reported. Example:
            1402.
    """

    date: str
    requests: int
    bytes_: int
    threats: int | None
    uniques: int | None
    cached_requests: int | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        date = self.date

        requests = self.requests

        bytes_ = self.bytes_

        threats: int | None
        threats = self.threats

        uniques: int | None
        uniques = self.uniques

        cached_requests: int | None
        cached_requests = self.cached_requests

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "date": date,
                "requests": requests,
                "bytes": bytes_,
                "threats": threats,
                "uniques": uniques,
                "cached_requests": cached_requests,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        date = d.pop("date")

        requests = d.pop("requests")

        bytes_ = d.pop("bytes")

        def _parse_threats(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        threats = _parse_threats(d.pop("threats"))

        def _parse_uniques(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        uniques = _parse_uniques(d.pop("uniques"))

        def _parse_cached_requests(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        cached_requests = _parse_cached_requests(d.pop("cached_requests"))

        cdn_traffic_day = cls(
            date=date,
            requests=requests,
            bytes_=bytes_,
            threats=threats,
            uniques=uniques,
            cached_requests=cached_requests,
        )

        cdn_traffic_day.additional_properties = d
        return cdn_traffic_day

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
