from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteCustomDomainWrite")


@_attrs_define
class SiteCustomDomainWrite:
    """
    Attributes:
        hostname (str):
        write_dns (bool | Unset): Publish the DNS records in the same call. Defaults to true because doing the DNS for
            the customer is the point of this surface; opting out is the unusual request. Default: True.
    """

    hostname: str
    write_dns: bool | Unset = True
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        hostname = self.hostname

        write_dns = self.write_dns

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "hostname": hostname,
            }
        )
        if write_dns is not UNSET:
            field_dict["write_dns"] = write_dns

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        hostname = d.pop("hostname")

        write_dns = d.pop("write_dns", UNSET)

        site_custom_domain_write = cls(
            hostname=hostname,
            write_dns=write_dns,
        )

        site_custom_domain_write.additional_properties = d
        return site_custom_domain_write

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
