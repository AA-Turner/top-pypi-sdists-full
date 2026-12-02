from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="BulkJobProgress")


@_attrs_define
class BulkJobProgress:
    """How far along a job is, how fast it is going and how much longer it has.

    ⛔⛔ **Every estimate here is nullable, and a `null` must never be rendered as `0`.** `rate_per_minute: 0` says the
    run has stalled; `null` says no rate has been established yet. They are opposite operational facts, and a client
    that coalesces one into the other has replaced "I cannot tell you" with a confident wrong answer — the reassuring
    member of an ambiguous pair, which is the direction that gets acted on by doing nothing.

    ⭐ The clock runs from the moment the **first item settled**, not from `created_at`. A job waits in Temporal's queue
    for however long the workers are busy, and folding that wait into the rate makes every job look slow at first and
    then impossibly fast — an estimate that walks backwards.

        Attributes:
            total (int):  Example: 400.
            settled (int): Items that have reached a terminal status — anything but `pending`. Example: 100.
            remaining (int):  Example: 300.
            percent (int | None): `null` for a job with no items. "Nothing to do" is not "all done", however tidy 100% would
                look on a progress bar. Example: 25.
            started_at (datetime.datetime | None): When the first item settled. `null` before any work has landed.
            elapsed_seconds (int | None): Working time — from `started_at` to now, or to `settled_at` once finished. `null`
                before the job starts. Example: 240.
            rate_per_minute (float | None): This job's own observed throughput. `null` until **at least two** items have
                settled: the clock starts at the first settle, so a single sample gives an arbitrarily large rate ("4,000
                sites/min, done in 0s") that a screen would then sit on for twenty minutes.

                ⛔ Deliberately this job's rate and not a platform average — a pass over 400 sites is not the speed of a pass
                over 5, and an average would be a claim about other people's jobs. Example: 25.
            eta_seconds (int | None): Seconds of work left at the current rate. `null` when no rate is established, when
                nothing remains, or when the job has finished — an ETA on a completed job is a countdown to something that
                already happened. Example: 720.
    """

    total: int
    settled: int
    remaining: int
    percent: int | None
    started_at: datetime.datetime | None
    elapsed_seconds: int | None
    rate_per_minute: float | None
    eta_seconds: int | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        total = self.total

        settled = self.settled

        remaining = self.remaining

        percent: int | None
        percent = self.percent

        started_at: None | str
        if isinstance(self.started_at, datetime.datetime):
            started_at = self.started_at.isoformat()
        else:
            started_at = self.started_at

        elapsed_seconds: int | None
        elapsed_seconds = self.elapsed_seconds

        rate_per_minute: float | None
        rate_per_minute = self.rate_per_minute

        eta_seconds: int | None
        eta_seconds = self.eta_seconds

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "total": total,
                "settled": settled,
                "remaining": remaining,
                "percent": percent,
                "started_at": started_at,
                "elapsed_seconds": elapsed_seconds,
                "rate_per_minute": rate_per_minute,
                "eta_seconds": eta_seconds,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        total = d.pop("total")

        settled = d.pop("settled")

        remaining = d.pop("remaining")

        def _parse_percent(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        percent = _parse_percent(d.pop("percent"))

        def _parse_started_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                started_at_type_0 = datetime.datetime.fromisoformat(data)

                return started_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        started_at = _parse_started_at(d.pop("started_at"))

        def _parse_elapsed_seconds(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        elapsed_seconds = _parse_elapsed_seconds(d.pop("elapsed_seconds"))

        def _parse_rate_per_minute(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        rate_per_minute = _parse_rate_per_minute(d.pop("rate_per_minute"))

        def _parse_eta_seconds(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        eta_seconds = _parse_eta_seconds(d.pop("eta_seconds"))

        bulk_job_progress = cls(
            total=total,
            settled=settled,
            remaining=remaining,
            percent=percent,
            started_at=started_at,
            elapsed_seconds=elapsed_seconds,
            rate_per_minute=rate_per_minute,
            eta_seconds=eta_seconds,
        )

        bulk_job_progress.additional_properties = d
        return bulk_job_progress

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
