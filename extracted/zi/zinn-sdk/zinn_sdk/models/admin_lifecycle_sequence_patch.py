from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.admin_lifecycle_sequence_patch_steps_item import AdminLifecycleSequencePatchStepsItem


T = TypeVar("T", bound="AdminLifecycleSequencePatch")


@_attrs_define
class AdminLifecycleSequencePatch:
    """
    Attributes:
        enabled (bool | Unset):
        min_gap_hours (int | Unset):
        steps (list[AdminLifecycleSequencePatchStepsItem] | Unset):
    """

    enabled: bool | Unset = UNSET
    min_gap_hours: int | Unset = UNSET
    steps: list[AdminLifecycleSequencePatchStepsItem] | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        min_gap_hours = self.min_gap_hours

        steps: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.steps, Unset):
            steps = []
            for steps_item_data in self.steps:
                steps_item = steps_item_data.to_dict()
                steps.append(steps_item)

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if enabled is not UNSET:
            field_dict["enabled"] = enabled
        if min_gap_hours is not UNSET:
            field_dict["min_gap_hours"] = min_gap_hours
        if steps is not UNSET:
            field_dict["steps"] = steps

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_lifecycle_sequence_patch_steps_item import AdminLifecycleSequencePatchStepsItem  # noqa: PLC0415

        d = dict(src_dict)
        enabled = d.pop("enabled", UNSET)

        min_gap_hours = d.pop("min_gap_hours", UNSET)

        _steps = d.pop("steps", UNSET)
        steps: list[AdminLifecycleSequencePatchStepsItem] | Unset = UNSET
        if _steps is not UNSET:
            steps = []
            for steps_item_data in _steps:
                steps_item = AdminLifecycleSequencePatchStepsItem.from_dict(steps_item_data)

                steps.append(steps_item)

        admin_lifecycle_sequence_patch = cls(
            enabled=enabled,
            min_gap_hours=min_gap_hours,
            steps=steps,
        )

        return admin_lifecycle_sequence_patch
