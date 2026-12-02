from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.admin_lifecycle_ad_followup_counts import AdminLifecycleAdFollowupCounts
    from ..models.admin_lifecycle_ad_followup_window_by_source import AdminLifecycleAdFollowupWindowBySource


T = TypeVar("T", bound="AdminLifecycleAdFollowupWindow")


@_attrs_define
class AdminLifecycleAdFollowupWindow:
    """
    Attributes:
        sequence (str):
        days (int):
        since (datetime.datetime):
        until (datetime.datetime):
        by_source (AdminLifecycleAdFollowupWindowBySource):
        total (AdminLifecycleAdFollowupCounts):
    """

    sequence: str
    days: int
    since: datetime.datetime
    until: datetime.datetime
    by_source: AdminLifecycleAdFollowupWindowBySource
    total: AdminLifecycleAdFollowupCounts
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        sequence = self.sequence

        days = self.days

        since = self.since.isoformat()

        until = self.until.isoformat()

        by_source = self.by_source.to_dict()

        total = self.total.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "sequence": sequence,
                "days": days,
                "since": since,
                "until": until,
                "by_source": by_source,
                "total": total,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_lifecycle_ad_followup_counts import AdminLifecycleAdFollowupCounts  # noqa: PLC0415
        from ..models.admin_lifecycle_ad_followup_window_by_source import AdminLifecycleAdFollowupWindowBySource  # noqa: PLC0415

        d = dict(src_dict)
        sequence = d.pop("sequence")

        days = d.pop("days")

        since = datetime.datetime.fromisoformat(d.pop("since"))

        until = datetime.datetime.fromisoformat(d.pop("until"))

        by_source = AdminLifecycleAdFollowupWindowBySource.from_dict(d.pop("by_source"))

        total = AdminLifecycleAdFollowupCounts.from_dict(d.pop("total"))

        admin_lifecycle_ad_followup_window = cls(
            sequence=sequence,
            days=days,
            since=since,
            until=until,
            by_source=by_source,
            total=total,
        )

        admin_lifecycle_ad_followup_window.additional_properties = d
        return admin_lifecycle_ad_followup_window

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
