from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="DomainVetRequest")


@_attrs_define
class DomainVetRequest:
    """
    Attributes:
        domain (str): A domain name; a pasted URL is reduced to its host.
        location_code (int | Unset): The search market the organic parts are read for (see `markets`). Default: 2840.
    """

    domain: str
    location_code: int | Unset = 2840
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        domain = self.domain

        location_code = self.location_code

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "domain": domain,
            }
        )
        if location_code is not UNSET:
            field_dict["location_code"] = location_code

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        domain = d.pop("domain")

        location_code = d.pop("location_code", UNSET)

        domain_vet_request = cls(
            domain=domain,
            location_code=location_code,
        )

        domain_vet_request.additional_properties = d
        return domain_vet_request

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
