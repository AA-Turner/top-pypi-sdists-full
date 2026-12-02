from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="MigrationPlannedRecord")


@_attrs_define
class MigrationPlannedRecord:
    """One record as the cutover will publish it.

    Attributes:
        name (str):
        type_ (str):
        value (str):
        ttl (int): The **lowered** cutover TTL, unlike `MigrationDnsRecord.ttl`.
        priority (int | None | Unset):
        repointed_from (str | Unset): The source's value when we are changing it; empty on a verbatim copy. Repointing
            is the only part of a cutover that can take a site down, so the old and new values are shown side by side.
    """

    name: str
    type_: str
    value: str
    ttl: int
    priority: int | None | Unset = UNSET
    repointed_from: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        type_ = self.type_

        value = self.value

        ttl = self.ttl

        priority: int | None | Unset
        if isinstance(self.priority, Unset):
            priority = UNSET
        else:
            priority = self.priority

        repointed_from = self.repointed_from

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "type": type_,
                "value": value,
                "ttl": ttl,
            }
        )
        if priority is not UNSET:
            field_dict["priority"] = priority
        if repointed_from is not UNSET:
            field_dict["repointed_from"] = repointed_from

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        type_ = d.pop("type")

        value = d.pop("value")

        ttl = d.pop("ttl")

        def _parse_priority(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        priority = _parse_priority(d.pop("priority", UNSET))

        repointed_from = d.pop("repointed_from", UNSET)

        migration_planned_record = cls(
            name=name,
            type_=type_,
            value=value,
            ttl=ttl,
            priority=priority,
            repointed_from=repointed_from,
        )

        migration_planned_record.additional_properties = d
        return migration_planned_record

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
