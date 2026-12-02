from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="AdminMrrTrials")


@_attrs_define
class AdminMrrTrials:
    """Active trials — NEVER revenue. `would_be_*` is the monthly USD list price they would pay.

    Attributes:
        count (int):
        would_be_usd_minor (int):
        would_be_gbp_minor (int | None):
        unpriced (int): Trials whose plan has no monthly USD price (counted
    """

    count: int
    would_be_usd_minor: int
    would_be_gbp_minor: int | None
    unpriced: int

    def to_dict(self) -> dict[str, Any]:
        count = self.count

        would_be_usd_minor = self.would_be_usd_minor

        would_be_gbp_minor: int | None
        would_be_gbp_minor = self.would_be_gbp_minor

        unpriced = self.unpriced

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "count": count,
                "would_be_usd_minor": would_be_usd_minor,
                "would_be_gbp_minor": would_be_gbp_minor,
                "unpriced": unpriced,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        count = d.pop("count")

        would_be_usd_minor = d.pop("would_be_usd_minor")

        def _parse_would_be_gbp_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        would_be_gbp_minor = _parse_would_be_gbp_minor(d.pop("would_be_gbp_minor"))

        unpriced = d.pop("unpriced")

        admin_mrr_trials = cls(
            count=count,
            would_be_usd_minor=would_be_usd_minor,
            would_be_gbp_minor=would_be_gbp_minor,
            unpriced=unpriced,
        )

        return admin_mrr_trials
