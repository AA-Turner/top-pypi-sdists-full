from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.ads_measurement_health_goals_open_item import AdsMeasurementHealthGoalsOpenItem
    from ..models.ads_measurement_health_goals_switched_off_item import AdsMeasurementHealthGoalsSwitchedOffItem


T = TypeVar("T", bound="AdsMeasurementHealthGoals")


@_attrs_define
class AdsMeasurementHealthGoals:
    """
    Attributes:
        missing (int):
        suggested (int):
        open_ (list[AdsMeasurementHealthGoalsOpenItem]):
        switched_off (list[AdsMeasurementHealthGoalsSwitchedOffItem]):
    """

    missing: int
    suggested: int
    open_: list[AdsMeasurementHealthGoalsOpenItem]
    switched_off: list[AdsMeasurementHealthGoalsSwitchedOffItem]

    def to_dict(self) -> dict[str, Any]:
        missing = self.missing

        suggested = self.suggested

        open_ = []
        for open_item_data in self.open_:
            open_item = open_item_data.to_dict()
            open_.append(open_item)

        switched_off = []
        for switched_off_item_data in self.switched_off:
            switched_off_item = switched_off_item_data.to_dict()
            switched_off.append(switched_off_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "missing": missing,
                "suggested": suggested,
                "open": open_,
                "switched_off": switched_off,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_measurement_health_goals_open_item import AdsMeasurementHealthGoalsOpenItem  # noqa: PLC0415
        from ..models.ads_measurement_health_goals_switched_off_item import AdsMeasurementHealthGoalsSwitchedOffItem  # noqa: PLC0415

        d = dict(src_dict)
        missing = d.pop("missing")

        suggested = d.pop("suggested")

        open_ = []
        _open_ = d.pop("open")
        for open_item_data in _open_:
            open_item = AdsMeasurementHealthGoalsOpenItem.from_dict(open_item_data)

            open_.append(open_item)

        switched_off = []
        _switched_off = d.pop("switched_off")
        for switched_off_item_data in _switched_off:
            switched_off_item = AdsMeasurementHealthGoalsSwitchedOffItem.from_dict(switched_off_item_data)

            switched_off.append(switched_off_item)

        ads_measurement_health_goals = cls(
            missing=missing,
            suggested=suggested,
            open_=open_,
            switched_off=switched_off,
        )

        return ads_measurement_health_goals
