from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ArchiveSnapshotDay")


@_attrs_define
class ArchiveSnapshotDay:
    """
    Attributes:
        day (datetime.date): The calendar day, `YYYY-MM-DD`.
        captures (int): Captures the archive holds on this day.
        urls (int): Distinct URLs captured on this day.
        anchor_timestamp (str): The exact archive timestamp (`YYYYMMDDhhmmss`) a restore of this day anchors on, so the
            picker and the job agree on one instant.
    """

    day: datetime.date
    captures: int
    urls: int
    anchor_timestamp: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        day = self.day.isoformat()

        captures = self.captures

        urls = self.urls

        anchor_timestamp = self.anchor_timestamp

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "day": day,
                "captures": captures,
                "urls": urls,
                "anchor_timestamp": anchor_timestamp,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        day = datetime.date.fromisoformat(d.pop("day"))

        captures = d.pop("captures")

        urls = d.pop("urls")

        anchor_timestamp = d.pop("anchor_timestamp")

        archive_snapshot_day = cls(
            day=day,
            captures=captures,
            urls=urls,
            anchor_timestamp=anchor_timestamp,
        )

        archive_snapshot_day.additional_properties = d
        return archive_snapshot_day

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
