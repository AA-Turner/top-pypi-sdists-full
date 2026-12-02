from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.compute_server_restore_test_result import ComputeServerRestoreTestResult


T = TypeVar("T", bound="ComputeServerRestoreTest")


@_attrs_define
class ComputeServerRestoreTest:
    """
    Attributes:
        cadence_days (int): How often the test runs, in days.
        latest (ComputeServerRestoreTestResult | None):
    """

    cadence_days: int
    latest: ComputeServerRestoreTestResult | None

    def to_dict(self) -> dict[str, Any]:
        from ..models.compute_server_restore_test_result import ComputeServerRestoreTestResult  # noqa: PLC0415

        cadence_days = self.cadence_days

        latest: dict[str, Any] | None
        if isinstance(self.latest, ComputeServerRestoreTestResult):
            latest = self.latest.to_dict()
        else:
            latest = self.latest

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "cadence_days": cadence_days,
                "latest": latest,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.compute_server_restore_test_result import ComputeServerRestoreTestResult  # noqa: PLC0415

        d = dict(src_dict)
        cadence_days = d.pop("cadence_days")

        def _parse_latest(data: object) -> ComputeServerRestoreTestResult | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                latest_type_1 = ComputeServerRestoreTestResult.from_dict(data)

                return latest_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ComputeServerRestoreTestResult | None, data)

        latest = _parse_latest(d.pop("latest"))

        compute_server_restore_test = cls(
            cadence_days=cadence_days,
            latest=latest,
        )

        return compute_server_restore_test
