from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="BrandDnsRecord")


@_attrs_define
class BrandDnsRecord:
    """One DNS record to publish, **exactly** as the provider asked for it.

    ⛔ Render it verbatim. Do not trim it, lower-case it, strip a trailing dot or re-root the name against the customer's
    zone: a human pastes these into a registrar's panel, and a value that was improved is a value that does not verify.

        Attributes:
            record_type (str): `CNAME`, `TXT`, `MX`…
            name (str):
            value (str):
            purpose (str): The provider's own grouping word (`DKIM`, `SPF`, `routing`, `ownership`, `certificate`) so a list
                of TXT records is not undifferentiated noise.
            priority (int | None | Unset): `MX` only. Null elsewhere rather than a fake 0.
    """

    record_type: str
    name: str
    value: str
    purpose: str
    priority: int | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        record_type = self.record_type

        name = self.name

        value = self.value

        purpose = self.purpose

        priority: int | None | Unset
        if isinstance(self.priority, Unset):
            priority = UNSET
        else:
            priority = self.priority

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "record_type": record_type,
                "name": name,
                "value": value,
                "purpose": purpose,
            }
        )
        if priority is not UNSET:
            field_dict["priority"] = priority

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        record_type = d.pop("record_type")

        name = d.pop("name")

        value = d.pop("value")

        purpose = d.pop("purpose")

        def _parse_priority(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        priority = _parse_priority(d.pop("priority", UNSET))

        brand_dns_record = cls(
            record_type=record_type,
            name=name,
            value=value,
            purpose=purpose,
            priority=priority,
        )

        brand_dns_record.additional_properties = d
        return brand_dns_record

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
