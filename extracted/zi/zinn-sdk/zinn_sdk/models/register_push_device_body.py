from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.register_push_device_body_platform import RegisterPushDeviceBodyPlatform
from ..types import UNSET, Unset

T = TypeVar("T", bound="RegisterPushDeviceBody")


@_attrs_define
class RegisterPushDeviceBody:
    """
    Attributes:
        installation_id (str): A random id the app generates once per install and keeps.
        token (str): The push token the phone's operating system issued to the app (at most 320 characters). For
            `platform=web` (the dashboard installed as an app, row 28): the browser's `PushSubscription.toJSON` as JSON
            text, made with `web_push_key`; its endpoint must be a browser push service (Google, Mozilla, Apple, Microsoft)
            or it is refused (422).
        platform (RegisterPushDeviceBodyPlatform): `web` = the dashboard installed as an app in a browser (Web Push).
        device_name (str | Unset):
        os_version (str | Unset):
        app_version (str | Unset):
        locale (str | Unset):
        time_zone (str | Unset): An IANA zone, e.g. Europe/London.
    """

    installation_id: str
    token: str
    platform: RegisterPushDeviceBodyPlatform
    device_name: str | Unset = UNSET
    os_version: str | Unset = UNSET
    app_version: str | Unset = UNSET
    locale: str | Unset = UNSET
    time_zone: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        installation_id = self.installation_id

        token = self.token

        platform = self.platform.value

        device_name = self.device_name

        os_version = self.os_version

        app_version = self.app_version

        locale = self.locale

        time_zone = self.time_zone

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "installation_id": installation_id,
                "token": token,
                "platform": platform,
            }
        )
        if device_name is not UNSET:
            field_dict["device_name"] = device_name
        if os_version is not UNSET:
            field_dict["os_version"] = os_version
        if app_version is not UNSET:
            field_dict["app_version"] = app_version
        if locale is not UNSET:
            field_dict["locale"] = locale
        if time_zone is not UNSET:
            field_dict["time_zone"] = time_zone

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        installation_id = d.pop("installation_id")

        token = d.pop("token")

        platform = RegisterPushDeviceBodyPlatform(d.pop("platform"))

        device_name = d.pop("device_name", UNSET)

        os_version = d.pop("os_version", UNSET)

        app_version = d.pop("app_version", UNSET)

        locale = d.pop("locale", UNSET)

        time_zone = d.pop("time_zone", UNSET)

        register_push_device_body = cls(
            installation_id=installation_id,
            token=token,
            platform=platform,
            device_name=device_name,
            os_version=os_version,
            app_version=app_version,
            locale=locale,
            time_zone=time_zone,
        )

        register_push_device_body.additional_properties = d
        return register_push_device_body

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
