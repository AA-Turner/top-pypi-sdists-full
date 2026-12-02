from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.migration_estimate_basis import MigrationEstimateBasis

T = TypeVar("T", bound="MigrationEstimate")


@_attrs_define
class MigrationEstimate:
    """A running move's estimate, MEASURED from finished moves (never typed). Totals in seconds from `started_at`. `basis`
    is `size` (the move's inventoried bytes over the estate's median and slow rates) or `estate` (size not known yet:
    the estate's p50 and p90). Past `slow_seconds` (the move's own p90, never under 15 minutes) `long_running` is true,
    the customer is e-mailed once, and staff are alerted once past three times that (never under 24 hours).

        Attributes:
            basis (MigrationEstimateBasis):
            expected_seconds (int):
            slow_seconds (int):
            elapsed_seconds (int):
            long_running (bool):
            samples (int): Finished moves the estimate was measured from (0 = built-in fallback).
    """

    basis: MigrationEstimateBasis
    expected_seconds: int
    slow_seconds: int
    elapsed_seconds: int
    long_running: bool
    samples: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        basis = self.basis.value

        expected_seconds = self.expected_seconds

        slow_seconds = self.slow_seconds

        elapsed_seconds = self.elapsed_seconds

        long_running = self.long_running

        samples = self.samples

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "basis": basis,
                "expected_seconds": expected_seconds,
                "slow_seconds": slow_seconds,
                "elapsed_seconds": elapsed_seconds,
                "long_running": long_running,
                "samples": samples,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        basis = MigrationEstimateBasis(d.pop("basis"))

        expected_seconds = d.pop("expected_seconds")

        slow_seconds = d.pop("slow_seconds")

        elapsed_seconds = d.pop("elapsed_seconds")

        long_running = d.pop("long_running")

        samples = d.pop("samples")

        migration_estimate = cls(
            basis=basis,
            expected_seconds=expected_seconds,
            slow_seconds=slow_seconds,
            elapsed_seconds=elapsed_seconds,
            long_running=long_running,
            samples=samples,
        )

        migration_estimate.additional_properties = d
        return migration_estimate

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
