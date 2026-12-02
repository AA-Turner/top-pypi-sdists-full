from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_report_schedule_input_cadence import AdsReportScheduleInputCadence
from ..models.ads_report_schedule_input_window_days import AdsReportScheduleInputWindowDays
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsReportScheduleInput")


@_attrs_define
class AdsReportScheduleInput:
    """
    Attributes:
        cadence (AdsReportScheduleInputCadence):
        recipients (list[str]):
        org_id (UUID | Unset): The client organisation the report is about.
        window_days (AdsReportScheduleInputWindowDays | Unset): Default 7 (weekly) or 30 (monthly).
        locale (str | Unset): One of the 58 platform languages. Default: 'en'.
        enabled (bool | Unset):  Default: True.
    """

    cadence: AdsReportScheduleInputCadence
    recipients: list[str]
    org_id: UUID | Unset = UNSET
    window_days: AdsReportScheduleInputWindowDays | Unset = UNSET
    locale: str | Unset = "en"
    enabled: bool | Unset = True
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        cadence = self.cadence.value

        recipients = self.recipients

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        window_days: int | Unset = UNSET
        if not isinstance(self.window_days, Unset):
            window_days = self.window_days.value

        locale = self.locale

        enabled = self.enabled

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "cadence": cadence,
                "recipients": recipients,
            }
        )
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if window_days is not UNSET:
            field_dict["window_days"] = window_days
        if locale is not UNSET:
            field_dict["locale"] = locale
        if enabled is not UNSET:
            field_dict["enabled"] = enabled

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        cadence = AdsReportScheduleInputCadence(d.pop("cadence"))

        recipients = cast(list[str], d.pop("recipients"))

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        _window_days = d.pop("window_days", UNSET)
        window_days: AdsReportScheduleInputWindowDays | Unset
        if isinstance(_window_days, Unset):
            window_days = UNSET
        else:
            window_days = AdsReportScheduleInputWindowDays(_window_days)

        locale = d.pop("locale", UNSET)

        enabled = d.pop("enabled", UNSET)

        ads_report_schedule_input = cls(
            cadence=cadence,
            recipients=recipients,
            org_id=org_id,
            window_days=window_days,
            locale=locale,
            enabled=enabled,
        )

        ads_report_schedule_input.additional_properties = d
        return ads_report_schedule_input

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
