from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.update_ads_geo_holdout_settings_body_mode import UpdateAdsGeoHoldoutSettingsBodyMode
from ..types import UNSET, Unset

T = TypeVar("T", bound="UpdateAdsGeoHoldoutSettingsBody")


@_attrs_define
class UpdateAdsGeoHoldoutSettingsBody:
    """
    Attributes:
        mode (UpdateAdsGeoHoldoutSettingsBodyMode | Unset):
        raise_pct (int | Unset):
        days (int | Unset):
        min_sales (int | Unset):
        reset (bool | Unset):
    """

    mode: UpdateAdsGeoHoldoutSettingsBodyMode | Unset = UNSET
    raise_pct: int | Unset = UNSET
    days: int | Unset = UNSET
    min_sales: int | Unset = UNSET
    reset: bool | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        mode: str | Unset = UNSET
        if not isinstance(self.mode, Unset):
            mode = self.mode.value

        raise_pct = self.raise_pct

        days = self.days

        min_sales = self.min_sales

        reset = self.reset

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if mode is not UNSET:
            field_dict["mode"] = mode
        if raise_pct is not UNSET:
            field_dict["raise_pct"] = raise_pct
        if days is not UNSET:
            field_dict["days"] = days
        if min_sales is not UNSET:
            field_dict["min_sales"] = min_sales
        if reset is not UNSET:
            field_dict["reset"] = reset

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _mode = d.pop("mode", UNSET)
        mode: UpdateAdsGeoHoldoutSettingsBodyMode | Unset
        if isinstance(_mode, Unset):
            mode = UNSET
        else:
            mode = UpdateAdsGeoHoldoutSettingsBodyMode(_mode)

        raise_pct = d.pop("raise_pct", UNSET)

        days = d.pop("days", UNSET)

        min_sales = d.pop("min_sales", UNSET)

        reset = d.pop("reset", UNSET)

        update_ads_geo_holdout_settings_body = cls(
            mode=mode,
            raise_pct=raise_pct,
            days=days,
            min_sales=min_sales,
            reset=reset,
        )

        return update_ads_geo_holdout_settings_body
