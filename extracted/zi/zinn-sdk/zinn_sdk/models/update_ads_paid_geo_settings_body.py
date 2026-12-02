from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.update_ads_paid_geo_settings_body_mode import UpdateAdsPaidGeoSettingsBodyMode
from ..types import UNSET, Unset

T = TypeVar("T", bound="UpdateAdsPaidGeoSettingsBody")


@_attrs_define
class UpdateAdsPaidGeoSettingsBody:
    """
    Attributes:
        mode (UpdateAdsPaidGeoSettingsBodyMode | Unset):
        window_days (int | None | Unset):
        min_sales (int | None | Unset):
        country_share_pct (int | None | Unset):
        device_gap_pct (int | None | Unset):
        device_step_pct (int | None | Unset):
    """

    mode: UpdateAdsPaidGeoSettingsBodyMode | Unset = UNSET
    window_days: int | None | Unset = UNSET
    min_sales: int | None | Unset = UNSET
    country_share_pct: int | None | Unset = UNSET
    device_gap_pct: int | None | Unset = UNSET
    device_step_pct: int | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        mode: str | Unset = UNSET
        if not isinstance(self.mode, Unset):
            mode = self.mode.value

        window_days: int | None | Unset
        if isinstance(self.window_days, Unset):
            window_days = UNSET
        else:
            window_days = self.window_days

        min_sales: int | None | Unset
        if isinstance(self.min_sales, Unset):
            min_sales = UNSET
        else:
            min_sales = self.min_sales

        country_share_pct: int | None | Unset
        if isinstance(self.country_share_pct, Unset):
            country_share_pct = UNSET
        else:
            country_share_pct = self.country_share_pct

        device_gap_pct: int | None | Unset
        if isinstance(self.device_gap_pct, Unset):
            device_gap_pct = UNSET
        else:
            device_gap_pct = self.device_gap_pct

        device_step_pct: int | None | Unset
        if isinstance(self.device_step_pct, Unset):
            device_step_pct = UNSET
        else:
            device_step_pct = self.device_step_pct

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if mode is not UNSET:
            field_dict["mode"] = mode
        if window_days is not UNSET:
            field_dict["window_days"] = window_days
        if min_sales is not UNSET:
            field_dict["min_sales"] = min_sales
        if country_share_pct is not UNSET:
            field_dict["country_share_pct"] = country_share_pct
        if device_gap_pct is not UNSET:
            field_dict["device_gap_pct"] = device_gap_pct
        if device_step_pct is not UNSET:
            field_dict["device_step_pct"] = device_step_pct

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _mode = d.pop("mode", UNSET)
        mode: UpdateAdsPaidGeoSettingsBodyMode | Unset
        if isinstance(_mode, Unset):
            mode = UNSET
        else:
            mode = UpdateAdsPaidGeoSettingsBodyMode(_mode)

        def _parse_window_days(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        window_days = _parse_window_days(d.pop("window_days", UNSET))

        def _parse_min_sales(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        min_sales = _parse_min_sales(d.pop("min_sales", UNSET))

        def _parse_country_share_pct(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        country_share_pct = _parse_country_share_pct(d.pop("country_share_pct", UNSET))

        def _parse_device_gap_pct(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        device_gap_pct = _parse_device_gap_pct(d.pop("device_gap_pct", UNSET))

        def _parse_device_step_pct(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        device_step_pct = _parse_device_step_pct(d.pop("device_step_pct", UNSET))

        update_ads_paid_geo_settings_body = cls(
            mode=mode,
            window_days=window_days,
            min_sales=min_sales,
            country_share_pct=country_share_pct,
            device_gap_pct=device_gap_pct,
            device_step_pct=device_step_pct,
        )

        update_ads_paid_geo_settings_body.additional_properties = d
        return update_ads_paid_geo_settings_body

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
