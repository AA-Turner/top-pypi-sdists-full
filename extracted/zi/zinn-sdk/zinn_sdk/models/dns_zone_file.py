from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="DnsZoneFile")


@_attrs_define
class DnsZoneFile:
    """A domain's DNS records as a standard (RFC 1035) zone file.

    Attributes:
        domain (str): The zone's name.
        filename (str): A suggested file name for a download, `<domain>.zone`.
        record_count (int): How many records the file holds.
        zone_file (str): The zone file text.
    """

    domain: str
    filename: str
    record_count: int
    zone_file: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        domain = self.domain

        filename = self.filename

        record_count = self.record_count

        zone_file = self.zone_file

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "domain": domain,
                "filename": filename,
                "record_count": record_count,
                "zone_file": zone_file,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        domain = d.pop("domain")

        filename = d.pop("filename")

        record_count = d.pop("record_count")

        zone_file = d.pop("zone_file")

        dns_zone_file = cls(
            domain=domain,
            filename=filename,
            record_count=record_count,
            zone_file=zone_file,
        )

        dns_zone_file.additional_properties = d
        return dns_zone_file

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
