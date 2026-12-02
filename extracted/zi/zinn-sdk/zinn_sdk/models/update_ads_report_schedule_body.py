from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.update_ads_report_schedule_body_window_days import UpdateAdsReportScheduleBodyWindowDays
from ..types import UNSET, Unset

T = TypeVar("T", bound="UpdateAdsReportScheduleBody")


@_attrs_define
class UpdateAdsReportScheduleBody:
    """
    Attributes:
        recipients (list[str] | Unset):
        locale (str | Unset):
        window_days (UpdateAdsReportScheduleBodyWindowDays | Unset):
        enabled (bool | Unset):
    """

    recipients: list[str] | Unset = UNSET
    locale: str | Unset = UNSET
    window_days: UpdateAdsReportScheduleBodyWindowDays | Unset = UNSET
    enabled: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        recipients: list[str] | Unset = UNSET
        if not isinstance(self.recipients, Unset):
            recipients = self.recipients

        locale = self.locale

        window_days: int | Unset = UNSET
        if not isinstance(self.window_days, Unset):
            window_days = self.window_days.value

        enabled = self.enabled

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if recipients is not UNSET:
            field_dict["recipients"] = recipients
        if locale is not UNSET:
            field_dict["locale"] = locale
        if window_days is not UNSET:
            field_dict["window_days"] = window_days
        if enabled is not UNSET:
            field_dict["enabled"] = enabled

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        recipients = cast(list[str], d.pop("recipients", UNSET))

        locale = d.pop("locale", UNSET)

        _window_days = d.pop("window_days", UNSET)
        window_days: UpdateAdsReportScheduleBodyWindowDays | Unset
        if isinstance(_window_days, Unset):
            window_days = UNSET
        else:
            window_days = UpdateAdsReportScheduleBodyWindowDays(_window_days)

        enabled = d.pop("enabled", UNSET)

        update_ads_report_schedule_body = cls(
            recipients=recipients,
            locale=locale,
            window_days=window_days,
            enabled=enabled,
        )

        update_ads_report_schedule_body.additional_properties = d
        return update_ads_report_schedule_body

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
