from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.admin_lifecycle_step_totals import AdminLifecycleStepTotals


T = TypeVar("T", bound="AdminLifecycleStep")


@_attrs_define
class AdminLifecycleStep:
    """
    Attributes:
        step (int):
        event_type (str):
        label (str):
        delay_hours (int): Hours after the org entered the sequence.
        enabled (bool):
        customised (bool): True when an admin edit overrides the default.
        totals (AdminLifecycleStepTotals): Per-step counts. Every key is always present; a zero means nobody did it.
    """

    step: int
    event_type: str
    label: str
    delay_hours: int
    enabled: bool
    customised: bool
    totals: AdminLifecycleStepTotals
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        step = self.step

        event_type = self.event_type

        label = self.label

        delay_hours = self.delay_hours

        enabled = self.enabled

        customised = self.customised

        totals = self.totals.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "step": step,
                "event_type": event_type,
                "label": label,
                "delay_hours": delay_hours,
                "enabled": enabled,
                "customised": customised,
                "totals": totals,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_lifecycle_step_totals import AdminLifecycleStepTotals  # noqa: PLC0415

        d = dict(src_dict)
        step = d.pop("step")

        event_type = d.pop("event_type")

        label = d.pop("label")

        delay_hours = d.pop("delay_hours")

        enabled = d.pop("enabled")

        customised = d.pop("customised")

        totals = AdminLifecycleStepTotals.from_dict(d.pop("totals"))

        admin_lifecycle_step = cls(
            step=step,
            event_type=event_type,
            label=label,
            delay_hours=delay_hours,
            enabled=enabled,
            customised=customised,
            totals=totals,
        )

        admin_lifecycle_step.additional_properties = d
        return admin_lifecycle_step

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
