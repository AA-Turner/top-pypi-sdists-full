from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.set_ads_seasonal_planner_body_mode import SetAdsSeasonalPlannerBodyMode
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.set_ads_seasonal_planner_body_settings import SetAdsSeasonalPlannerBodySettings


T = TypeVar("T", bound="SetAdsSeasonalPlannerBody")


@_attrs_define
class SetAdsSeasonalPlannerBody:
    """
    Attributes:
        reset (bool | Unset):
        mode (SetAdsSeasonalPlannerBodyMode | Unset):
        settings (SetAdsSeasonalPlannerBodySettings | Unset):
    """

    reset: bool | Unset = UNSET
    mode: SetAdsSeasonalPlannerBodyMode | Unset = UNSET
    settings: SetAdsSeasonalPlannerBodySettings | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        reset = self.reset

        mode: str | Unset = UNSET
        if not isinstance(self.mode, Unset):
            mode = self.mode.value

        settings: dict[str, Any] | Unset = UNSET
        if not isinstance(self.settings, Unset):
            settings = self.settings.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if reset is not UNSET:
            field_dict["reset"] = reset
        if mode is not UNSET:
            field_dict["mode"] = mode
        if settings is not UNSET:
            field_dict["settings"] = settings

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.set_ads_seasonal_planner_body_settings import SetAdsSeasonalPlannerBodySettings  # noqa: PLC0415

        d = dict(src_dict)
        reset = d.pop("reset", UNSET)

        _mode = d.pop("mode", UNSET)
        mode: SetAdsSeasonalPlannerBodyMode | Unset
        if isinstance(_mode, Unset):
            mode = UNSET
        else:
            mode = SetAdsSeasonalPlannerBodyMode(_mode)

        _settings = d.pop("settings", UNSET)
        settings: SetAdsSeasonalPlannerBodySettings | Unset
        if isinstance(_settings, Unset):
            settings = UNSET
        else:
            settings = SetAdsSeasonalPlannerBodySettings.from_dict(_settings)

        set_ads_seasonal_planner_body = cls(
            reset=reset,
            mode=mode,
            settings=settings,
        )

        set_ads_seasonal_planner_body.additional_properties = d
        return set_ads_seasonal_planner_body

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
