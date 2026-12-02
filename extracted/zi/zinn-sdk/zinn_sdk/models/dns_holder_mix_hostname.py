from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.dns_holder_mix_record import DnsHolderMixRecord


T = TypeVar("T", bound="DnsHolderMixHostname")


@_attrs_define
class DnsHolderMixHostname:
    """
    Attributes:
        name (str): The record name in the zone (`@`, `www`).
        host (str):  Example: www.example.com.
        holder_records (list[DnsHolderMixRecord]):
        site_records (list[DnsHolderMixRecord]):
    """

    name: str
    host: str
    holder_records: list[DnsHolderMixRecord]
    site_records: list[DnsHolderMixRecord]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        host = self.host

        holder_records = []
        for holder_records_item_data in self.holder_records:
            holder_records_item = holder_records_item_data.to_dict()
            holder_records.append(holder_records_item)

        site_records = []
        for site_records_item_data in self.site_records:
            site_records_item = site_records_item_data.to_dict()
            site_records.append(site_records_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "host": host,
                "holder_records": holder_records,
                "site_records": site_records,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.dns_holder_mix_record import DnsHolderMixRecord  # noqa: PLC0415

        d = dict(src_dict)
        name = d.pop("name")

        host = d.pop("host")

        holder_records = []
        _holder_records = d.pop("holder_records")
        for holder_records_item_data in _holder_records:
            holder_records_item = DnsHolderMixRecord.from_dict(holder_records_item_data)

            holder_records.append(holder_records_item)

        site_records = []
        _site_records = d.pop("site_records")
        for site_records_item_data in _site_records:
            site_records_item = DnsHolderMixRecord.from_dict(site_records_item_data)

            site_records.append(site_records_item)

        dns_holder_mix_hostname = cls(
            name=name,
            host=host,
            holder_records=holder_records,
            site_records=site_records,
        )

        dns_holder_mix_hostname.additional_properties = d
        return dns_holder_mix_hostname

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
