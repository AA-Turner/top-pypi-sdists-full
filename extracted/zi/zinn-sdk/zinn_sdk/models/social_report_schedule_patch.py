from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.social_report_schedule_patch_cadence import SocialReportSchedulePatchCadence
from ..types import UNSET, Unset

T = TypeVar("T", bound="SocialReportSchedulePatch")


@_attrs_define
class SocialReportSchedulePatch:
    """
    Attributes:
        cadence (SocialReportSchedulePatchCadence | Unset):
        recipients (list[str] | Unset):
        locale (str | Unset):
        enabled (bool | Unset):
    """

    cadence: SocialReportSchedulePatchCadence | Unset = UNSET
    recipients: list[str] | Unset = UNSET
    locale: str | Unset = UNSET
    enabled: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        cadence: str | Unset = UNSET
        if not isinstance(self.cadence, Unset):
            cadence = self.cadence.value

        recipients: list[str] | Unset = UNSET
        if not isinstance(self.recipients, Unset):
            recipients = self.recipients

        locale = self.locale

        enabled = self.enabled

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if cadence is not UNSET:
            field_dict["cadence"] = cadence
        if recipients is not UNSET:
            field_dict["recipients"] = recipients
        if locale is not UNSET:
            field_dict["locale"] = locale
        if enabled is not UNSET:
            field_dict["enabled"] = enabled

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _cadence = d.pop("cadence", UNSET)
        cadence: SocialReportSchedulePatchCadence | Unset
        if isinstance(_cadence, Unset):
            cadence = UNSET
        else:
            cadence = SocialReportSchedulePatchCadence(_cadence)

        recipients = cast(list[str], d.pop("recipients", UNSET))

        locale = d.pop("locale", UNSET)

        enabled = d.pop("enabled", UNSET)

        social_report_schedule_patch = cls(
            cadence=cadence,
            recipients=recipients,
            locale=locale,
            enabled=enabled,
        )

        social_report_schedule_patch.additional_properties = d
        return social_report_schedule_patch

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
