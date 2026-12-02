from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.analytics_funnel_slice import AnalyticsFunnelSlice
    from ..models.analytics_funnel_step import AnalyticsFunnelStep


T = TypeVar("T", bound="AnalyticsFunnel")


@_attrs_define
class AnalyticsFunnel:
    """
    Attributes:
        available (bool):
        reason (str):
        since (datetime.date):
        until (datetime.date):
        steps (list[AnalyticsFunnelStep]):
        by_slice (list[AnalyticsFunnelSlice] | Unset):
    """

    available: bool
    reason: str
    since: datetime.date
    until: datetime.date
    steps: list[AnalyticsFunnelStep]
    by_slice: list[AnalyticsFunnelSlice] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        available = self.available

        reason = self.reason

        since = self.since.isoformat()

        until = self.until.isoformat()

        steps = []
        for steps_item_data in self.steps:
            steps_item = steps_item_data.to_dict()
            steps.append(steps_item)

        by_slice: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.by_slice, Unset):
            by_slice = []
            for by_slice_item_data in self.by_slice:
                by_slice_item = by_slice_item_data.to_dict()
                by_slice.append(by_slice_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "available": available,
                "reason": reason,
                "since": since,
                "until": until,
                "steps": steps,
            }
        )
        if by_slice is not UNSET:
            field_dict["by_slice"] = by_slice

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.analytics_funnel_slice import AnalyticsFunnelSlice  # noqa: PLC0415
        from ..models.analytics_funnel_step import AnalyticsFunnelStep  # noqa: PLC0415

        d = dict(src_dict)
        available = d.pop("available")

        reason = d.pop("reason")

        since = datetime.date.fromisoformat(d.pop("since"))

        until = datetime.date.fromisoformat(d.pop("until"))

        steps = []
        _steps = d.pop("steps")
        for steps_item_data in _steps:
            steps_item = AnalyticsFunnelStep.from_dict(steps_item_data)

            steps.append(steps_item)

        _by_slice = d.pop("by_slice", UNSET)
        by_slice: list[AnalyticsFunnelSlice] | Unset = UNSET
        if _by_slice is not UNSET:
            by_slice = []
            for by_slice_item_data in _by_slice:
                by_slice_item = AnalyticsFunnelSlice.from_dict(by_slice_item_data)

                by_slice.append(by_slice_item)

        analytics_funnel = cls(
            available=available,
            reason=reason,
            since=since,
            until=until,
            steps=steps,
            by_slice=by_slice,
        )

        analytics_funnel.additional_properties = d
        return analytics_funnel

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
