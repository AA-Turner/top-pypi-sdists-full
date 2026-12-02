from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="UptimeSummary")


@_attrs_define
class UptimeSummary:
    """
    Attributes:
        window_days (int):
        checks (int): Checks made in the window — the denominator.
        failures (int):
        uptime_percent (float | None | Unset): ⛔ **null when `checks` is 0**, never 100. A monitor that has not been
            checked has proved nothing, and the ambiguous value must not be the reassuring one.
        average_response_ms (int | None | Unset): Mean over SUCCESSFUL checks only — a timed-out connection is not a
            slow page.
        worst_response_ms (int | None | Unset):
    """

    window_days: int
    checks: int
    failures: int
    uptime_percent: float | None | Unset = UNSET
    average_response_ms: int | None | Unset = UNSET
    worst_response_ms: int | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        window_days = self.window_days

        checks = self.checks

        failures = self.failures

        uptime_percent: float | None | Unset
        if isinstance(self.uptime_percent, Unset):
            uptime_percent = UNSET
        else:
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
                "window_days": window_days,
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
        window_days = d.pop("window_days")

        checks = d.pop("checks")

        failures = d.pop("failures")

        def _parse_uptime_percent(data: object) -> float | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(float | None | Unset, data)

        uptime_percent = _parse_uptime_percent(d.pop("uptime_percent", UNSET))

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

        uptime_summary = cls(
            window_days=window_days,
            checks=checks,
            failures=failures,
            uptime_percent=uptime_percent,
            average_response_ms=average_response_ms,
            worst_response_ms=worst_response_ms,
        )

        uptime_summary.additional_properties = d
        return uptime_summary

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
