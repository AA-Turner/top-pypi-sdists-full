from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.experiment_results_reason import ExperimentResultsReason

if TYPE_CHECKING:
    from ..models.experiment_arm import ExperimentArm


T = TypeVar("T", bound="ExperimentResults")


@_attrs_define
class ExperimentResults:
    """
    Attributes:
        available (bool):
        reason (ExperimentResultsReason):
        flag_key (str):
        exposure_event (str): The denominator's event, carried WITH the numbers. A rate whose numerator is not stated is
            a number somebody re-derives differently in a month.
        conversion_event (str):
        days (int):
        arms (list[ExperimentArm]):
    """

    available: bool
    reason: ExperimentResultsReason
    flag_key: str
    exposure_event: str
    conversion_event: str
    days: int
    arms: list[ExperimentArm]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        available = self.available

        reason = self.reason.value

        flag_key = self.flag_key

        exposure_event = self.exposure_event

        conversion_event = self.conversion_event

        days = self.days

        arms = []
        for arms_item_data in self.arms:
            arms_item = arms_item_data.to_dict()
            arms.append(arms_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "available": available,
                "reason": reason,
                "flag_key": flag_key,
                "exposure_event": exposure_event,
                "conversion_event": conversion_event,
                "days": days,
                "arms": arms,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.experiment_arm import ExperimentArm  # noqa: PLC0415

        d = dict(src_dict)
        available = d.pop("available")

        reason = ExperimentResultsReason(d.pop("reason"))

        flag_key = d.pop("flag_key")

        exposure_event = d.pop("exposure_event")

        conversion_event = d.pop("conversion_event")

        days = d.pop("days")

        arms = []
        _arms = d.pop("arms")
        for arms_item_data in _arms:
            arms_item = ExperimentArm.from_dict(arms_item_data)

            arms.append(arms_item)

        experiment_results = cls(
            available=available,
            reason=reason,
            flag_key=flag_key,
            exposure_event=exposure_event,
            conversion_event=conversion_event,
            days=days,
            arms=arms,
        )

        experiment_results.additional_properties = d
        return experiment_results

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
