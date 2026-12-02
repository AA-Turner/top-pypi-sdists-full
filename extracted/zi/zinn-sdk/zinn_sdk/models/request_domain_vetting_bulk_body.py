from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="RequestDomainVettingBulkBody")


@_attrs_define
class RequestDomainVettingBulkBody:
    """
    Attributes:
        domains (list[str]):
        location_code (int | Unset):  Default: 2840.
    """

    domains: list[str]
    location_code: int | Unset = 2840
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        domains = self.domains

        location_code = self.location_code

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "domains": domains,
            }
        )
        if location_code is not UNSET:
            field_dict["location_code"] = location_code

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        domains = cast(list[str], d.pop("domains"))

        location_code = d.pop("location_code", UNSET)

        request_domain_vetting_bulk_body = cls(
            domains=domains,
            location_code=location_code,
        )

        request_domain_vetting_bulk_body.additional_properties = d
        return request_domain_vetting_bulk_body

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
