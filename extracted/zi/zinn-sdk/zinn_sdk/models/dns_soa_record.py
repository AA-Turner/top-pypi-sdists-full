from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="DnsSoaRecord")


@_attrs_define
class DnsSoaRecord:
    """
    Attributes:
        primary_nameserver (str):  Example: ns1.zinndigital.com.
        hostmaster (str): The zone administrator's mailbox (the SOA RNAME as an address). Example:
            hostmaster@zinndigital.com.
        serial (int):  Example: 2026102001.
        refresh (int): Seconds Example: 7200.
        retry (int): Seconds Example: 900.
        expire (int): Seconds Example: 1209600.
        minimum_ttl (int): Seconds a resolver may cache a "no such record" answer. Example: 300.
    """

    primary_nameserver: str
    hostmaster: str
    serial: int
    refresh: int
    retry: int
    expire: int
    minimum_ttl: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        primary_nameserver = self.primary_nameserver

        hostmaster = self.hostmaster

        serial = self.serial

        refresh = self.refresh

        retry = self.retry

        expire = self.expire

        minimum_ttl = self.minimum_ttl

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "primary_nameserver": primary_nameserver,
                "hostmaster": hostmaster,
                "serial": serial,
                "refresh": refresh,
                "retry": retry,
                "expire": expire,
                "minimum_ttl": minimum_ttl,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        primary_nameserver = d.pop("primary_nameserver")

        hostmaster = d.pop("hostmaster")

        serial = d.pop("serial")

        refresh = d.pop("refresh")

        retry = d.pop("retry")

        expire = d.pop("expire")

        minimum_ttl = d.pop("minimum_ttl")

        dns_soa_record = cls(
            primary_nameserver=primary_nameserver,
            hostmaster=hostmaster,
            serial=serial,
            refresh=refresh,
            retry=retry,
            expire=expire,
            minimum_ttl=minimum_ttl,
        )

        dns_soa_record.additional_properties = d
        return dns_soa_record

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
