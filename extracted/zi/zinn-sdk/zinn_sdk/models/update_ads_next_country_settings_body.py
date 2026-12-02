from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.update_ads_next_country_settings_body_mode import UpdateAdsNextCountrySettingsBodyMode
from ..types import UNSET, Unset

T = TypeVar("T", bound="UpdateAdsNextCountrySettingsBody")


@_attrs_define
class UpdateAdsNextCountrySettingsBody:
    """
    Attributes:
        mode (UpdateAdsNextCountrySettingsBodyMode | Unset):
        buying_only (bool | Unset):
        window_days (int | None | Unset):
        min_sales (int | None | Unset):
        min_signups (int | None | Unset):
    """

    mode: UpdateAdsNextCountrySettingsBodyMode | Unset = UNSET
    buying_only: bool | Unset = UNSET
    window_days: int | None | Unset = UNSET
    min_sales: int | None | Unset = UNSET
    min_signups: int | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        mode: str | Unset = UNSET
        if not isinstance(self.mode, Unset):
            mode = self.mode.value

        buying_only = self.buying_only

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

        min_signups: int | None | Unset
        if isinstance(self.min_signups, Unset):
            min_signups = UNSET
        else:
            min_signups = self.min_signups

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if mode is not UNSET:
            field_dict["mode"] = mode
        if buying_only is not UNSET:
            field_dict["buying_only"] = buying_only
        if window_days is not UNSET:
            field_dict["window_days"] = window_days
        if min_sales is not UNSET:
            field_dict["min_sales"] = min_sales
        if min_signups is not UNSET:
            field_dict["min_signups"] = min_signups

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _mode = d.pop("mode", UNSET)
        mode: UpdateAdsNextCountrySettingsBodyMode | Unset
        if isinstance(_mode, Unset):
            mode = UNSET
        else:
            mode = UpdateAdsNextCountrySettingsBodyMode(_mode)

        buying_only = d.pop("buying_only", UNSET)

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

        def _parse_min_signups(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        min_signups = _parse_min_signups(d.pop("min_signups", UNSET))

        update_ads_next_country_settings_body = cls(
            mode=mode,
            buying_only=buying_only,
            window_days=window_days,
            min_sales=min_sales,
            min_signups=min_signups,
        )

        update_ads_next_country_settings_body.additional_properties = d
        return update_ads_next_country_settings_body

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
