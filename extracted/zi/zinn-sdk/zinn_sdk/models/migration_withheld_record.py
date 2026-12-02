from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.migration_withheld_record_reason import MigrationWithheldRecordReason

T = TypeVar("T", bound="MigrationWithheldRecord")


@_attrs_define
class MigrationWithheldRecord:
    """A record read off the source that the cutover will deliberately NOT serve. ⛔ Distinct from an *unsupported* record,
    which we cannot express: this one we can express and have chosen not to publish.

        Attributes:
            name (str):
            type_ (str):
            value (str):
            reason (MigrationWithheldRecordReason): `source_nameservers` — the old host's apex `NS` set, which would re-
                delegate the zone back to the host being migrated away from. `no_ipv6_destination` — an `AAAA` with nowhere to
                point, which copied verbatim would serve the OLD site to IPv6 visitors while every IPv4 check reported the
                migration perfect.
    """

    name: str
    type_: str
    value: str
    reason: MigrationWithheldRecordReason
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        type_ = self.type_

        value = self.value

        reason = self.reason.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "type": type_,
                "value": value,
                "reason": reason,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        type_ = d.pop("type")

        value = d.pop("value")

        reason = MigrationWithheldRecordReason(d.pop("reason"))

        migration_withheld_record = cls(
            name=name,
            type_=type_,
            value=value,
            reason=reason,
        )

        migration_withheld_record.additional_properties = d
        return migration_withheld_record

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
