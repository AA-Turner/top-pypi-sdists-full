from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminLifecycleSequencePatchStepsItem")


@_attrs_define
class AdminLifecycleSequencePatchStepsItem:
    """
    Attributes:
        step (int):
        enabled (bool | Unset):
        delay_hours (int | Unset):
    """

    step: int
    enabled: bool | Unset = UNSET
    delay_hours: int | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        step = self.step

        enabled = self.enabled

        delay_hours = self.delay_hours

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "step": step,
            }
        )
        if enabled is not UNSET:
            field_dict["enabled"] = enabled
        if delay_hours is not UNSET:
            field_dict["delay_hours"] = delay_hours

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        step = d.pop("step")

        enabled = d.pop("enabled", UNSET)

        delay_hours = d.pop("delay_hours", UNSET)

        admin_lifecycle_sequence_patch_steps_item = cls(
            step=step,
            enabled=enabled,
            delay_hours=delay_hours,
        )

        return admin_lifecycle_sequence_patch_steps_item
