from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.admin_boost_holder import AdminBoostHolder
    from ..models.admin_boost_report_summary_item import AdminBoostReportSummaryItem


T = TypeVar("T", bound="AdminBoostReport")


@_attrs_define
class AdminBoostReport:
    """
    Attributes:
        since (datetime.date):
        until (datetime.date):
        summary (list[AdminBoostReportSummaryItem]):
        holders (list[AdminBoostHolder]):
    """

    since: datetime.date
    until: datetime.date
    summary: list[AdminBoostReportSummaryItem]
    holders: list[AdminBoostHolder]

    def to_dict(self) -> dict[str, Any]:
        since = self.since.isoformat()

        until = self.until.isoformat()

        summary = []
        for summary_item_data in self.summary:
            summary_item = summary_item_data.to_dict()
            summary.append(summary_item)

        holders = []
        for holders_item_data in self.holders:
            holders_item = holders_item_data.to_dict()
            holders.append(holders_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "since": since,
                "until": until,
                "summary": summary,
                "holders": holders,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_boost_holder import AdminBoostHolder  # noqa: PLC0415
        from ..models.admin_boost_report_summary_item import AdminBoostReportSummaryItem  # noqa: PLC0415

        d = dict(src_dict)
        since = datetime.date.fromisoformat(d.pop("since"))

        until = datetime.date.fromisoformat(d.pop("until"))

        summary = []
        _summary = d.pop("summary")
        for summary_item_data in _summary:
            summary_item = AdminBoostReportSummaryItem.from_dict(summary_item_data)

            summary.append(summary_item)

        holders = []
        _holders = d.pop("holders")
        for holders_item_data in _holders:
            holders_item = AdminBoostHolder.from_dict(holders_item_data)

            holders.append(holders_item)

        admin_boost_report = cls(
            since=since,
            until=until,
            summary=summary,
            holders=holders,
        )

        return admin_boost_report
