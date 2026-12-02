from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="SiteApmTimelinePoint")


@_attrs_define
class SiteApmTimelinePoint:
    """One hour of the site's PHP execution time.

    Attributes:
        hour (datetime.datetime):
        requests (int):
        avg_duration_ms (int):
    """

    hour: datetime.datetime
    requests: int
    avg_duration_ms: int

    def to_dict(self) -> dict[str, Any]:
        hour = self.hour.isoformat()

        requests = self.requests

        avg_duration_ms = self.avg_duration_ms

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "hour": hour,
                "requests": requests,
                "avg_duration_ms": avg_duration_ms,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        hour = datetime.datetime.fromisoformat(d.pop("hour"))

        requests = d.pop("requests")

        avg_duration_ms = d.pop("avg_duration_ms")

        site_apm_timeline_point = cls(
            hour=hour,
            requests=requests,
            avg_duration_ms=avg_duration_ms,
        )

        return site_apm_timeline_point
