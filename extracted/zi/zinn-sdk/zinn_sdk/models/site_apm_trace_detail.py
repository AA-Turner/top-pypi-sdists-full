from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.site_apm_trace_cost import SiteApmTraceCost


T = TypeVar("T", bound="SiteApmTraceDetail")


@_attrs_define
class SiteApmTraceDetail:
    """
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
        costs (list[SiteApmTraceCost]):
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
    costs: list[SiteApmTraceCost]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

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

        costs = []
        for costs_item_data in self.costs:
            costs_item = costs_item_data.to_dict()
            costs.append(costs_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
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
                "costs": costs,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_apm_trace_cost import SiteApmTraceCost  # noqa: PLC0415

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

        costs = []
        _costs = d.pop("costs")
        for costs_item_data in _costs:
            costs_item = SiteApmTraceCost.from_dict(costs_item_data)

            costs.append(costs_item)

        site_apm_trace_detail = cls(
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
            costs=costs,
        )

        site_apm_trace_detail.additional_properties = d
        return site_apm_trace_detail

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
