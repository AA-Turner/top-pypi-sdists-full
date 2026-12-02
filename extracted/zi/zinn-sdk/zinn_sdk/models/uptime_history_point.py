from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="UptimeHistoryPoint")


@_attrs_define
class UptimeHistoryPoint:
    """One clock hour. ⛔ An hour with no checks has **no point**, so a gap in our own coverage renders as a gap rather than
    silently as 100%.

        Attributes:
            hour (datetime.datetime):
            checks (int):
            failures (int):
            uptime_percent (float | Unset):
            average_response_ms (int | None | Unset):
            worst_response_ms (int | None | Unset):
    """

    hour: datetime.datetime
    checks: int
    failures: int
    uptime_percent: float | Unset = UNSET
    average_response_ms: int | None | Unset = UNSET
    worst_response_ms: int | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        hour = self.hour.isoformat()

        checks = self.checks

        failures = self.failures

        uptime_percent = self.uptime_percent

        average_response_ms: int | None | Unset
        if isinstance(self.average_response_ms, Unset):
            average_response_ms = UNSET
        else:
            average_response_ms = self.average_response_ms

        worst_response_ms: int | None | Unset
        if isinstance(self.worst_response_ms, Unset):
            worst_response_ms = UNSET
        else:
            worst_response_ms = self.worst_response_ms

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "hour": hour,
                "checks": checks,
                "failures": failures,
            }
        )
        if uptime_percent is not UNSET:
            field_dict["uptime_percent"] = uptime_percent
        if average_response_ms is not UNSET:
            field_dict["average_response_ms"] = average_response_ms
        if worst_response_ms is not UNSET:
            field_dict["worst_response_ms"] = worst_response_ms

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        hour = datetime.datetime.fromisoformat(d.pop("hour"))

        checks = d.pop("checks")

        failures = d.pop("failures")

        uptime_percent = d.pop("uptime_percent", UNSET)

        def _parse_average_response_ms(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        average_response_ms = _parse_average_response_ms(d.pop("average_response_ms", UNSET))

        def _parse_worst_response_ms(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        worst_response_ms = _parse_worst_response_ms(d.pop("worst_response_ms", UNSET))

        uptime_history_point = cls(
            hour=hour,
            checks=checks,
            failures=failures,
            uptime_percent=uptime_percent,
            average_response_ms=average_response_ms,
            worst_response_ms=worst_response_ms,
        )

        uptime_history_point.additional_properties = d
        return uptime_history_point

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
