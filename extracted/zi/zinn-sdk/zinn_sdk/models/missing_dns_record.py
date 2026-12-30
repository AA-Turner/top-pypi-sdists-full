from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="MissingDnsRecord")


@_attrs_define
class MissingDnsRecord:
    """What a DNS record said before it vanished at the DNS host.

    Attributes:
        id (UUID):
        name (str): Relative to the zone; `@` is the domain itself.
        type_ (str):
        value (str):
        ttl (int):
        priority (int | None):
        detected_at (datetime.datetime): When the check first missed it.
    """

    id: UUID
    name: str
    type_: str
    value: str
    ttl: int
    priority: int | None
    detected_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        name = self.name

        type_ = self.type_

        value = self.value

        ttl = self.ttl

        priority: int | None
        priority = self.priority

        detected_at = self.detected_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "type": type_,
                "value": value,
                "ttl": ttl,
                "priority": priority,
                "detected_at": detected_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        name = d.pop("name")

        type_ = d.pop("type")

        value = d.pop("value")

        ttl = d.pop("ttl")

        def _parse_priority(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        priority = _parse_priority(d.pop("priority"))

        detected_at = datetime.datetime.fromisoformat(d.pop("detected_at"))

        missing_dns_record = cls(
            id=id,
            name=name,
            type_=type_,
            value=value,
            ttl=ttl,
            priority=priority,
            detected_at=detected_at,
        )

        missing_dns_record.additional_properties = d
        return missing_dns_record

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
