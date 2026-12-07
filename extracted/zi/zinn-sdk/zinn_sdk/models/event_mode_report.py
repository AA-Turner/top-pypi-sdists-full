from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.exam_boost_limits import ExamBoostLimits


T = TypeVar("T", bound="EventModeReport")


@_attrs_define
class EventModeReport:
    """What a finished event mode window measured. Response times are `null` when no request was sampled in the window.

    Attributes:
        starts_at (datetime.datetime):
        ends_at (datetime.datetime):
        plan_resources (ExamBoostLimits): CloudLinux LVE limits as `lvectl` flags (speed, pmem, io, iops, maxEntryProcs,
            nproc).
        raised_resources (ExamBoostLimits): CloudLinux LVE limits as `lvectl` flags (speed, pmem, io, iops,
            maxEntryProcs, nproc).
        page_views (int):
        peak_daily_visitors (int):
        requests (int):
        sampled_requests (int):
        median_response_ms (int | None):
        p95_response_ms (int | None):
        slowest_response_ms (int | None):
        requests_at_limit (int):
    """

    starts_at: datetime.datetime
    ends_at: datetime.datetime
    plan_resources: ExamBoostLimits
    raised_resources: ExamBoostLimits
    page_views: int
    peak_daily_visitors: int
    requests: int
    sampled_requests: int
    median_response_ms: int | None
    p95_response_ms: int | None
    slowest_response_ms: int | None
    requests_at_limit: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        starts_at = self.starts_at.isoformat()

        ends_at = self.ends_at.isoformat()

        plan_resources = self.plan_resources.to_dict()

        raised_resources = self.raised_resources.to_dict()

        page_views = self.page_views

        peak_daily_visitors = self.peak_daily_visitors

        requests = self.requests

        sampled_requests = self.sampled_requests

        median_response_ms: int | None
        median_response_ms = self.median_response_ms

        p95_response_ms: int | None
        p95_response_ms = self.p95_response_ms

        slowest_response_ms: int | None
        slowest_response_ms = self.slowest_response_ms

        requests_at_limit = self.requests_at_limit

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "starts_at": starts_at,
                "ends_at": ends_at,
                "plan_resources": plan_resources,
                "raised_resources": raised_resources,
                "page_views": page_views,
                "peak_daily_visitors": peak_daily_visitors,
                "requests": requests,
                "sampled_requests": sampled_requests,
                "median_response_ms": median_response_ms,
                "p95_response_ms": p95_response_ms,
                "slowest_response_ms": slowest_response_ms,
                "requests_at_limit": requests_at_limit,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.exam_boost_limits import ExamBoostLimits  # noqa: PLC0415

        d = dict(src_dict)
        starts_at = datetime.datetime.fromisoformat(d.pop("starts_at"))

        ends_at = datetime.datetime.fromisoformat(d.pop("ends_at"))

        plan_resources = ExamBoostLimits.from_dict(d.pop("plan_resources"))

        raised_resources = ExamBoostLimits.from_dict(d.pop("raised_resources"))

        page_views = d.pop("page_views")

        peak_daily_visitors = d.pop("peak_daily_visitors")

        requests = d.pop("requests")

        sampled_requests = d.pop("sampled_requests")

        def _parse_median_response_ms(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        median_response_ms = _parse_median_response_ms(d.pop("median_response_ms"))

        def _parse_p95_response_ms(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        p95_response_ms = _parse_p95_response_ms(d.pop("p95_response_ms"))

        def _parse_slowest_response_ms(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        slowest_response_ms = _parse_slowest_response_ms(d.pop("slowest_response_ms"))

        requests_at_limit = d.pop("requests_at_limit")

        event_mode_report = cls(
            starts_at=starts_at,
            ends_at=ends_at,
            plan_resources=plan_resources,
            raised_resources=raised_resources,
            page_views=page_views,
            peak_daily_visitors=peak_daily_visitors,
            requests=requests,
            sampled_requests=sampled_requests,
            median_response_ms=median_response_ms,
            p95_response_ms=p95_response_ms,
            slowest_response_ms=slowest_response_ms,
            requests_at_limit=requests_at_limit,
        )

        event_mode_report.additional_properties = d
        return event_mode_report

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
