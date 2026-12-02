from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.dns_record_plan_type import DnsRecordPlanType

T = TypeVar("T", bound="DnsRecordPlan")


@_attrs_define
class DnsRecordPlan:
    """One record the customer's zone must carry for this hostname to serve.

    Attributes:
        name (str):
        type_ (DnsRecordPlanType):
        value (str):
        ttl (int):
    """

    name: str
    type_: DnsRecordPlanType
    value: str
    ttl: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        type_ = self.type_.value

        value = self.value

        ttl = self.ttl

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

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        type_ = DnsRecordPlanType(d.pop("type"))

        value = d.pop("value")

        ttl = d.pop("ttl")

        dns_record_plan = cls(
            name=name,
            type_=type_,
            value=value,
            ttl=ttl,
        )

        dns_record_plan.additional_properties = d
        return dns_record_plan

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
