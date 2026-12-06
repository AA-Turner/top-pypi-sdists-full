from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.compute_server_lite_speed_tuning_bounds_max_connections import (
        ComputeServerLiteSpeedTuningBoundsMaxConnections,
    )
    from ..models.compute_server_lite_speed_tuning_bounds_workers import ComputeServerLiteSpeedTuningBoundsWorkers


T = TypeVar("T", bound="ComputeServerLiteSpeedTuningBounds")


@_attrs_define
class ComputeServerLiteSpeedTuningBounds:
    """
    Attributes:
        workers (ComputeServerLiteSpeedTuningBoundsWorkers):
        max_connections (ComputeServerLiteSpeedTuningBoundsMaxConnections):
    """

    workers: ComputeServerLiteSpeedTuningBoundsWorkers
    max_connections: ComputeServerLiteSpeedTuningBoundsMaxConnections
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        workers = self.workers.to_dict()

        max_connections = self.max_connections.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "workers": workers,
                "max_connections": max_connections,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.compute_server_lite_speed_tuning_bounds_max_connections import (
            ComputeServerLiteSpeedTuningBoundsMaxConnections,  # noqa: PLC0415
        )
        from ..models.compute_server_lite_speed_tuning_bounds_workers import ComputeServerLiteSpeedTuningBoundsWorkers  # noqa: PLC0415

        d = dict(src_dict)
        workers = ComputeServerLiteSpeedTuningBoundsWorkers.from_dict(d.pop("workers"))

        max_connections = ComputeServerLiteSpeedTuningBoundsMaxConnections.from_dict(d.pop("max_connections"))

        compute_server_lite_speed_tuning_bounds = cls(
            workers=workers,
            max_connections=max_connections,
        )

        compute_server_lite_speed_tuning_bounds.additional_properties = d
        return compute_server_lite_speed_tuning_bounds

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
