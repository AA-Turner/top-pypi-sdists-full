from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SiteDomainPointingSetOwnDnsType0RecordsItem")


@_attrs_define
class SiteDomainPointingSetOwnDnsType0RecordsItem:
    """
    Attributes:
        type_ (str):  Example: A.
        name (str):  Example: @.
        host (str):  Example: example.com.
        value (str):  Example: 144.76.116.188.
        proxied (bool | None): `true` on Cloudflare (the orange cloud: hides the server address and is what our server's
            origin lock expects). Null where the DNS host has no proxy.
    """

    type_: str
    name: str
    host: str
    value: str
    proxied: bool | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        type_ = self.type_

        name = self.name

        host = self.host

        value = self.value

        proxied: bool | None
        proxied = self.proxied

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "type": type_,
                "name": name,
                "host": host,
                "value": value,
                "proxied": proxied,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        type_ = d.pop("type")

        name = d.pop("name")

        host = d.pop("host")

        value = d.pop("value")

        def _parse_proxied(data: object) -> bool | None:
            if data is None:
                return data
            return cast(bool | None, data)

        proxied = _parse_proxied(d.pop("proxied"))

        site_domain_pointing_set_own_dns_type_0_records_item = cls(
            type_=type_,
            name=name,
            host=host,
            value=value,
            proxied=proxied,
        )

        site_domain_pointing_set_own_dns_type_0_records_item.additional_properties = d
        return site_domain_pointing_set_own_dns_type_0_records_item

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
