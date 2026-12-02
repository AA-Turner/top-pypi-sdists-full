from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.dns_record_type import DnsRecordType
from ..types import UNSET, Unset

T = TypeVar("T", bound="DnsRecordWrite")


@_attrs_define
class DnsRecordWrite:
    """Create/replace a DNS record. Priority is required for MX/SRV/SVCB/HTTPS and rejected otherwise. The value of a
    structured type (SRV, CAA, TLSA, PTR, SVCB, HTTPS) must fit its grammar (see `DnsRecordType`) or the write is a
    `422` naming the field; it is stored in the canonical spelling. A value the provider itself refuses is a `422`
    (`refusal.dns.recordRejected`).

        Attributes:
            name (str): The record name — `@`/empty for the apex, or a relative/absolute host. Example: www.
            type_ (DnsRecordType): A DNS resource-record type the shared editor supports (docs/31 §5.2). Not every provider
                holds every type: the record list's `supported_types` names the ones this zone's provider can hold, and a write
                of any other type is refused with `422` (`refusal.dns.typeNotSupported`). `DS` is not here because it lives in
                the parent zone (the registrar's DNSSEC call); `SOA` is the provider's own.

                Value grammar for the structured types (stored in one canonical spelling): `SRV` `weight port target` with
                `priority`; `CAA` `flags tag "value"` (tag `issue`, `issuewild`, `iodef`, `issuemail`, `issuevmc`,
                `contactemail`, `contactphone`); `TLSA` `usage selector matching-type hex`; `PTR` a host name; `SVCB`/`HTTPS`
                `target key=value …` with `priority` as the SvcPriority (`0` = alias mode, target only; `.` = the owner name
                itself).
            value (str):  Example: 203.0.113.10.
            ttl (int | Unset): Seconds (60 or more), or `1` for automatic. A provider with no automatic TTL stores 3600.
                Default: 3600.
            priority (int | None | Unset):
            proxied (bool | None | Unset): Serve this record through the provider's HTTP proxy — Cloudflare's orange cloud.
                **`A` and `AAAA` only**; sending it on any other type is a `422` rather than a silent drop, because a request we
                can never satisfy must not leave the caller believing their origin is hidden.

                ⛔ **Omitting it means *no per-record opinion*, NOT "off".** The organisation's default then applies, which is
                what every record created before this field existed already does. A client that has never heard of proxying
                therefore keeps behaving exactly as it did — where a `false` default would have it un-proxy every record it
                touched, publishing origin IPs one edit at a time.

                An explicit `false` is honoured even when the organisation's default is on. ⚠️ An explicit `true` is **not**
                honoured for a record an `MX` in the same zone points at: the proxy carries HTTP and HTTPS only, so orange-
                clouding a mail host ends delivery rather than degrading it.
    """

    name: str
    type_: DnsRecordType
    value: str
    ttl: int | Unset = 3600
    priority: int | None | Unset = UNSET
    proxied: bool | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        type_ = self.type_.value

        value = self.value

        ttl = self.ttl

        priority: int | None | Unset
        if isinstance(self.priority, Unset):
            priority = UNSET
        else:
            priority = self.priority

        proxied: bool | None | Unset
        if isinstance(self.proxied, Unset):
            proxied = UNSET
        else:
            proxied = self.proxied

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "type": type_,
                "value": value,
            }
        )
        if ttl is not UNSET:
            field_dict["ttl"] = ttl
        if priority is not UNSET:
            field_dict["priority"] = priority
        if proxied is not UNSET:
            field_dict["proxied"] = proxied

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        type_ = DnsRecordType(d.pop("type"))

        value = d.pop("value")

        ttl = d.pop("ttl", UNSET)

        def _parse_priority(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        priority = _parse_priority(d.pop("priority", UNSET))

        def _parse_proxied(data: object) -> bool | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(bool | None | Unset, data)

        proxied = _parse_proxied(d.pop("proxied", UNSET))

        dns_record_write = cls(
            name=name,
            type_=type_,
            value=value,
            ttl=ttl,
            priority=priority,
            proxied=proxied,
        )

        dns_record_write.additional_properties = d
        return dns_record_write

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
