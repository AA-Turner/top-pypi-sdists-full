from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ComputeTrafficAutoTopUp")


@_attrs_define
class ComputeTrafficAutoTopUp:
    """section 4 (owner Q6). Opt-in auto top-up from Zinn® credit ONLY, never a card: `tb` TB are bought when the server is
    forecast to run out within 24 hours, at most `max_packs_per_period` times a month. Off by default.

        Attributes:
            enabled (bool):
            tb (int):
            max_packs_per_period (int):
    """

    enabled: bool
    tb: int
    max_packs_per_period: int

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        tb = self.tb

        max_packs_per_period = self.max_packs_per_period

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "enabled": enabled,
                "tb": tb,
                "max_packs_per_period": max_packs_per_period,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        enabled = d.pop("enabled")

        tb = d.pop("tb")

        max_packs_per_period = d.pop("max_packs_per_period")

        compute_traffic_auto_top_up = cls(
            enabled=enabled,
            tb=tb,
            max_packs_per_period=max_packs_per_period,
        )

        return compute_traffic_auto_top_up
