from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.rename_dns_record_type import RenameDnsRecordType

T = TypeVar("T", bound="RenameDnsRecord")


@_attrs_define
class RenameDnsRecord:
    """The DNS record that makes the new name reach the site.

    Attributes:
        type_ (RenameDnsRecordType):
        name (str): A fully-qualified DNS hostname, lowercase, no trailing dot. Its ending must be a real top-level
            domain (a public suffix such as com or co.uk; the reserved example, test and invalid are also accepted).
            Example: acme.example.com.
        value (str): The site's origin address.
    """

    type_: RenameDnsRecordType
    name: str
    value: str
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
                "value": value,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        type_ = RenameDnsRecordType(d.pop("type"))

        name = d.pop("name")

        value = d.pop("value")

        rename_dns_record = cls(
            type_=type_,
            name=name,
            value=value,
        )

        rename_dns_record.additional_properties = d
        return rename_dns_record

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
