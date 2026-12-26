from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ConnectContainerCloudflareBody")


@_attrs_define
class ConnectContainerCloudflareBody:
    """
    Attributes:
        api_token (str):
        zone (str): The zone name, e.g. example.com.
        hostname (str): The full hostname, e.g. app.example.com.
        proxied (bool | Unset):  Default: False.
        replace (bool | Unset):  Default: False.
    """

    api_token: str
    zone: str
    hostname: str
    proxied: bool | Unset = False
    replace: bool | Unset = False
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        api_token = self.api_token

        zone = self.zone

        hostname = self.hostname

        proxied = self.proxied

        replace = self.replace

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "api_token": api_token,
                "zone": zone,
                "hostname": hostname,
            }
        )
        if proxied is not UNSET:
            field_dict["proxied"] = proxied
        if replace is not UNSET:
            field_dict["replace"] = replace

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        api_token = d.pop("api_token")

        zone = d.pop("zone")

        hostname = d.pop("hostname")

        proxied = d.pop("proxied", UNSET)

        replace = d.pop("replace", UNSET)

        connect_container_cloudflare_body = cls(
            api_token=api_token,
            zone=zone,
            hostname=hostname,
            proxied=proxied,
            replace=replace,
        )

        connect_container_cloudflare_body.additional_properties = d
        return connect_container_cloudflare_body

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
