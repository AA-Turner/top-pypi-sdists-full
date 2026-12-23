from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.container_health_summary_worst import ContainerHealthSummaryWorst

if TYPE_CHECKING:
    from ..models.container_health_summary_counts import ContainerHealthSummaryCounts
    from ..models.container_health_summary_top_item import ContainerHealthSummaryTopItem


T = TypeVar("T", bound="ContainerHealthSummary")


@_attrs_define
class ContainerHealthSummary:
    """The app's last health report in short: the worst level, the counts and the top three findings. The full report is
    getContainerHealth. Never scanned is `scanned: false` with `worst: unknown`, never shown as clean.

        Attributes:
            scanned (bool):
            pending (bool): A scan is queued or running.
            release (int | None): The release the report is about.
            current (bool): The report is about the release now live (false until its first scan).
            scanned_at (datetime.datetime | None):
            worst (ContainerHealthSummaryWorst):
            counts (ContainerHealthSummaryCounts):
            top (list[ContainerHealthSummaryTopItem]):
    """

    scanned: bool
    pending: bool
    release: int | None
    current: bool
    scanned_at: datetime.datetime | None
    worst: ContainerHealthSummaryWorst
    counts: ContainerHealthSummaryCounts
    top: list[ContainerHealthSummaryTopItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        scanned = self.scanned

        pending = self.pending

        release: int | None
        release = self.release

        current = self.current

        scanned_at: None | str
        if isinstance(self.scanned_at, datetime.datetime):
            scanned_at = self.scanned_at.isoformat()
        else:
            scanned_at = self.scanned_at

        worst = self.worst.value

        counts = self.counts.to_dict()

        top = []
        for top_item_data in self.top:
            top_item = top_item_data.to_dict()
            top.append(top_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "scanned": scanned,
                "pending": pending,
                "release": release,
                "current": current,
                "scanned_at": scanned_at,
                "worst": worst,
                "counts": counts,
                "top": top,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.container_health_summary_counts import ContainerHealthSummaryCounts  # noqa: PLC0415
        from ..models.container_health_summary_top_item import ContainerHealthSummaryTopItem  # noqa: PLC0415

        d = dict(src_dict)
        scanned = d.pop("scanned")

        pending = d.pop("pending")

        def _parse_release(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        release = _parse_release(d.pop("release"))

        current = d.pop("current")

        def _parse_scanned_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                scanned_at_type_0 = datetime.datetime.fromisoformat(data)

                return scanned_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        scanned_at = _parse_scanned_at(d.pop("scanned_at"))

        worst = ContainerHealthSummaryWorst(d.pop("worst"))

        counts = ContainerHealthSummaryCounts.from_dict(d.pop("counts"))

        top = []
        _top = d.pop("top")
        for top_item_data in _top:
            top_item = ContainerHealthSummaryTopItem.from_dict(top_item_data)

            top.append(top_item)

        container_health_summary = cls(
            scanned=scanned,
            pending=pending,
            release=release,
            current=current,
            scanned_at=scanned_at,
            worst=worst,
            counts=counts,
            top=top,
        )

        container_health_summary.additional_properties = d
        return container_health_summary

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
