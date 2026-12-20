from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ReportZinnHubMozUsageBody")


@_attrs_define
class ReportZinnHubMozUsageBody:
    """
    Attributes:
        day (datetime.date): The UTC day the rows were spent.
        rows (int): Moz rows (one per returned result) Zinn Hub® spent that day so far.
    """

    day: datetime.date
    rows: int

    def to_dict(self) -> dict[str, Any]:
        day = self.day.isoformat()

        rows = self.rows

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "day": day,
                "rows": rows,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        day = datetime.date.fromisoformat(d.pop("day"))

        rows = d.pop("rows")

        report_zinn_hub_moz_usage_body = cls(
            day=day,
            rows=rows,
        )

        return report_zinn_hub_moz_usage_body
