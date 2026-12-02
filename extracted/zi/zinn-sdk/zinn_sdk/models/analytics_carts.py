from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.analytics_cart_row import AnalyticsCartRow
    from ..models.analytics_cart_totals import AnalyticsCartTotals


T = TypeVar("T", bound="AnalyticsCarts")


@_attrs_define
class AnalyticsCarts:
    """
    Attributes:
        since (datetime.date):
        until (datetime.date):
        totals (AnalyticsCartTotals):
        row_count (int): Baskets matching the filter before paging, so the screen can say what it truncated rather than
            showing a page that reads as the whole set.
        rows (list[AnalyticsCartRow]):
    """

    since: datetime.date
    until: datetime.date
    totals: AnalyticsCartTotals
    row_count: int
    rows: list[AnalyticsCartRow]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        since = self.since.isoformat()

        until = self.until.isoformat()

        totals = self.totals.to_dict()

        row_count = self.row_count

        rows = []
        for rows_item_data in self.rows:
            rows_item = rows_item_data.to_dict()
            rows.append(rows_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "since": since,
                "until": until,
                "totals": totals,
                "row_count": row_count,
                "rows": rows,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.analytics_cart_row import AnalyticsCartRow  # noqa: PLC0415
        from ..models.analytics_cart_totals import AnalyticsCartTotals  # noqa: PLC0415

        d = dict(src_dict)
        since = datetime.date.fromisoformat(d.pop("since"))

        until = datetime.date.fromisoformat(d.pop("until"))

        totals = AnalyticsCartTotals.from_dict(d.pop("totals"))

        row_count = d.pop("row_count")

        rows = []
        _rows = d.pop("rows")
        for rows_item_data in _rows:
            rows_item = AnalyticsCartRow.from_dict(rows_item_data)

            rows.append(rows_item)

        analytics_carts = cls(
            since=since,
            until=until,
            totals=totals,
            row_count=row_count,
            rows=rows,
        )

        analytics_carts.additional_properties = d
        return analytics_carts

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
