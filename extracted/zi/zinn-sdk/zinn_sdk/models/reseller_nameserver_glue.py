from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.reseller_nameserver_glue_type import ResellerNameserverGlueType
from ..types import UNSET, Unset

T = TypeVar("T", bound="ResellerNameserverGlue")


@_attrs_define
class ResellerNameserverGlue:
    """One glue record the reseller registers at their own registrar.

    Attributes:
        host (str): e.g. `ns1.acme-hosting.com`
        type_ (ResellerNameserverGlueType):
        ipv4 (str):
        purpose (str | Unset):
    """

    host: str
    type_: ResellerNameserverGlueType
    ipv4: str
    purpose: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        host = self.host

        type_ = self.type_.value

        ipv4 = self.ipv4

        purpose = self.purpose

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "host": host,
                "type": type_,
                "ipv4": ipv4,
            }
        )
        if purpose is not UNSET:
            field_dict["purpose"] = purpose

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        host = d.pop("host")

        type_ = ResellerNameserverGlueType(d.pop("type"))

        ipv4 = d.pop("ipv4")

        purpose = d.pop("purpose", UNSET)

        reseller_nameserver_glue = cls(
            host=host,
            type_=type_,
            ipv4=ipv4,
            purpose=purpose,
        )

        reseller_nameserver_glue.additional_properties = d
        return reseller_nameserver_glue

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
