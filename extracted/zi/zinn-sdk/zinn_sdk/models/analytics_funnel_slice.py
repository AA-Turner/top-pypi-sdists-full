from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.analytics_funnel_step import AnalyticsFunnelStep


T = TypeVar("T", bound="AnalyticsFunnelSlice")


@_attrs_define
class AnalyticsFunnelSlice:
    """
    Attributes:
        key (str): The product line or locale this repeat of the funnel is for.
        steps (list[AnalyticsFunnelStep]):
    """

    key: str
    steps: list[AnalyticsFunnelStep]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        steps = []
        for steps_item_data in self.steps:
            steps_item = steps_item_data.to_dict()
            steps.append(steps_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "steps": steps,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.analytics_funnel_step import AnalyticsFunnelStep  # noqa: PLC0415

        d = dict(src_dict)
        key = d.pop("key")

        steps = []
        _steps = d.pop("steps")
        for steps_item_data in _steps:
            steps_item = AnalyticsFunnelStep.from_dict(steps_item_data)

            steps.append(steps_item)

        analytics_funnel_slice = cls(
            key=key,
            steps=steps,
        )

        analytics_funnel_slice.additional_properties = d
        return analytics_funnel_slice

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
