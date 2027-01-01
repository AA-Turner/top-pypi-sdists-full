from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.device_platform import DevicePlatform
from ..types import UNSET, Unset

T = TypeVar("T", bound="Device")


@_attrs_define
class Device:
    """A phone of the signed-in person, registered for push in the session's
    workspace. Its token is never answered. Live (`@live`): each change is
    published to its person.

        Attributes:
            id (str): A device's ID: `dev_` and a UUIDv7.
            platform (DevicePlatform): Where a device's pushes go: APNs or FCM.
            sandbox (bool): An iOS development build's: pushed through APNs' sandbox.
            created_at (datetime.datetime):
            updated_at (datetime.datetime): Its last registration: the app registers it at each start.
            version (int):
    """

    id: str
    platform: DevicePlatform
    sandbox: bool
    created_at: datetime.datetime
    updated_at: datetime.datetime
    version: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        platform = self.platform.value

        sandbox = self.sandbox

        created_at = self.created_at.isoformat()

        updated_at = self.updated_at.isoformat()

        version = self.version

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "platform": platform,
                "sandbox": sandbox,
                "createdAt": created_at,
                "updatedAt": updated_at,
                "version": version,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        platform = DevicePlatform(d.pop("platform"))

        sandbox = d.pop("sandbox")

        created_at = datetime.datetime.fromisoformat(d.pop("createdAt"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updatedAt"))

        version = d.pop("version")

        device = cls(
            id=id,
            platform=platform,
            sandbox=sandbox,
            created_at=created_at,
            updated_at=updated_at,
            version=version,
        )

        device.additional_properties = d
        return device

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
