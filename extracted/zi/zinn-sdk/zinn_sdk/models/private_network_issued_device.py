from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.private_network_device import PrivateNetworkDevice


T = TypeVar("T", bound="PrivateNetworkIssuedDevice")


@_attrs_define
class PrivateNetworkIssuedDevice:
    """
    Attributes:
        seat (PrivateNetworkDevice):
        config (str): The complete WireGuard configuration file. ⛔⛔ Returned ONCE, on this response only. It contains
            the device's private key, which is generated in memory and never stored anywhere by Zinn® — so no endpoint can
            return it again. Save it or rotate the device.
    """

    seat: PrivateNetworkDevice
    config: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        seat = self.seat.to_dict()

        config = self.config

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "seat": seat,
                "config": config,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.private_network_device import PrivateNetworkDevice  # noqa: PLC0415

        d = dict(src_dict)
        seat = PrivateNetworkDevice.from_dict(d.pop("seat"))

        config = d.pop("config")

        private_network_issued_device = cls(
            seat=seat,
            config=config,
        )

        private_network_issued_device.additional_properties = d
        return private_network_issued_device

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
