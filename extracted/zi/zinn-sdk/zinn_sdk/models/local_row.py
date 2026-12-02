from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.local_row_frequency import LocalRowFrequency

if TYPE_CHECKING:
    from ..models.local_place import LocalPlace
    from ..models.local_reading import LocalReading
    from ..models.local_row_rivals_item import LocalRowRivalsItem


T = TypeVar("T", bound="LocalRow")


@_attrs_define
class LocalRow:
    """
    Attributes:
        key (str):
        phrase (str):
        frequency (LocalRowFrequency):
        place (LocalPlace):
        next_check_at (datetime.datetime | None):
        pending (bool):
        failed (bool): The row's last check did not go through; it is retried at `next_check_at`. Cleared by the next
            successful check.
        latest (LocalReading | None):
        map_change (int | None): Places moved UP the map since the previous reading.
        organic_change (int | None):
        rivals (list[LocalRowRivalsItem]):
        trend (list[LocalReading]):
    """

    key: str
    phrase: str
    frequency: LocalRowFrequency
    place: LocalPlace
    next_check_at: datetime.datetime | None
    pending: bool
    failed: bool
    latest: LocalReading | None
    map_change: int | None
    organic_change: int | None
    rivals: list[LocalRowRivalsItem]
    trend: list[LocalReading]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.local_reading import LocalReading  # noqa: PLC0415

        key = self.key

        phrase = self.phrase

        frequency = self.frequency.value

        place = self.place.to_dict()

        next_check_at: None | str
        if isinstance(self.next_check_at, datetime.datetime):
            next_check_at = self.next_check_at.isoformat()
        else:
            next_check_at = self.next_check_at

        pending = self.pending

        failed = self.failed

        latest: dict[str, Any] | None
        if isinstance(self.latest, LocalReading):
            latest = self.latest.to_dict()
        else:
            latest = self.latest

        map_change: int | None
        map_change = self.map_change

        organic_change: int | None
        organic_change = self.organic_change

        rivals = []
        for rivals_item_data in self.rivals:
            rivals_item = rivals_item_data.to_dict()
            rivals.append(rivals_item)

        trend = []
        for trend_item_data in self.trend:
            trend_item = trend_item_data.to_dict()
            trend.append(trend_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "phrase": phrase,
                "frequency": frequency,
                "place": place,
                "next_check_at": next_check_at,
                "pending": pending,
                "failed": failed,
                "latest": latest,
                "map_change": map_change,
                "organic_change": organic_change,
                "rivals": rivals,
                "trend": trend,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.local_place import LocalPlace  # noqa: PLC0415
        from ..models.local_reading import LocalReading  # noqa: PLC0415
        from ..models.local_row_rivals_item import LocalRowRivalsItem  # noqa: PLC0415

        d = dict(src_dict)
        key = d.pop("key")

        phrase = d.pop("phrase")

        frequency = LocalRowFrequency(d.pop("frequency"))

        place = LocalPlace.from_dict(d.pop("place"))

        def _parse_next_check_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                next_check_at_type_0 = datetime.datetime.fromisoformat(data)

                return next_check_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        next_check_at = _parse_next_check_at(d.pop("next_check_at"))

        pending = d.pop("pending")

        failed = d.pop("failed")

        def _parse_latest(data: object) -> LocalReading | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                latest_type_0 = LocalReading.from_dict(data)

                return latest_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(LocalReading | None, data)

        latest = _parse_latest(d.pop("latest"))

        def _parse_map_change(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        map_change = _parse_map_change(d.pop("map_change"))

        def _parse_organic_change(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        organic_change = _parse_organic_change(d.pop("organic_change"))

        rivals = []
        _rivals = d.pop("rivals")
        for rivals_item_data in _rivals:
            rivals_item = LocalRowRivalsItem.from_dict(rivals_item_data)

            rivals.append(rivals_item)

        trend = []
        _trend = d.pop("trend")
        for trend_item_data in _trend:
            trend_item = LocalReading.from_dict(trend_item_data)

            trend.append(trend_item)

        local_row = cls(
            key=key,
            phrase=phrase,
            frequency=frequency,
            place=place,
            next_check_at=next_check_at,
            pending=pending,
            failed=failed,
            latest=latest,
            map_change=map_change,
            organic_change=organic_change,
            rivals=rivals,
            trend=trend,
        )

        local_row.additional_properties = d
        return local_row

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
