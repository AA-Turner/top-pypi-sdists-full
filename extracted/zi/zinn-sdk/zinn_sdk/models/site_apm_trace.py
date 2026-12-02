from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

T = TypeVar("T", bound="SiteApmTrace")


@_attrs_define
class SiteApmTrace:
    """One profiled request kept whole.

    ⛔ There is deliberately no `client_ip` field. The omission is enforced at the parse boundary —
    `engine.fleet.xray.SlowRequest` has no such attribute — so no layer beneath this schema could leak one even if
    somebody added the name here.

        Attributes:
            id (UUID):
            transaction (str):
            method (str):
            path (str): The path as traced, before normalisation — so a developer can reproduce the exact request, which the
                grouped transaction label deliberately cannot express.
            duration_ms (int):
            throttled_ms (int):
            io_throttled_ms (int):
            hit_limits (bool):
            has_error (bool):
            error_text (str):
            cache_miss_reasons (list[str]): Why this request bypassed the page cache; empty when it was cacheable.
            started_at (datetime.datetime):
    """

    id: UUID
    transaction: str
    method: str
    path: str
    duration_ms: int
    throttled_ms: int
    io_throttled_ms: int
    hit_limits: bool
    has_error: bool
    error_text: str
    cache_miss_reasons: list[str]
    started_at: datetime.datetime

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        transaction = self.transaction

        method = self.method

        path = self.path

        duration_ms = self.duration_ms

        throttled_ms = self.throttled_ms

        io_throttled_ms = self.io_throttled_ms

        hit_limits = self.hit_limits

        has_error = self.has_error

        error_text = self.error_text

        cache_miss_reasons = self.cache_miss_reasons

        started_at = self.started_at.isoformat()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "transaction": transaction,
                "method": method,
                "path": path,
                "duration_ms": duration_ms,
                "throttled_ms": throttled_ms,
                "io_throttled_ms": io_throttled_ms,
                "hit_limits": hit_limits,
                "has_error": has_error,
                "error_text": error_text,
                "cache_miss_reasons": cache_miss_reasons,
                "started_at": started_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        transaction = d.pop("transaction")

        method = d.pop("method")

        path = d.pop("path")

        duration_ms = d.pop("duration_ms")

        throttled_ms = d.pop("throttled_ms")

        io_throttled_ms = d.pop("io_throttled_ms")

        hit_limits = d.pop("hit_limits")

        has_error = d.pop("has_error")

        error_text = d.pop("error_text")

        cache_miss_reasons = cast(list[str], d.pop("cache_miss_reasons"))

        started_at = datetime.datetime.fromisoformat(d.pop("started_at"))

        site_apm_trace = cls(
            id=id,
            transaction=transaction,
            method=method,
            path=path,
            duration_ms=duration_ms,
            throttled_ms=throttled_ms,
            io_throttled_ms=io_throttled_ms,
            hit_limits=hit_limits,
            has_error=has_error,
            error_text=error_text,
            cache_miss_reasons=cache_miss_reasons,
            started_at=started_at,
        )

        return site_apm_trace
