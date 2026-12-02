from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="UpdatePushDeviceBody")


@_attrs_define
class UpdatePushDeviceBody:
    """
    Attributes:
        device_name (str | Unset):
        locale (str | Unset):
        time_zone (str | Unset):
        quiet_enabled (bool | Unset):
        quiet_start (int | Unset):
        quiet_end (int | Unset):
    """

    device_name: str | Unset = UNSET
    locale: str | Unset = UNSET
    time_zone: str | Unset = UNSET
    quiet_enabled: bool | Unset = UNSET
    quiet_start: int | Unset = UNSET
    quiet_end: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        device_name = self.device_name

        locale = self.locale

        time_zone = self.time_zone

        quiet_enabled = self.quiet_enabled

        quiet_start = self.quiet_start

        quiet_end = self.quiet_end

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if device_name is not UNSET:
            field_dict["device_name"] = device_name
        if locale is not UNSET:
            field_dict["locale"] = locale
        if time_zone is not UNSET:
            field_dict["time_zone"] = time_zone
        if quiet_enabled is not UNSET:
            field_dict["quiet_enabled"] = quiet_enabled
        if quiet_start is not UNSET:
            field_dict["quiet_start"] = quiet_start
        if quiet_end is not UNSET:
            field_dict["quiet_end"] = quiet_end

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        device_name = d.pop("device_name", UNSET)

        locale = d.pop("locale", UNSET)

        time_zone = d.pop("time_zone", UNSET)

        quiet_enabled = d.pop("quiet_enabled", UNSET)

        quiet_start = d.pop("quiet_start", UNSET)

        quiet_end = d.pop("quiet_end", UNSET)

        update_push_device_body = cls(
            device_name=device_name,
            locale=locale,
            time_zone=time_zone,
            quiet_enabled=quiet_enabled,
            quiet_start=quiet_start,
            quiet_end=quiet_end,
        )

        update_push_device_body.additional_properties = d
        return update_push_device_body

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
