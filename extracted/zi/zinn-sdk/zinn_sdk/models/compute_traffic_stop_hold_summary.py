from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ComputeTrafficStopHoldSummary")


@_attrs_define
class ComputeTrafficStopHoldSummary:
    """A staff hold on the traffic stop, as the customer sees it.

    Attributes:
        held_until (datetime.datetime):
        extra_gb (int):
    """

    held_until: datetime.datetime
    extra_gb: int

    def to_dict(self) -> dict[str, Any]:
        held_until = self.held_until.isoformat()

        extra_gb = self.extra_gb

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "held_until": held_until,
                "extra_gb": extra_gb,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        held_until = datetime.datetime.fromisoformat(d.pop("held_until"))

        extra_gb = d.pop("extra_gb")

        compute_traffic_stop_hold_summary = cls(
            held_until=held_until,
            extra_gb=extra_gb,
        )

        return compute_traffic_stop_hold_summary
