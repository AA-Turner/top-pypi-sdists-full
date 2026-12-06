from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="SupportFirstAnswer")


@_attrs_define
class SupportFirstAnswer:
    """
    Attributes:
        window_days (int): The measured window in days (30).
        sample (int): Customer-opened tickets in the window that have a first answer.
        median_seconds (int | None): Median seconds to the first answer; null below 10 answered tickets.
        about_minutes (int | None): The whole minutes the published line says (1 = "about a minute"); null when not
            published.
    """

    window_days: int
    sample: int
    median_seconds: int | None
    about_minutes: int | None

    def to_dict(self) -> dict[str, Any]:
        window_days = self.window_days

        sample = self.sample

        median_seconds: int | None
        median_seconds = self.median_seconds

        about_minutes: int | None
        about_minutes = self.about_minutes

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "window_days": window_days,
                "sample": sample,
                "median_seconds": median_seconds,
                "about_minutes": about_minutes,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        window_days = d.pop("window_days")

        sample = d.pop("sample")

        def _parse_median_seconds(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        median_seconds = _parse_median_seconds(d.pop("median_seconds"))

        def _parse_about_minutes(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        about_minutes = _parse_about_minutes(d.pop("about_minutes"))

        support_first_answer = cls(
            window_days=window_days,
            sample=sample,
            median_seconds=median_seconds,
            about_minutes=about_minutes,
        )

        return support_first_answer
