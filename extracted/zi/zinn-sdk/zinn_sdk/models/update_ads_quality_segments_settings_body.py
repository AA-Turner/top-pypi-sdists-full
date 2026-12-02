from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.update_ads_quality_segments_settings_body_mode import UpdateAdsQualitySegmentsSettingsBodyMode
from ..types import UNSET, Unset

T = TypeVar("T", bound="UpdateAdsQualitySegmentsSettingsBody")


@_attrs_define
class UpdateAdsQualitySegmentsSettingsBody:
    """
    Attributes:
        mode (UpdateAdsQualitySegmentsSettingsBodyMode | Unset):
        min_signups (int | None | Unset):
        window_days (int | None | Unset):
        cut_ratio_pct (int | None | Unset):
        bid_down_pct (int | None | Unset):
    """

    mode: UpdateAdsQualitySegmentsSettingsBodyMode | Unset = UNSET
    min_signups: int | None | Unset = UNSET
    window_days: int | None | Unset = UNSET
    cut_ratio_pct: int | None | Unset = UNSET
    bid_down_pct: int | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        mode: str | Unset = UNSET
        if not isinstance(self.mode, Unset):
            mode = self.mode.value

        min_signups: int | None | Unset
        if isinstance(self.min_signups, Unset):
            min_signups = UNSET
        else:
            min_signups = self.min_signups

        window_days: int | None | Unset
        if isinstance(self.window_days, Unset):
            window_days = UNSET
        else:
            window_days = self.window_days

        cut_ratio_pct: int | None | Unset
        if isinstance(self.cut_ratio_pct, Unset):
            cut_ratio_pct = UNSET
        else:
            cut_ratio_pct = self.cut_ratio_pct

        bid_down_pct: int | None | Unset
        if isinstance(self.bid_down_pct, Unset):
            bid_down_pct = UNSET
        else:
            bid_down_pct = self.bid_down_pct

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if mode is not UNSET:
            field_dict["mode"] = mode
        if min_signups is not UNSET:
            field_dict["min_signups"] = min_signups
        if window_days is not UNSET:
            field_dict["window_days"] = window_days
        if cut_ratio_pct is not UNSET:
            field_dict["cut_ratio_pct"] = cut_ratio_pct
        if bid_down_pct is not UNSET:
            field_dict["bid_down_pct"] = bid_down_pct

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _mode = d.pop("mode", UNSET)
        mode: UpdateAdsQualitySegmentsSettingsBodyMode | Unset
        if isinstance(_mode, Unset):
            mode = UNSET
        else:
            mode = UpdateAdsQualitySegmentsSettingsBodyMode(_mode)

        def _parse_min_signups(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        min_signups = _parse_min_signups(d.pop("min_signups", UNSET))

        def _parse_window_days(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        window_days = _parse_window_days(d.pop("window_days", UNSET))

        def _parse_cut_ratio_pct(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        cut_ratio_pct = _parse_cut_ratio_pct(d.pop("cut_ratio_pct", UNSET))

        def _parse_bid_down_pct(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        bid_down_pct = _parse_bid_down_pct(d.pop("bid_down_pct", UNSET))

        update_ads_quality_segments_settings_body = cls(
            mode=mode,
            min_signups=min_signups,
            window_days=window_days,
            cut_ratio_pct=cut_ratio_pct,
            bid_down_pct=bid_down_pct,
        )

        update_ads_quality_segments_settings_body.additional_properties = d
        return update_ads_quality_segments_settings_body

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
