from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsVideoReadingType0FiguresCampaignsItemFrequencyCapsItem")


@_attrs_define
class AdsVideoReadingType0FiguresCampaignsItemFrequencyCapsItem:
    """
    Attributes:
        level (str | Unset):
        event (str | Unset):
        unit (str | Unset):
        cap (int | Unset):
    """

    level: str | Unset = UNSET
    event: str | Unset = UNSET
    unit: str | Unset = UNSET
    cap: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        level = self.level

        event = self.event

        unit = self.unit

        cap = self.cap

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if level is not UNSET:
            field_dict["level"] = level
        if event is not UNSET:
            field_dict["event"] = event
        if unit is not UNSET:
            field_dict["unit"] = unit
        if cap is not UNSET:
            field_dict["cap"] = cap

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        level = d.pop("level", UNSET)

        event = d.pop("event", UNSET)

        unit = d.pop("unit", UNSET)

        cap = d.pop("cap", UNSET)

        ads_video_reading_type_0_figures_campaigns_item_frequency_caps_item = cls(
            level=level,
            event=event,
            unit=unit,
            cap=cap,
        )

        ads_video_reading_type_0_figures_campaigns_item_frequency_caps_item.additional_properties = d
        return ads_video_reading_type_0_figures_campaigns_item_frequency_caps_item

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
