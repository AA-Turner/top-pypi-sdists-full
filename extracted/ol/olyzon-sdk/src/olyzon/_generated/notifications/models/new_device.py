from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.device_platform import DevicePlatform
from ..types import UNSET, Unset

T = TypeVar("T", bound="NewDevice")


@_attrs_define
class NewDevice:
    """A phone to register, with the token `@capacitor/push-notifications` gave it.

    Attributes:
        platform (DevicePlatform): Where a device's pushes go: APNs or FCM.
        token (str):
        sandbox (bool | Unset): An iOS development build: its token only works with APNs' sandbox.
    """

    platform: DevicePlatform
    token: str
    sandbox: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        platform = self.platform.value

        token = self.token

        sandbox = self.sandbox

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "platform": platform,
                "token": token,
            }
        )
        if sandbox is not UNSET:
            field_dict["sandbox"] = sandbox

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        platform = DevicePlatform(d.pop("platform"))

        token = d.pop("token")

        sandbox = d.pop("sandbox", UNSET)

        new_device = cls(
            platform=platform,
            token=token,
            sandbox=sandbox,
        )

        new_device.additional_properties = d
        return new_device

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
