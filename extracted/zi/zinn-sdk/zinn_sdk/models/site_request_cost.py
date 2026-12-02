from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.site_request_cost_kind import SiteRequestCostKind

T = TypeVar("T", bound="SiteRequestCost")


@_attrs_define
class SiteRequestCost:
    """One line of a request's breakdown — what consumed the time.

    Attributes:
        name (str): The plugin, extension, PHP function or database call. Example: litespeed-cache.
        kind (SiteRequestCostKind): What sort of cost this is. ⛔ `other` is a deliberate fall-through: a new CloudLinux
            row type must degrade to a rendered row, never to a failed screen.
        duration_ms (int): Milliseconds spent here, summed across every call site. Example: 554.
        percent (float): Share of the request's total time. Example: 24.73.
        calls (int): How many times it was called. Example: 5.
        query (str): The SQL, for a `database_query` row — with its literal values already replaced by the vendor. Empty
            for every other kind. Example: SELECT option_name FROM wp_options WHERE autoload IN ( 'xxx' ).
        location (str): `file:line` of the call site, relative to the site's own document root. Empty when there is no
            PHP file behind it (an extension has none). Example: wp-includes/class-wpdb.php:2351.
    """

    name: str
    kind: SiteRequestCostKind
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

        kind = SiteRequestCostKind(d.pop("kind"))

        duration_ms = d.pop("duration_ms")

        percent = d.pop("percent")

        calls = d.pop("calls")

        query = d.pop("query")

        location = d.pop("location")

        site_request_cost = cls(
            name=name,
            kind=kind,
            duration_ms=duration_ms,
            percent=percent,
            calls=calls,
            query=query,
            location=location,
        )

        return site_request_cost
