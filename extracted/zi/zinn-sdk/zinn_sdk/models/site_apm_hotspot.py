from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.site_apm_hotspot_kind import SiteApmHotspotKind

T = TypeVar("T", bound="SiteApmHotspot")


@_attrs_define
class SiteApmHotspot:
    """One ranked cost — the slow plugin, PHP extension, PHP function or database query, folded across every profiled
    request in the window.

        Attributes:
            kind (SiteApmHotspotKind): `other` is the fall-through, so a new vendor type degrades to a rendered row rather
                than to a 500 on a performance screen.
            name (str):
            samples (int):
            total_ms (int):
            avg_duration_ms (int):
            calls (int):
    """

    kind: SiteApmHotspotKind
    name: str
    samples: int
    total_ms: int
    avg_duration_ms: int
    calls: int

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        name = self.name

        samples = self.samples

        total_ms = self.total_ms

        avg_duration_ms = self.avg_duration_ms

        calls = self.calls

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "kind": kind,
                "name": name,
                "samples": samples,
                "total_ms": total_ms,
                "avg_duration_ms": avg_duration_ms,
                "calls": calls,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = SiteApmHotspotKind(d.pop("kind"))

        name = d.pop("name")

        samples = d.pop("samples")

        total_ms = d.pop("total_ms")

        avg_duration_ms = d.pop("avg_duration_ms")

        calls = d.pop("calls")

        site_apm_hotspot = cls(
            kind=kind,
            name=name,
            samples=samples,
            total_ms=total_ms,
            avg_duration_ms=avg_duration_ms,
            calls=calls,
        )

        return site_apm_hotspot
