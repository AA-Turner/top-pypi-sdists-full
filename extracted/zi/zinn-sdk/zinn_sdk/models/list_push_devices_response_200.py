from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.push_device import PushDevice


T = TypeVar("T", bound="ListPushDevicesResponse200")


@_attrs_define
class ListPushDevicesResponse200:
    """
    Attributes:
        devices (list[PushDevice]):
        web_push_key (str | Unset): The VAPID public key (base64url) a browser subscribes with to register itself as
            `platform=web`; empty when web app alerts are not offered.
    """

    devices: list[PushDevice]
    web_push_key: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        devices = []
        for devices_item_data in self.devices:
            devices_item = devices_item_data.to_dict()
            devices.append(devices_item)

        web_push_key = self.web_push_key

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "devices": devices,
            }
        )
        if web_push_key is not UNSET:
            field_dict["web_push_key"] = web_push_key

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.push_device import PushDevice  # noqa: PLC0415

        d = dict(src_dict)
        devices = []
        _devices = d.pop("devices")
        for devices_item_data in _devices:
            devices_item = PushDevice.from_dict(devices_item_data)

            devices.append(devices_item)

        web_push_key = d.pop("web_push_key", UNSET)

        list_push_devices_response_200 = cls(
            devices=devices,
            web_push_key=web_push_key,
        )

        list_push_devices_response_200.additional_properties = d
        return list_push_devices_response_200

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
