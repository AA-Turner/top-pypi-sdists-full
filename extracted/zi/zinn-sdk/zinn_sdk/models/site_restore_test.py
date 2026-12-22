from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.site_restore_test_result import SiteRestoreTestResult


T = TypeVar("T", bound="SiteRestoreTest")


@_attrs_define
class SiteRestoreTest:
    """
    Attributes:
        cadence_days (int): How often the test runs, in days.
        latest (None | SiteRestoreTestResult):
        history (list[SiteRestoreTestResult]): The recent tests, newest first (at most ten).
    """

    cadence_days: int
    latest: None | SiteRestoreTestResult
    history: list[SiteRestoreTestResult]

    def to_dict(self) -> dict[str, Any]:
        from ..models.site_restore_test_result import SiteRestoreTestResult  # noqa: PLC0415

        cadence_days = self.cadence_days

        latest: dict[str, Any] | None
        if isinstance(self.latest, SiteRestoreTestResult):
            latest = self.latest.to_dict()
        else:
            latest = self.latest

        history = []
        for history_item_data in self.history:
            history_item = history_item_data.to_dict()
            history.append(history_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "cadence_days": cadence_days,
                "latest": latest,
                "history": history,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_restore_test_result import SiteRestoreTestResult  # noqa: PLC0415

        d = dict(src_dict)
        cadence_days = d.pop("cadence_days")

        def _parse_latest(data: object) -> None | SiteRestoreTestResult:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                latest_type_1 = SiteRestoreTestResult.from_dict(data)

                return latest_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteRestoreTestResult, data)

        latest = _parse_latest(d.pop("latest"))

        history = []
        _history = d.pop("history")
        for history_item_data in _history:
            history_item = SiteRestoreTestResult.from_dict(history_item_data)

            history.append(history_item)

        site_restore_test = cls(
            cadence_days=cadence_days,
            latest=latest,
            history=history,
        )

        return site_restore_test
