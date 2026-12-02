from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.mail_dns_record_check_purpose import MailDnsRecordCheckPurpose
from ..models.mail_dns_record_check_status import MailDnsRecordCheckStatus

T = TypeVar("T", bound="MailDnsRecordCheck")


@_attrs_define
class MailDnsRecordCheck:
    """One mail DNS record a domain needs and what its own nameservers answer now.

    Attributes:
        type_ (str): MX, TXT, CNAME or SRV.
        host (str): The host as a DNS panel asks for it - `@` for the domain itself.
        name (str): The full record name.
        value (str):
        priority (int | None):
        purpose (MailDnsRecordCheckPurpose):
        status (MailDnsRecordCheckStatus):
        found (list[str]): What the nameservers answered instead, when `status` is `different`.
    """

    type_: str
    host: str
    name: str
    value: str
    priority: int | None
    purpose: MailDnsRecordCheckPurpose
    status: MailDnsRecordCheckStatus
    found: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        type_ = self.type_

        host = self.host

        name = self.name

        value = self.value

        priority: int | None
        priority = self.priority

        purpose = self.purpose.value

        status = self.status.value

        found = self.found

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "type": type_,
                "host": host,
                "name": name,
                "value": value,
                "priority": priority,
                "purpose": purpose,
                "status": status,
                "found": found,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        type_ = d.pop("type")

        host = d.pop("host")

        name = d.pop("name")

        value = d.pop("value")

        def _parse_priority(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        priority = _parse_priority(d.pop("priority"))

        purpose = MailDnsRecordCheckPurpose(d.pop("purpose"))

        status = MailDnsRecordCheckStatus(d.pop("status"))

        found = cast(list[str], d.pop("found"))

        mail_dns_record_check = cls(
            type_=type_,
            host=host,
            name=name,
            value=value,
            priority=priority,
            purpose=purpose,
            status=status,
            found=found,
        )

        mail_dns_record_check.additional_properties = d
        return mail_dns_record_check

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
