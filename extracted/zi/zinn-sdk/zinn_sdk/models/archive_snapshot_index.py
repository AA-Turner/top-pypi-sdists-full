from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.archive_snapshot_index_state import ArchiveSnapshotIndexState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.archive_snapshot_day import ArchiveSnapshotDay


T = TypeVar("T", bound="ArchiveSnapshotIndex")


@_attrs_define
class ArchiveSnapshotIndex:
    """
    Attributes:
        domain (str):
        state (ArchiveSnapshotIndexState): Four states, and they are not interchangeable — collapsing `error` into
            `pending` leaves a customer watching a spinner for something that will never arrive.
        days (list[ArchiveSnapshotDay]):
        total_captures (int):
        truncated (bool): True when the archive stopped short of the whole index. Reported rather than swallowed: a
            picker showing the first 50,000 of 400,000 captures while implying completeness tells the customer their site's
            best years do not exist.
        error (str): Why the last refresh failed; empty when it did not.
        fetched_at (datetime.datetime | None | Unset):
    """

    domain: str
    state: ArchiveSnapshotIndexState
    days: list[ArchiveSnapshotDay]
    total_captures: int
    truncated: bool
    error: str
    fetched_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        domain = self.domain

        state = self.state.value

        days = []
        for days_item_data in self.days:
            days_item = days_item_data.to_dict()
            days.append(days_item)

        total_captures = self.total_captures

        truncated = self.truncated

        error = self.error

        fetched_at: None | str | Unset
        if isinstance(self.fetched_at, Unset):
            fetched_at = UNSET
        elif isinstance(self.fetched_at, datetime.datetime):
            fetched_at = self.fetched_at.isoformat()
        else:
            fetched_at = self.fetched_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "domain": domain,
                "state": state,
                "days": days,
                "total_captures": total_captures,
                "truncated": truncated,
                "error": error,
            }
        )
        if fetched_at is not UNSET:
            field_dict["fetched_at"] = fetched_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.archive_snapshot_day import ArchiveSnapshotDay  # noqa: PLC0415

        d = dict(src_dict)
        domain = d.pop("domain")

        state = ArchiveSnapshotIndexState(d.pop("state"))

        days = []
        _days = d.pop("days")
        for days_item_data in _days:
            days_item = ArchiveSnapshotDay.from_dict(days_item_data)

            days.append(days_item)

        total_captures = d.pop("total_captures")

        truncated = d.pop("truncated")

        error = d.pop("error")

        def _parse_fetched_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                fetched_at_type_0 = datetime.datetime.fromisoformat(data)

                return fetched_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        fetched_at = _parse_fetched_at(d.pop("fetched_at", UNSET))

        archive_snapshot_index = cls(
            domain=domain,
            state=state,
            days=days,
            total_captures=total_captures,
            truncated=truncated,
            error=error,
            fetched_at=fetched_at,
        )

        archive_snapshot_index.additional_properties = d
        return archive_snapshot_index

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
