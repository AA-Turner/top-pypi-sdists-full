from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.site_apm_trace_cost_kind import SiteApmTraceCostKind

T = TypeVar("T", bound="SiteApmTraceCost")


@_attrs_define
class SiteApmTraceCost:
    """One line of a kept request's breakdown — the function-level row.

    ⭐ `location` is `file:line` relative to the customer's own document root; the leading account directory is a shared-
    hosting internal and is cut at the parse boundary.

        Attributes:
            name (str):
            kind (SiteApmTraceCostKind):
            duration_ms (int):
            percent (float):
            calls (int):
            query (str): The already-redacted SQL for a `database_query` row, else empty. Literals are replaced by the
                vendor before we see them and are never restored here.
            location (str):
    """

    name: str
    kind: SiteApmTraceCostKind
    duration_ms: int
    percent: float
    calls: int
    query: str
    location: str

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        kind = self.kind.value

        duration_ms = self.duration_ms

        percent = self.percent

        calls = self.calls

        query = self.query

        location = self.location

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "name": name,
                "kind": kind,
                "duration_ms": duration_ms,
                "percent": percent,
                "calls": calls,
                "query": query,
                "location": location,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        kind = SiteApmTraceCostKind(d.pop("kind"))

        duration_ms = d.pop("duration_ms")

        percent = d.pop("percent")

        calls = d.pop("calls")

        query = d.pop("query")

        location = d.pop("location")

        site_apm_trace_cost = cls(
            name=name,
            kind=kind,
            duration_ms=duration_ms,
            percent=percent,
            calls=calls,
            query=query,
            location=location,
        )

        return site_apm_trace_cost
