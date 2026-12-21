from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.dns_record_type import DnsRecordType
from ..types import UNSET, Unset

T = TypeVar("T", bound="DnsRecordMatch")


@_attrs_define
class DnsRecordMatch:
    """Which records a bulk `dns_record_delete` removes in each selected zone.

    Attributes:
        type_ (DnsRecordType): A DNS resource-record type the shared editor supports. Not every provider holds every
            type: the record list's `supported_types` names the ones this zone's provider can hold, and a write of any other
            type is refused with `422` (`refusal.dns.typeNotSupported`). `DS` is not here because it lives in the parent
            zone (the registrar's DNSSEC call); `SOA` is the provider's own.

            Value grammar for the structured types (stored in one canonical spelling): `SRV` `weight port target` with
            `priority`; `CAA` `flags tag "value"` (tag `issue`, `issuewild`, `iodef`, `issuemail`, `issuevmc`,
            `contactemail`, `contactphone`); `TLSA` `usage selector matching-type hex`; `PTR` a host name; `SVCB`/`HTTPS`
            `target key=value …` with `priority` as the SvcPriority (`0` = alias mode, target only; `.` = the owner name
            itself).
        name (str): The host name on each domain, `@` for the domain itself.
        value (str | Unset): Optional. Without it every record of that type at that name is deleted.
    """

    type_: DnsRecordType
    name: str
    value: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        type_ = self.type_.value

        name = self.name

        value = self.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "type": type_,
                "name": name,
            }
        )
        if value is not UNSET:
            field_dict["value"] = value

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        type_ = DnsRecordType(d.pop("type"))

        name = d.pop("name")

        value = d.pop("value", UNSET)

        dns_record_match = cls(
            type_=type_,
            name=name,
            value=value,
        )

        dns_record_match.additional_properties = d
        return dns_record_match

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
