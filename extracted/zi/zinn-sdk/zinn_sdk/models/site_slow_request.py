from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.site_slow_request_cache_miss_reasons_item import SiteSlowRequestCacheMissReasonsItem

T = TypeVar("T", bound="SiteSlowRequest")


@_attrs_define
class SiteSlowRequest:
    """One real request this site served, as measured on the machine by CloudLinux X-Ray (or, on a customer's own panel
    server, by its timed access log).

    ⛔ There is deliberately no visitor IP address here. The vendor's payload carries one; it is dropped at the parse
    boundary and no field for it exists at any layer beneath this schema.

        Attributes:
            request_id (int): The request's number within its tracing task. ⛔ Unique only within `task_id` — it restarts at
                1 for every task. Example: 277.
            task_id (str): The tracing task this request belongs to. Example: 31d0d7a0d3684a46b37832e4967bba95.
            url (str): The full URL that was requested. Example: https://example.com/shop/?s=blue.
            path (str): Just the path, for compact display. Example: /shop/.
            method (str): HTTP method. Example: GET.
            duration_ms (int): How long the request took to execute, in milliseconds. Example: 2242.
            started_at (datetime.datetime): When the request started.
            throttled_ms (int): Milliseconds the account spent **stopped** because it hit its resource ceiling. Reported
                separately from `duration_ms`, never folded into it: this is the number that means "the plan is too small"
                rather than "the code is slow". Example: 2358.
            io_throttled_ms (int): Milliseconds stopped at the account's disk-I/O ceiling. Example: 0.
            hit_limits (bool): Whether the account hit any resource ceiling during this request.
            has_error (bool): Whether PHP raised an error while serving it.
            error_text (str): The error, when there was one. Empty otherwise.
            cache_miss_reasons (list[SiteSlowRequestCacheMissReasonsItem]): Why this request could not be served from the
                page cache — empty when it was cacheable. Usually the entire explanation for a slow page that should be fast.
    """

    request_id: int
    task_id: str
    url: str
    path: str
    method: str
    duration_ms: int
    started_at: datetime.datetime
    throttled_ms: int
    io_throttled_ms: int
    hit_limits: bool
    has_error: bool
    error_text: str
    cache_miss_reasons: list[SiteSlowRequestCacheMissReasonsItem]

    def to_dict(self) -> dict[str, Any]:
        request_id = self.request_id

        task_id = self.task_id

        url = self.url

        path = self.path

        method = self.method

        duration_ms = self.duration_ms

        started_at = self.started_at.isoformat()

        throttled_ms = self.throttled_ms

        io_throttled_ms = self.io_throttled_ms

        hit_limits = self.hit_limits

        has_error = self.has_error

        error_text = self.error_text

        cache_miss_reasons = []
        for cache_miss_reasons_item_data in self.cache_miss_reasons:
            cache_miss_reasons_item = cache_miss_reasons_item_data.value
            cache_miss_reasons.append(cache_miss_reasons_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "request_id": request_id,
                "task_id": task_id,
                "url": url,
                "path": path,
                "method": method,
                "duration_ms": duration_ms,
                "started_at": started_at,
                "throttled_ms": throttled_ms,
                "io_throttled_ms": io_throttled_ms,
                "hit_limits": hit_limits,
                "has_error": has_error,
                "error_text": error_text,
                "cache_miss_reasons": cache_miss_reasons,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        request_id = d.pop("request_id")

        task_id = d.pop("task_id")

        url = d.pop("url")

        path = d.pop("path")

        method = d.pop("method")

        duration_ms = d.pop("duration_ms")

        started_at = datetime.datetime.fromisoformat(d.pop("started_at"))

        throttled_ms = d.pop("throttled_ms")

        io_throttled_ms = d.pop("io_throttled_ms")

        hit_limits = d.pop("hit_limits")

        has_error = d.pop("has_error")

        error_text = d.pop("error_text")

        cache_miss_reasons = []
        _cache_miss_reasons = d.pop("cache_miss_reasons")
        for cache_miss_reasons_item_data in _cache_miss_reasons:
            cache_miss_reasons_item = SiteSlowRequestCacheMissReasonsItem(cache_miss_reasons_item_data)

            cache_miss_reasons.append(cache_miss_reasons_item)

        site_slow_request = cls(
            request_id=request_id,
            task_id=task_id,
            url=url,
            path=path,
            method=method,
            duration_ms=duration_ms,
            started_at=started_at,
            throttled_ms=throttled_ms,
            io_throttled_ms=io_throttled_ms,
            hit_limits=hit_limits,
            has_error=has_error,
            error_text=error_text,
            cache_miss_reasons=cache_miss_reasons,
        )

        return site_slow_request
