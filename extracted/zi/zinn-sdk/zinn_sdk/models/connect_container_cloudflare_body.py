from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ConnectContainerCloudflareBody")


@_attrs_define
class ConnectContainerCloudflareBody:
    """
    Attributes:
        zone (str): The zone name, e.g. example.com.
        hostname (str): The full hostname, e.g. app.example.com.
        api_token (str | Unset):
        connection_id (UUID | Unset): A connected Cloudflare account of this organization, instead of `api_token`.
        proxied (bool | Unset):  Default: False.
        replace (bool | Unset):  Default: False.
    """

    zone: str
    hostname: str
    api_token: str | Unset = UNSET
    connection_id: UUID | Unset = UNSET
    proxied: bool | Unset = False
    replace: bool | Unset = False
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        zone = self.zone

        hostname = self.hostname

        api_token = self.api_token

        connection_id: str | Unset = UNSET
        if not isinstance(self.connection_id, Unset):
            connection_id = str(self.connection_id)

        proxied = self.proxied

        replace = self.replace

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "zone": zone,
                "hostname": hostname,
            }
        )
        if api_token is not UNSET:
            field_dict["api_token"] = api_token
        if connection_id is not UNSET:
            field_dict["connection_id"] = connection_id
        if proxied is not UNSET:
            field_dict["proxied"] = proxied
        if replace is not UNSET:
            field_dict["replace"] = replace

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        zone = d.pop("zone")

        hostname = d.pop("hostname")

        api_token = d.pop("api_token", UNSET)

        _connection_id = d.pop("connection_id", UNSET)
        connection_id: UUID | Unset
        if isinstance(_connection_id, Unset):
            connection_id = UNSET
        else:
            connection_id = UUID(_connection_id)

        proxied = d.pop("proxied", UNSET)

        replace = d.pop("replace", UNSET)

        connect_container_cloudflare_body = cls(
            zone=zone,
            hostname=hostname,
            api_token=api_token,
            connection_id=connection_id,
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
