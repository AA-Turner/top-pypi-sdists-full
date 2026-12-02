from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="SitePanelAllowance")


@_attrs_define
class SitePanelAllowance:
    """One metered resource: what it is, what is used and what is included.

    Attributes:
        resource (str): The engine's own key — `disk`, `inodes`, `bandwidth` or `database`. Example: disk.
        label (str): The customer-facing name, already in the requested language. Example: Disk space.
        unit (str): The unit the figures are in, as a CODE (`GB`, `MB`, `files`) which the plugin renders in the
            reader's own language. ⛔ Never a translated word — an English unit interpolated into a translated sentence is
            half-translated output in 57 languages. Example: GB.
        used (float | None): How much is used, in `unit`. ⛔ `null` means **not measured**, never zero — a database on
            hosting that cannot report one is permanently `null`.
        limit (float | None): What is included, in `unit`. ⛔ `null` means **no limit is set**, never zero and never
            unlimited.
        percent (int | None): Whole-number percentage of the allowance in use, or `null` when either figure is unknown
            or the limit is zero (which means *no limit* on this estate).
    """

    resource: str
    label: str
    unit: str
    used: float | None
    limit: float | None
    percent: int | None

    def to_dict(self) -> dict[str, Any]:
        resource = self.resource

        label = self.label

        unit = self.unit

        used: float | None
        used = self.used

        limit: float | None
        limit = self.limit

        percent: int | None
        percent = self.percent

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "resource": resource,
                "label": label,
                "unit": unit,
                "used": used,
                "limit": limit,
                "percent": percent,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        resource = d.pop("resource")

        label = d.pop("label")

        unit = d.pop("unit")

        def _parse_used(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        used = _parse_used(d.pop("used"))

        def _parse_limit(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        limit = _parse_limit(d.pop("limit"))

        def _parse_percent(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        percent = _parse_percent(d.pop("percent"))

        site_panel_allowance = cls(
            resource=resource,
            label=label,
            unit=unit,
            used=used,
            limit=limit,
            percent=percent,
        )

        return site_panel_allowance
