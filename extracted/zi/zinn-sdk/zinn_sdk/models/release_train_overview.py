from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.release_reading import ReleaseReading
    from ..models.release_train_control import ReleaseTrainControl
    from ..models.release_train_run import ReleaseTrainRun


T = TypeVar("T", bound="ReleaseTrainOverview")


@_attrs_define
class ReleaseTrainOverview:
    """
    Attributes:
        control (ReleaseTrainControl): The release train's settings (one row). See `getFleetReleaseTrains`.
        blocked_by (str):
        readings (list[ReleaseReading]):
        runs (list[ReleaseTrainRun]):
    """

    control: ReleaseTrainControl
    blocked_by: str
    readings: list[ReleaseReading]
    runs: list[ReleaseTrainRun]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        control = self.control.to_dict()

        blocked_by = self.blocked_by

        readings = []
        for readings_item_data in self.readings:
            readings_item = readings_item_data.to_dict()
            readings.append(readings_item)

        runs = []
        for runs_item_data in self.runs:
            runs_item = runs_item_data.to_dict()
            runs.append(runs_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "control": control,
                "blocked_by": blocked_by,
                "readings": readings,
                "runs": runs,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.release_reading import ReleaseReading  # noqa: PLC0415
        from ..models.release_train_control import ReleaseTrainControl  # noqa: PLC0415
        from ..models.release_train_run import ReleaseTrainRun  # noqa: PLC0415

        d = dict(src_dict)
        control = ReleaseTrainControl.from_dict(d.pop("control"))

        blocked_by = d.pop("blocked_by")

        readings = []
        _readings = d.pop("readings")
        for readings_item_data in _readings:
            readings_item = ReleaseReading.from_dict(readings_item_data)

            readings.append(readings_item)

        runs = []
        _runs = d.pop("runs")
        for runs_item_data in _runs:
            runs_item = ReleaseTrainRun.from_dict(runs_item_data)

            runs.append(runs_item)

        release_train_overview = cls(
            control=control,
            blocked_by=blocked_by,
            readings=readings,
            runs=runs,
        )

        release_train_overview.additional_properties = d
        return release_train_overview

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
