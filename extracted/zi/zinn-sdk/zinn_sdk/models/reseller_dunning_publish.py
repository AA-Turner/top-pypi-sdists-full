from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.dunning_step import DunningStep


T = TypeVar("T", bound="ResellerDunningPublish")


@_attrs_define
class ResellerDunningPublish:
    """
    Attributes:
        steps (list[DunningStep]):
        reason (str): Why it changed. Required: a ladder decides when a paying customer is suspended, and a version with
            no reason is one nobody can explain a year later.
    """

    steps: list[DunningStep]
    reason: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        steps = []
        for steps_item_data in self.steps:
            steps_item = steps_item_data.to_dict()
            steps.append(steps_item)

        reason = self.reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "steps": steps,
                "reason": reason,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.dunning_step import DunningStep  # noqa: PLC0415

        d = dict(src_dict)
        steps = []
        _steps = d.pop("steps")
        for steps_item_data in _steps:
            steps_item = DunningStep.from_dict(steps_item_data)

            steps.append(steps_item)

        reason = d.pop("reason")

        reseller_dunning_publish = cls(
            steps=steps,
            reason=reason,
        )

        reseller_dunning_publish.additional_properties = d
        return reseller_dunning_publish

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
