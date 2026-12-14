from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.dns_record_type import DnsRecordType
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.dns_record import DnsRecord
    from ..models.page_meta import PageMeta


T = TypeVar("T", bound="DnsRecordList")


@_attrs_define
class DnsRecordList:
    """A **page** of a zone's records. This was the platform's last unbounded collection: the whole zone came back in one
    response and the dashboard rendered it unvirtualised, so a 5,000-record zone was 5,000 DOM rows. Walk
    `page.next_cursor` until `page.has_more` is false — a client that reads only the first page has read only the first
    page.

        Attributes:
            data (list[DnsRecord]):
            page (PageMeta):
            hosted (bool | Unset): Whether this platform hosts the domain's zone. `false` only on a `?not_hosted=empty`
                answer, where the empty `data` means "no zone here", not "no records".
            supported_types (list[DnsRecordType] | Unset): The record types this zone's DNS provider can hold, in a stable
                order — what an editor should offer. A write of any other type is refused with `422`
                (`refusal.dns.typeNotSupported`). Example: ['A', 'AAAA', 'CNAME', 'MX', 'TXT', 'SRV', 'CAA', 'NS', 'PTR',
                'TLSA', 'SVCB', 'HTTPS'].
            apex_alias (bool | Unset): Whether this zone's DNS network answers a `CNAME` at the zone apex (`@`) as the
                target's addresses (an ALIAS, or CNAME flattening). An editor offers an `ALIAS` record only when this is `true`,
                and writes it as `CNAME` at `@` (P6e-023). When `false`, an apex `CNAME` write is refused with `422`
                (`refusal.dns.apexAliasNotSupported`). Absent on a `?not_hosted=empty` answer. Example: True.
    """

    data: list[DnsRecord]
    page: PageMeta
    hosted: bool | Unset = UNSET
    supported_types: list[DnsRecordType] | Unset = UNSET
    apex_alias: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        page = self.page.to_dict()

        hosted = self.hosted

        supported_types: list[str] | Unset = UNSET
        if not isinstance(self.supported_types, Unset):
            supported_types = []
            for supported_types_item_data in self.supported_types:
                supported_types_item = supported_types_item_data.value
                supported_types.append(supported_types_item)

        apex_alias = self.apex_alias

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "page": page,
            }
        )
        if hosted is not UNSET:
            field_dict["hosted"] = hosted
        if supported_types is not UNSET:
            field_dict["supported_types"] = supported_types
        if apex_alias is not UNSET:
            field_dict["apex_alias"] = apex_alias

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.dns_record import DnsRecord  # noqa: PLC0415
        from ..models.page_meta import PageMeta  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = DnsRecord.from_dict(data_item_data)

            data.append(data_item)

        page = PageMeta.from_dict(d.pop("page"))

        hosted = d.pop("hosted", UNSET)

        _supported_types = d.pop("supported_types", UNSET)
        supported_types: list[DnsRecordType] | Unset = UNSET
        if _supported_types is not UNSET:
            supported_types = []
            for supported_types_item_data in _supported_types:
                supported_types_item = DnsRecordType(supported_types_item_data)

                supported_types.append(supported_types_item)

        apex_alias = d.pop("apex_alias", UNSET)

        dns_record_list = cls(
            data=data,
            page=page,
            hosted=hosted,
            supported_types=supported_types,
            apex_alias=apex_alias,
        )

        dns_record_list.additional_properties = d
        return dns_record_list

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
