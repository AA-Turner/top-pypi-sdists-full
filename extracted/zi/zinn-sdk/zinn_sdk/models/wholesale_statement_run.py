from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="WholesaleStatementRun")


@_attrs_define
class WholesaleStatementRun:
    """
    Attributes:
        period_start (datetime.date):
        period_end (datetime.date):
    """

    period_start: datetime.date
    period_end: datetime.date

    def to_dict(self) -> dict[str, Any]:
        period_start = self.period_start.isoformat()

        period_end = self.period_end.isoformat()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "period_start": period_start,
                "period_end": period_end,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        period_start = datetime.date.fromisoformat(d.pop("period_start"))

        period_end = datetime.date.fromisoformat(d.pop("period_end"))

        wholesale_statement_run = cls(
            period_start=period_start,
            period_end=period_end,
        )

        return wholesale_statement_run
