from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminFootprintOverviewQueue")


@_attrs_define
class AdminFootprintOverviewQueue:
    """
    Attributes:
        runs_running (int):
        sites_pending (int): Sites waiting to be read
        oldest_running_started_at (datetime.datetime | None | Unset):
    """

    runs_running: int
    sites_pending: int
    oldest_running_started_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        runs_running = self.runs_running

        sites_pending = self.sites_pending

        oldest_running_started_at: None | str | Unset
        if isinstance(self.oldest_running_started_at, Unset):
            oldest_running_started_at = UNSET
        elif isinstance(self.oldest_running_started_at, datetime.datetime):
            oldest_running_started_at = self.oldest_running_started_at.isoformat()
        else:
            oldest_running_started_at = self.oldest_running_started_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "runs_running": runs_running,
                "sites_pending": sites_pending,
            }
        )
        if oldest_running_started_at is not UNSET:
            field_dict["oldest_running_started_at"] = oldest_running_started_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        runs_running = d.pop("runs_running")

        sites_pending = d.pop("sites_pending")

        def _parse_oldest_running_started_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                oldest_running_started_at_type_0 = datetime.datetime.fromisoformat(data)

                return oldest_running_started_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        oldest_running_started_at = _parse_oldest_running_started_at(d.pop("oldest_running_started_at", UNSET))

        admin_footprint_overview_queue = cls(
            runs_running=runs_running,
            sites_pending=sites_pending,
            oldest_running_started_at=oldest_running_started_at,
        )

        admin_footprint_overview_queue.additional_properties = d
        return admin_footprint_overview_queue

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
