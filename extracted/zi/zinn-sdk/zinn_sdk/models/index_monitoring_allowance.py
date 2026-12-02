from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="IndexMonitoringAllowance")


@_attrs_define
class IndexMonitoringAllowance:
    """One counted allowance, always with its denominator. ⛔ `remaining` alone is not renderable: it reads the same on an
    allowance of 3 with nothing used as on an allowance of 100 with 97 used, and only one of those is worth offering an
    upgrade for.

        Attributes:
            allowance (int): How many this plan and its add-ons permit. `0` means none is bought.
            used (int): How many rows exist. May exceed `allowance` after a downgrade.
            remaining (int): `allowance - used`, floored at zero. ⛔ Never negative — a downgraded account shows `0`
                remaining and keeps its rows; see `monitored` on each target.
    """

    allowance: int
    used: int
    remaining: int

    def to_dict(self) -> dict[str, Any]:
        allowance = self.allowance

        used = self.used

        remaining = self.remaining

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "allowance": allowance,
                "used": used,
                "remaining": remaining,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        allowance = d.pop("allowance")

        used = d.pop("used")

        remaining = d.pop("remaining")

        index_monitoring_allowance = cls(
            allowance=allowance,
            used=used,
            remaining=remaining,
        )

        return index_monitoring_allowance
