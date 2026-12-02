from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.migration_dns_record_disposition import MigrationDnsRecordDisposition
from ..types import UNSET, Unset

T = TypeVar("T", bound="MigrationDnsRecord")


@_attrs_define
class MigrationDnsRecord:
    """One record read off the source's zone. Together these are the **dry run** for the DNS half: before the cutover they
    say exactly what will be published, and the `unsupported` rows say what could not be brought while the old host
    still exists to read them off.

        Attributes:
            name (str): Relative to the zone, with the apex as `@`.
            type_ (str):
            value (str):
            ttl (int): The TTL **as the source published it** — never the lowered cutover TTL. This is the value a rollback
                restores.
            disposition (MigrationDnsRecordDisposition):
            priority (int | None | Unset):
            reason (str | Unset): Machine code on an unsupported row; empty on a migratable one.
    """

    name: str
    type_: str
    value: str
    ttl: int
    disposition: MigrationDnsRecordDisposition
    priority: int | None | Unset = UNSET
    reason: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        type_ = self.type_

        value = self.value

        ttl = self.ttl

        disposition = self.disposition.value

        priority: int | None | Unset
        if isinstance(self.priority, Unset):
            priority = UNSET
        else:
            priority = self.priority

        reason = self.reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "type": type_,
                "value": value,
                "ttl": ttl,
                "disposition": disposition,
            }
        )
        if priority is not UNSET:
            field_dict["priority"] = priority
        if reason is not UNSET:
            field_dict["reason"] = reason

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        type_ = d.pop("type")

        value = d.pop("value")

        ttl = d.pop("ttl")

        disposition = MigrationDnsRecordDisposition(d.pop("disposition"))

        def _parse_priority(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        priority = _parse_priority(d.pop("priority", UNSET))

        reason = d.pop("reason", UNSET)

        migration_dns_record = cls(
            name=name,
            type_=type_,
            value=value,
            ttl=ttl,
            disposition=disposition,
            priority=priority,
            reason=reason,
        )

        migration_dns_record.additional_properties = d
        return migration_dns_record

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
