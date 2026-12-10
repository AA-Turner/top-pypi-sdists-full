from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.org_domain_claim_record_purpose import OrgDomainClaimRecordPurpose
from ..models.org_domain_claim_record_record_type import OrgDomainClaimRecordRecordType

T = TypeVar("T", bound="OrgDomainClaimRecord")


@_attrs_define
class OrgDomainClaimRecord:
    """
    Attributes:
        record_type (OrgDomainClaimRecordRecordType):
        name (str): Where to publish it: _domain-verify.<domain>.
        value (str): domain-verify=<token>, unique to this claim.
        priority (int | None):
        purpose (OrgDomainClaimRecordPurpose):
    """

    record_type: OrgDomainClaimRecordRecordType
    name: str
    value: str
    priority: int | None
    purpose: OrgDomainClaimRecordPurpose
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        record_type = self.record_type.value

        name = self.name

        value = self.value

        priority: int | None
        priority = self.priority

        purpose = self.purpose.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "record_type": record_type,
                "name": name,
                "value": value,
                "priority": priority,
                "purpose": purpose,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        record_type = OrgDomainClaimRecordRecordType(d.pop("record_type"))

        name = d.pop("name")

        value = d.pop("value")

        def _parse_priority(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        priority = _parse_priority(d.pop("priority"))

        purpose = OrgDomainClaimRecordPurpose(d.pop("purpose"))

        org_domain_claim_record = cls(
            record_type=record_type,
            name=name,
            value=value,
            priority=priority,
            purpose=purpose,
        )

        org_domain_claim_record.additional_properties = d
        return org_domain_claim_record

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
