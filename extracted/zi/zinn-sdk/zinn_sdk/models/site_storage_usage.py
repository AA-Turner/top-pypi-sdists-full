from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="SiteStorageUsage")


@_attrs_define
class SiteStorageUsage:
    """One resource of a site (disk in MB, or files), in stored units. `limit` is `base + packs` (plus any staff grant);
    `-1` is unlimited and null is not provisioned.

        Attributes:
            used (int | None):
            limit (int | None):
            base (int | None):
            packs (int):
            percent (float | None):
            measured_at (datetime.datetime | None):
    """

    used: int | None
    limit: int | None
    base: int | None
    packs: int
    percent: float | None
    measured_at: datetime.datetime | None

    def to_dict(self) -> dict[str, Any]:
        used: int | None
        used = self.used

        limit: int | None
        limit = self.limit

        base: int | None
        base = self.base

        packs = self.packs

        percent: float | None
        percent = self.percent

        measured_at: None | str
        if isinstance(self.measured_at, datetime.datetime):
            measured_at = self.measured_at.isoformat()
        else:
            measured_at = self.measured_at

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "used": used,
                "limit": limit,
                "base": base,
                "packs": packs,
                "percent": percent,
                "measured_at": measured_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_used(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        used = _parse_used(d.pop("used"))

        def _parse_limit(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        limit = _parse_limit(d.pop("limit"))

        def _parse_base(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        base = _parse_base(d.pop("base"))

        packs = d.pop("packs")

        def _parse_percent(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        percent = _parse_percent(d.pop("percent"))

        def _parse_measured_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                measured_at_type_0 = datetime.datetime.fromisoformat(data)

                return measured_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        measured_at = _parse_measured_at(d.pop("measured_at"))

        site_storage_usage = cls(
            used=used,
            limit=limit,
            base=base,
            packs=packs,
            percent=percent,
            measured_at=measured_at,
        )

        return site_storage_usage
